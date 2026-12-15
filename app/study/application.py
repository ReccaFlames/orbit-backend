import datetime
from typing import Protocol

from ..ai.ports import SocraticHintGenerator
from ..shared.application import UnitOfWork
from .domain import StudySession, StudyStreak


class StudyRepository(Protocol):
    def add(
        self,
        session_date: datetime.date,
        topic: str | None,
        leetcode_problem_url: str | None,
    ) -> StudySession: ...

    def list_by_date_desc(self) -> list[StudySession]: ...

    def unique_dates_desc(self) -> list[datetime.date]: ...

    def count(self) -> int: ...

    def delete(self, session_id: int) -> bool: ...


class StudySessionNotFoundError(Exception):
    pass


class Study:
    def __init__(self, repository: StudyRepository, unit_of_work: UnitOfWork):
        self._repository = repository
        self._unit_of_work = unit_of_work

    def create_from_inbox(
        self,
        topic: str | None,
        leetcode_problem_url: str | None,
    ) -> StudySession:
        return self._repository.add(
            datetime.date.today(),
            topic,
            leetcode_problem_url,
        )

    def list_sessions(self, energy_level: str | None = None) -> list[StudySession]:
        sessions = self._repository.list_by_date_desc()
        if energy_level == "LOW":
            today = datetime.date.today()
            return [session for session in sessions if session.date == today][:1]
        return sessions

    def delete(self, session_id: int) -> None:
        if not self._repository.delete(session_id):
            raise StudySessionNotFoundError("Study session not found")
        self._unit_of_work.commit()

    def streak(self) -> StudyStreak:
        unique_dates = self._repository.unique_dates_desc()
        total_sessions = self._repository.count()

        if not unique_dates:
            return StudyStreak(current_streak=0, longest_streak=0, total_sessions=0)

        today = datetime.date.today()
        last_date = unique_dates[0]
        if (today - last_date).days > 1:
            current_streak = 0
        else:
            current_streak = 1
            for index in range(1, len(unique_dates)):
                difference = (unique_dates[index - 1] - unique_dates[index]).days
                if difference == 1:
                    current_streak += 1
                else:
                    break

        longest_streak = 0
        temporary_streak = 0
        for index in range(len(unique_dates)):
            if index == 0:
                temporary_streak = 1
            else:
                difference = (unique_dates[index - 1] - unique_dates[index]).days
                if difference == 1:
                    temporary_streak += 1
                else:
                    longest_streak = max(longest_streak, temporary_streak)
                    temporary_streak = 1
        longest_streak = max(longest_streak, temporary_streak)

        return StudyStreak(
            current_streak=current_streak,
            longest_streak=longest_streak,
            total_sessions=total_sessions,
        )

    async def hint(
        self,
        problem_description: str,
        generator: SocraticHintGenerator,
    ) -> str:
        if not problem_description.strip():
            raise ValueError("Problem description cannot be empty")
        try:
            return await generator.generate_socratic_hint(problem_description)
        except Exception as error:
            print(f"Hint generation failed: {error}")
            raise
