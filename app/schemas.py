# app/schemas.py
import datetime
from pydantic import BaseModel
from .models import TaskCategory, NoteType, EnergyLevel


# --- Base Schemas ---
class InboxItemBase(BaseModel):
    raw_text: str


class InboxItemCreate(InboxItemBase):
    pass


class InboxItemResponse(InboxItemBase):
    id: int
    created_at: datetime.datetime
    processed: bool

    class Config:
        from_attributes = True  # Allows Pydantic to read SQLAlchemy models


# --- Task Schemas ---
class TaskBase(BaseModel):
    title: str
    category: TaskCategory
    due_date: datetime.date | None = None


class TaskCreate(TaskBase):
    pass


class TaskResponse(TaskBase):
    id: int
    is_completed: bool
    created_at: datetime.datetime

    class Config:
        from_attributes = True


class TaskUpdate(BaseModel):
    is_completed: bool | None = None
