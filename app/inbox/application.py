from typing import Protocol

from ..ai.ports import BrainDumpParser
from ..relationships.application import Relationships
from ..shared.application import UnitOfWork
from ..study.application import Study
from ..tasks.application import Tasks
from .domain import InboxItem


class InboxRepository(Protocol):
    def add(self, raw_text: str) -> InboxItem: ...

    def list_unprocessed(self) -> list[InboxItem]: ...

    def mark_processed(self, item_id: int) -> None: ...


class Inbox:
    def __init__(
        self,
        repository: InboxRepository,
        tasks: Tasks,
        study: Study,
        relationships: Relationships,
        unit_of_work: UnitOfWork,
    ):
        self._repository = repository
        self._tasks = tasks
        self._study = study
        self._relationships = relationships
        self._unit_of_work = unit_of_work

    async def capture_and_process(self, raw_text: str, parser: BrainDumpParser) -> InboxItem:
        item = self._repository.add(raw_text)
        self._unit_of_work.commit()

        try:
            parsed_data = await parser.process_brain_dump(raw_text)

            for task in parsed_data.get("tasks", []):
                self._tasks.create_from_inbox(
                    title=task["title"],
                    category=task["category"],
                )

            for session in parsed_data.get("study_sessions", []):
                self._study.create_from_inbox(
                    topic=session.get("topic"),
                    leetcode_problem_url=session.get("leetcode_problem_url"),
                )

            for note in parsed_data.get("relationship_notes", []):
                self._relationships.create_from_inbox(
                    note_type=note["type"],
                    title=note["title"],
                )

            self._repository.mark_processed(item.id)
            self._unit_of_work.commit()
            item.processed = True
        except Exception as error:
            print(f"AI Processing failed: {error}")
            self._unit_of_work.rollback()

        return item

    def list_unprocessed(self) -> list[InboxItem]:
        return self._repository.list_unprocessed()
