import datetime
import enum
from dataclasses import dataclass


class EnergyLevel(str, enum.Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


@dataclass
class EnergyLog:
    id: int
    date: datetime.date
    level: EnergyLevel
    notes: str | None
    created_at: datetime.datetime
