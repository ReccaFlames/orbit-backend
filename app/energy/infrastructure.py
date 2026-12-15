import datetime

from sqlalchemy import Date, DateTime, Enum, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base
from .application import EnergyRepository
from .domain import EnergyLevel, EnergyLog


class EnergyLogRow(Base):
    __tablename__ = "energy_logs"
    __table_args__ = (UniqueConstraint("date"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    level: Mapped[EnergyLevel] = mapped_column(Enum(EnergyLevel), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())


class SqlAlchemyEnergyRepository(EnergyRepository):
    def __init__(self, session: Session):
        self._session = session

    def find_by_date(self, log_date: datetime.date) -> EnergyLog | None:
        row = self._session.query(EnergyLogRow).filter(EnergyLogRow.date == log_date).first()
        return self._to_entity(row) if row else None

    def add(self, log_date: datetime.date, level: EnergyLevel, notes: str | None) -> EnergyLog:
        row = EnergyLogRow(date=log_date, level=level, notes=notes)
        self._session.add(row)
        self._session.flush()
        self._session.refresh(row)
        return self._to_entity(row)

    def update(self, log: EnergyLog) -> EnergyLog:
        row = self._session.query(EnergyLogRow).filter(EnergyLogRow.id == log.id).first()
        row.level = log.level
        row.notes = log.notes
        self._session.flush()
        self._session.refresh(row)
        return self._to_entity(row)

    @staticmethod
    def _to_entity(row: EnergyLogRow) -> EnergyLog:
        return EnergyLog(
            id=row.id,
            date=row.date,
            level=row.level,
            notes=row.notes,
            created_at=row.created_at,
        )
