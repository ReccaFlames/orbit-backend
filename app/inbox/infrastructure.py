import datetime

from sqlalchemy import Boolean, DateTime, Text, func
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base
from .application import InboxRepository
from .domain import InboxItem


class InboxItemRow(Base):
    __tablename__ = "inbox_items"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
    processed: Mapped[bool] = mapped_column(Boolean, default=False)


class SqlAlchemyInboxRepository(InboxRepository):
    def __init__(self, session: Session):
        self._session = session

    def add(self, raw_text: str) -> InboxItem:
        row = InboxItemRow(raw_text=raw_text)
        self._session.add(row)
        self._session.flush()
        self._session.refresh(row)
        return self._to_entity(row)

    def list_unprocessed(self) -> list[InboxItem]:
        rows = self._session.query(InboxItemRow).filter(InboxItemRow.processed == False).all()
        return [self._to_entity(row) for row in rows]

    def mark_processed(self, item_id: int) -> None:
        row = self._session.query(InboxItemRow).filter(InboxItemRow.id == item_id).first()
        row.processed = True

    @staticmethod
    def _to_entity(row: InboxItemRow) -> InboxItem:
        return InboxItem(
            id=row.id,
            raw_text=row.raw_text,
            created_at=row.created_at,
            processed=row.processed,
        )
