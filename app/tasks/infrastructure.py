import datetime
from typing import Sequence

from sqlalchemy import Boolean, Date, DateTime, Enum, String, func
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base
from .application import TaskRepository
from .domain import Task, TaskCategory


class TaskRow(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[TaskCategory] = mapped_column(Enum(TaskCategory), nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    due_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())


class SqlAlchemyTaskRepository(TaskRepository):
    def __init__(self, session: Session):
        self._session = session

    def add(self, title: str, category: TaskCategory, due_date: datetime.date | None) -> Task:
        row = TaskRow(title=title, category=category, due_date=due_date)
        self._session.add(row)
        self._session.flush()
        self._session.refresh(row)
        return self._to_entity(row)

    def get_by_id(self, task_id: int) -> Task | None:
        row = self._session.query(TaskRow).filter(TaskRow.id == task_id).first()
        return self._to_entity(row) if row else None

    def list_incomplete(
        self, categories: Sequence[TaskCategory] | None = None, limit: int | None = None
    ) -> list[Task]:
        query = self._session.query(TaskRow).filter(TaskRow.is_completed == False)
        if categories is not None:
            query = query.filter(TaskRow.category.in_(categories))
        if limit is not None:
            query = query.limit(limit)
        return [self._to_entity(row) for row in query.all()]

    def update(self, task: Task) -> Task:
        row = self._session.query(TaskRow).filter(TaskRow.id == task.id).first()
        row.is_completed = task.is_completed
        self._session.flush()
        self._session.refresh(row)
        return self._to_entity(row)

    def delete(self, task_id: int) -> None:
        row = self._session.query(TaskRow).filter(TaskRow.id == task_id).first()
        self._session.delete(row)

    @staticmethod
    def _to_entity(row: TaskRow) -> Task:
        return Task(
            id=row.id,
            title=row.title,
            category=row.category,
            is_completed=row.is_completed,
            due_date=row.due_date,
            created_at=row.created_at,
        )
