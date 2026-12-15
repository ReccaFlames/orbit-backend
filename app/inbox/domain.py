import datetime
from dataclasses import dataclass


@dataclass
class InboxItem:
    id: int
    raw_text: str
    created_at: datetime.datetime
    processed: bool
