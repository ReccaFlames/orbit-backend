import datetime
import enum
from dataclasses import dataclass


class TaskCategory(str, enum.Enum):
    GROCERY = "GROCERY"
    CHORE = "CHORE"
    ERRAND = "ERRAND"
    GENERAL = "GENERAL"


@dataclass
class Task:
    id: int
    title: str
    category: TaskCategory
    is_completed: bool
    due_date: datetime.date | None
    created_at: datetime.datetime
