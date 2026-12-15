import datetime

from sqlalchemy import Date, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base
from .application import StudyRepository
from .domain import StudySession


class StudySessionRow(Base):
    __tablename__ = "study_sessions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    topic: Mapped[str | None] = mapped_column(String, nullable=True)
    leetcode_problem_url: Mapped[str | None] = mapped_column(String, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    streak_count: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())


class SqlAlchemyStudyRepository(StudyRepository):
    def __init__(self, session: Session):
        self._session = session

    def add(
        self,
        session_date: datetime.date,
        topic: str | None,
        leetcode_problem_url: str | None,
    ) -> StudySession:
        row = StudySessionRow(
            date=session_date,
            topic=topic,
            leetcode_problem_url=leetcode_problem_url,
        )
        self._session.add(row)
        self._session.flush()
        self._session.refresh(row)
        return self._to_entity(row)

    def list_by_date_desc(self) -> list[StudySession]:
        rows = self._session.query(StudySessionRow).order_by(StudySessionRow.date.desc()).all()
        return [self._to_entity(row) for row in rows]

    def unique_dates_desc(self) -> list[datetime.date]:
        rows = (
            self._session.query(StudySessionRow.date)
            .distinct()
            .order_by(StudySessionRow.date.desc())
            .all()
        )
        return [row[0] for row in rows]

    def count(self) -> int:
        return self._session.query(StudySessionRow).count()

    def delete(self, session_id: int) -> bool:
        row = self._session.query(StudySessionRow).filter(StudySessionRow.id == session_id).first()
        if row is None:
            return False
        self._session.delete(row)
        return True

    @staticmethod
    def _to_entity(row: StudySessionRow) -> StudySession:
        return StudySession(
            id=row.id,
            date=row.date,
            topic=row.topic,
            leetcode_problem_url=row.leetcode_problem_url,
            notes=row.notes,
            streak_count=row.streak_count,
            created_at=row.created_at,
        )
