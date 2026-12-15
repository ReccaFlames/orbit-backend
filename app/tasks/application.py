import datetime
from typing import Protocol, Sequence

from .domain import Task, TaskCategory
from ..shared.application import UnitOfWork


class TaskRepository(Protocol):
    def add(self, title: str, category: TaskCategory, due_date: datetime.date | None) -> Task: ...

    def get_by_id(self, task_id: int) -> Task | None: ...

    def list_incomplete(
        self, categories: Sequence[TaskCategory] | None = None, limit: int | None = None
    ) -> list[Task]: ...

    def update(self, task: Task) -> Task: ...

    def delete(self, task_id: int) -> None: ...


class TaskNotFoundError(Exception):
    pass


class Tasks:
    def __init__(self, repository: TaskRepository, unit_of_work: UnitOfWork):
        self._repository = repository
        self._unit_of_work = unit_of_work

    def create(self, title: str, category: TaskCategory, due_date: datetime.date | None) -> Task:
        task = self._repository.add(title, category, due_date)
        self._unit_of_work.commit()
        return self._repository.get_by_id(task.id) or task

    def create_from_inbox(self, title: str, category: str) -> Task:
        return self._repository.add(title, TaskCategory(category), None)

    def list(self, energy_level: str | None = None) -> list[Task]:
        if not energy_level:
            return self._repository.list_incomplete()
        if energy_level == "LOW":
            return self._repository.list_incomplete(
                categories=[TaskCategory.GROCERY, TaskCategory.CHORE],
                limit=3,
            )
        if energy_level == "MEDIUM":
            return self._repository.list_incomplete(limit=5)
        return self._repository.list_incomplete(limit=10)

    def update_completion(self, task_id: int, is_completed: bool | None) -> Task:
        task = self._repository.get_by_id(task_id)
        if not task:
            raise TaskNotFoundError("Task not found")
        if is_completed is not None:
            task.is_completed = is_completed
        updated = self._repository.update(task)
        self._unit_of_work.commit()
        return self._repository.get_by_id(task_id) or updated

    def delete(self, task_id: int) -> None:
        if not self._repository.get_by_id(task_id):
            raise TaskNotFoundError("Task not found")
        self._repository.delete(task_id)
        self._unit_of_work.commit()
