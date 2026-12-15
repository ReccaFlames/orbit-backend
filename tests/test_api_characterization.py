import datetime
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.ai.ollama import OllamaAdapter
from app.database import Base, get_db
from app.energy.domain import EnergyLevel
from app.energy.infrastructure import EnergyLogRow
from app.relationships.domain import NoteType
from app.relationships.infrastructure import RelationshipNoteRow
from app.main import app
from app.study.infrastructure import StudySessionRow
from app.tasks.infrastructure import TaskRow


class ApiCharacterizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        cls.session_factory = sessionmaker(bind=cls.engine, autoflush=False, autocommit=False)

        def override_get_db():
            db = cls.session_factory()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.clear()
        cls.engine.dispose()

    def setUp(self):
        Base.metadata.drop_all(bind=self.engine)
        Base.metadata.create_all(bind=self.engine)

    def test_health_and_task_energy_filters(self):
        self.assertEqual(
            self.client.get("/health").json(),
            {"status": "Orbit backend is running locally."},
        )

        categories = [
            "GENERAL", "GROCERY", "CHORE", "ERRAND", "GROCERY", "CHORE",
            "GENERAL", "ERRAND", "GROCERY", "CHORE", "GENERAL", "ERRAND",
        ]
        task_ids = []
        for index, category in enumerate(categories):
            response = self.client.post(
                "/api/tasks",
                json={"title": f"Task {index}", "category": category},
            )
            self.assertEqual(response.status_code, 201)
            task_ids.append(response.json()["id"])

        self.client.patch(f"/api/tasks/{task_ids[0]}", json={"is_completed": True})
        with self.session_factory() as db:
            db.add(EnergyLogRow(date=datetime.date.today(), level=EnergyLevel.LOW))
            db.commit()

        low = self.client.get("/api/tasks", params={"energy_level": "LOW"}).json()
        medium = self.client.get("/api/tasks", params={"energy_level": "MEDIUM"}).json()
        high = self.client.get("/api/tasks", params={"energy_level": "HIGH"}).json()
        other = self.client.get("/api/tasks", params={"energy_level": "OTHER"}).json()
        empty = self.client.get("/api/tasks", params={"energy_level": ""}).json()
        missing = self.client.get("/api/tasks").json()

        self.assertEqual(len(low), 3)
        self.assertTrue({task["category"] for task in low} <= {"GROCERY", "CHORE"})
        self.assertEqual(len(medium), 5)
        self.assertEqual(len(high), 10)
        self.assertEqual(len(other), 10)
        self.assertIn("GENERAL", {task["category"] for task in high})
        self.assertEqual(len(empty), 11)
        self.assertEqual(len(missing), 11)
        self.assertTrue(all(not task["is_completed"] for task in missing))

    def test_study_filter_and_effective_streak_response(self):
        today = datetime.date.today()
        with self.session_factory() as db:
            for session_date, topic in [
                (today, "today first"),
                (today, "today second"),
                (today - datetime.timedelta(days=1), "yesterday"),
                (today - datetime.timedelta(days=3), "older"),
            ]:
                db.add(StudySessionRow(date=session_date, topic=topic))
            db.commit()

        all_sessions = self.client.get("/api/study").json()
        low_energy = self.client.get("/api/study", params={"energy_level": "LOW"}).json()
        streak_response = self.client.get("/api/study/streak")

        self.assertEqual(len(all_sessions), 4)
        self.assertEqual(len(low_energy), 1)
        self.assertEqual(low_energy[0]["date"], today.isoformat())
        self.assertEqual(
            set(streak_response.json()),
            {"current_streak", "longest_streak", "total_sessions"},
        )
        self.assertEqual(streak_response.json(), {
            "current_streak": 2,
            "longest_streak": 2,
            "total_sessions": 4,
        })

    def test_energy_log_upserts_by_date_and_gets_today(self):
        today = datetime.date.today().isoformat()
        first = self.client.post(
            "/api/energy",
            json={"level": "LOW", "notes": "first"},
        )
        second = self.client.post(
            "/api/energy",
            json={"level": "HIGH", "date": today, "notes": "updated"},
        )

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(first.json()["id"], second.json()["id"])
        self.assertEqual(second.json()["level"], "HIGH")
        self.assertEqual(second.json()["notes"], "updated")
        self.assertEqual(self.client.get("/api/energy/today").json(), second.json())

    def test_task_and_study_deletes_preserve_status_and_not_found_responses(self):
        created = self.client.post(
            "/api/tasks",
            json={"title": "Remove this", "category": "CHORE"},
        )
        task_id = created.json()["id"]
        updated = self.client.patch(
            f"/api/tasks/{task_id}",
            json={"is_completed": True},
        )
        self.assertEqual(updated.status_code, 200)
        self.assertTrue(updated.json()["is_completed"])
        self.assertEqual(self.client.delete(f"/api/tasks/{task_id}").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/tasks/{task_id}").status_code, 404)
        self.assertEqual(self.client.patch("/api/tasks/999", json={}).status_code, 404)

        with self.session_factory() as db:
            row = StudySessionRow(date=datetime.date.today(), topic="Remove this")
            db.add(row)
            db.commit()
            session_id = row.id
        self.assertEqual(self.client.delete(f"/api/study/{session_id}").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/study/{session_id}").status_code, 404)

    def test_inbox_processing_and_failure_leave_capture_available(self):
        parsed = {
            "tasks": [{"title": "Buy milk", "category": "GROCERY"}],
            "study_sessions": [{"topic": "Binary search", "leetcode_problem_url": "https://leetcode.com/1"}],
            "relationship_notes": [{"type": "PREFERENCE", "title": "Likes hiking"}],
        }
        with patch.object(OllamaAdapter, "process_brain_dump", new=AsyncMock(return_value=parsed)):
            processed = self.client.post("/api/inbox", json={"raw_text": "milk, study, hiking"})
        self.assertEqual(processed.status_code, 201)
        self.assertTrue(processed.json()["processed"])
        self.assertEqual(self.client.get("/api/inbox").json(), [])

        with patch.object(
            OllamaAdapter,
            "process_brain_dump",
            new=AsyncMock(side_effect=RuntimeError("AI unavailable")),
        ):
            failed = self.client.post("/api/inbox", json={"raw_text": "keep this"})
        self.assertEqual(failed.status_code, 201)
        self.assertFalse(failed.json()["processed"])
        self.assertEqual(
            [item["raw_text"] for item in self.client.get("/api/inbox").json()],
            ["keep this"],
        )

        with self.session_factory() as db:
            self.assertEqual(db.query(TaskRow).count(), 1)
            self.assertEqual(db.query(StudySessionRow).count(), 1)
            self.assertEqual(db.query(RelationshipNoteRow).count(), 1)

    def test_inbox_rolls_back_partial_triage_and_ai_routes_keep_shapes(self):
        invalid = {
            "tasks": [{"title": "Would be rolled back", "category": "GENERAL"}],
            "study_sessions": [],
            "relationship_notes": [{"type": "INVALID", "title": "Bad note"}],
        }
        with patch.object(OllamaAdapter, "process_brain_dump", new=AsyncMock(return_value=invalid)):
            response = self.client.post("/api/inbox", json={"raw_text": "invalid triage"})
        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.json()["processed"])
        with self.session_factory() as db:
            self.assertEqual(db.query(TaskRow).count(), 0)

        with patch.object(
            OllamaAdapter,
            "generate_date_ideas",
            new=AsyncMock(return_value={"ideas": [
                {"title": "One", "description": "First", "vibe": "Cozy"},
                {"title": "Two", "description": "Second", "vibe": "Active"},
                {"title": "Three", "description": "Third", "vibe": "Foodie"},
            ]}),
        ) as generate_dates:
            dates = self.client.get("/api/date-ideas/generate")
        self.assertEqual(dates.status_code, 200)
        self.assertEqual(len(dates.json()["ideas"]), 3)
        self.assertIn("No specific preferences", generate_dates.await_args.args[0])

        with self.session_factory() as db:
            db.add(RelationshipNoteRow(type=NoteType.PREFERENCE, title="Enjoys tea"))
            db.commit()
        with patch.object(
            OllamaAdapter,
            "draft_proactive_text",
            new=AsyncMock(return_value="Tea together?"),
        ) as draft_text:
            drafted = self.client.post("/api/text-draft", json={"vibe": "warm"})
        self.assertEqual(drafted.json(), {"drafted_text": "Tea together?"})
        self.assertIn("Enjoys tea", draft_text.await_args.kwargs["context"])

        with patch.object(
            OllamaAdapter,
            "generate_socratic_hint",
            new=AsyncMock(return_value="What happens with an empty input?"),
        ):
            hint = self.client.post("/api/study/hint", json={"problem_description": "Find a pair"})
        self.assertEqual(hint.json(), {"hint": "What happens with an empty input?"})
        empty_hint = self.client.post("/api/study/hint", json={"problem_description": "   "})
        self.assertEqual(empty_hint.status_code, 400)
        self.assertEqual(empty_hint.json()["detail"], "Problem description cannot be empty")

    def test_ai_failure_responses_remain_endpoint_specific(self):
        with patch.object(
            OllamaAdapter,
            "generate_date_ideas",
            new=AsyncMock(side_effect=RuntimeError("AI unavailable")),
        ):
            dates = self.client.get("/api/date-ideas/generate")
        self.assertEqual(dates.status_code, 500)
        self.assertEqual(dates.json()["detail"], "Failed to generate date ideas: AI unavailable")

        with patch.object(
            OllamaAdapter,
            "draft_proactive_text",
            new=AsyncMock(side_effect=RuntimeError("AI unavailable")),
        ):
            drafted = self.client.post("/api/text-draft", json={"vibe": "warm"})
        self.assertEqual(drafted.status_code, 500)
        self.assertEqual(
            drafted.json()["detail"],
            "Failed to draft text. Is Ollama running?",
        )

        with patch.object(
            OllamaAdapter,
            "generate_socratic_hint",
            new=AsyncMock(side_effect=RuntimeError("AI unavailable")),
        ):
            hint = self.client.post("/api/study/hint", json={"problem_description": "Find a pair"})
        self.assertEqual(hint.status_code, 500)
        self.assertEqual(
            hint.json()["detail"],
            "Failed to generate hint. Is Ollama running?",
        )


if __name__ == "__main__":
    unittest.main()
