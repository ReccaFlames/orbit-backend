# app/schemas.py
import datetime
from typing import List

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


class StreakResponse(BaseModel):
    current_streak: int
    longest_streak: int
    total_sessions: int


class StudySessionResponse(BaseModel):
    id: int
    date: datetime.date
    topic: str | None = None
    leetcode_problem_url: str | None = None
    notes: str | None = None
    streak_count: int
    created_at: datetime.datetime

    class Config:
        from_attributes = True


class DateIdea(BaseModel):
    title: str
    description: str
    vibe: str


class DateIdeasResponse(BaseModel):
    ideas: List[DateIdea]


class TextDraftRequest(BaseModel):
    vibe: str


class TextDraftResponse(BaseModel):
    drafted_text: str


class EnergyLogRequest(BaseModel):
    level: str  # "HIGH", "MEDIUM", or "LOW"
    date: datetime.date | None = None  # Optional, defaults to today
    notes: str | None = None


class EnergyLogResponse(BaseModel):
    id: int
    date: datetime.date
    level: str
    notes: str | None
    created_at: datetime.datetime

    class Config:
        from_attributes = True


class HintRequest(BaseModel):
    problem_description: str


class HintResponse(BaseModel):
    hint: str
