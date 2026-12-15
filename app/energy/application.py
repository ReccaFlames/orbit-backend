import datetime
from typing import Protocol

from .domain import EnergyLevel, EnergyLog
from ..shared.application import UnitOfWork


class EnergyRepository(Protocol):
    def find_by_date(self, log_date: datetime.date) -> EnergyLog | None: ...

    def add(self, log_date: datetime.date, level: EnergyLevel, notes: str | None) -> EnergyLog: ...

    def update(self, log: EnergyLog) -> EnergyLog: ...


class Energy:
    def __init__(self, repository: EnergyRepository, unit_of_work: UnitOfWork):
        self._repository = repository
        self._unit_of_work = unit_of_work

    def log(self, level: str, log_date: datetime.date | None = None, notes: str | None = None) -> EnergyLog:
        date = log_date or datetime.date.today()
        energy_level = EnergyLevel(level)
        existing = self._repository.find_by_date(date)

        if existing:
            existing.level = energy_level
            existing.notes = notes
            log = self._repository.update(existing)
        else:
            log = self._repository.add(date, energy_level, notes)

        self._unit_of_work.commit()
        return self._repository.find_by_date(date) or log

    def get_today(self) -> EnergyLog | None:
        return self._repository.find_by_date(datetime.date.today())
