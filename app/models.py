# app/models.py
import enum
import datetime
from sqlalchemy import String, Boolean, Date, DateTime, Text, Enum, func
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base


# --- Enums for Data Integrity ---
class TaskCategory(str, enum.Enum):
    GROCERY = "GROCERY"
    CHORE = "CHORE"
    ERRAND = "ERRAND"
    GENERAL = "GENERAL"


class NoteType(str, enum.Enum):
    PREFERENCE = "PREFERENCE"
    DATE_IDEA = "DATE_IDEA"
    IMPORTANT_DATE = "IMPORTANT_DATE"


class EnergyLevel(str, enum.Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


# --- Database Models ---
class InboxItem(Base):
    __tablename__ = "inbox_items"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
    processed: Mapped[bool] = mapped_column(Boolean, default=False)


class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[TaskCategory] = mapped_column(Enum(TaskCategory), nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    due_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())


class StudySession(Base):
    __tablename__ = "study_sessions"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    date: Mapped[datetime.date] = mapped_column(Date, nullable=False) # Removed unique=True
    topic: Mapped[str | None] = mapped_column(String, nullable=True)
    leetcode_problem_url: Mapped[str | None] = mapped_column(String, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    streak_count: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())


class RelationshipNote(Base):
    __tablename__ = "relationship_notes"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    type: Mapped[NoteType] = mapped_column(Enum(NoteType), nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_used_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())


class EnergyLog(Base):
    __tablename__ = "energy_logs"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    date: Mapped[datetime.date] = mapped_column(Date, unique=True, nullable=False)
    level: Mapped[EnergyLevel] = mapped_column(Enum(EnergyLevel), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
