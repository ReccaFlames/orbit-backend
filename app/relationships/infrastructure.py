import datetime

from sqlalchemy import Date, DateTime, Enum, String, Text, func
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base
from .application import RelationshipRepository
from .domain import NoteType, RelationshipNote


class RelationshipNoteRow(Base):
    __tablename__ = "relationship_notes"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    type: Mapped[NoteType] = mapped_column(Enum(NoteType), nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_used_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())


class SqlAlchemyRelationshipRepository(RelationshipRepository):
    def __init__(self, session: Session):
        self._session = session

    def add(self, note_type: NoteType, title: str) -> RelationshipNote:
        row = RelationshipNoteRow(type=note_type, title=title)
        self._session.add(row)
        self._session.flush()
        self._session.refresh(row)
        return self._to_entity(row)

    def list_all(self) -> list[RelationshipNote]:
        rows = self._session.query(RelationshipNoteRow).all()
        return [self._to_entity(row) for row in rows]

    @staticmethod
    def _to_entity(row: RelationshipNoteRow) -> RelationshipNote:
        return RelationshipNote(
            id=row.id,
            type=row.type,
            title=row.title,
            details=row.details,
            last_used_date=row.last_used_date,
            created_at=row.created_at,
        )
