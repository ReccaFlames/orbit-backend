import datetime
import enum
from dataclasses import dataclass


class NoteType(str, enum.Enum):
    PREFERENCE = "PREFERENCE"
    DATE_IDEA = "DATE_IDEA"
    IMPORTANT_DATE = "IMPORTANT_DATE"


@dataclass
class RelationshipNote:
    id: int
    type: NoteType
    title: str
    details: str | None
    last_used_date: datetime.date | None
    created_at: datetime.datetime
