import datetime
from dataclasses import dataclass


@dataclass
class StudySession:
    id: int
    date: datetime.date
    topic: str | None
    leetcode_problem_url: str | None
    notes: str | None
    streak_count: int
    created_at: datetime.datetime


@dataclass(frozen=True)
class StudyStreak:
    current_streak: int
    longest_streak: int
    total_sessions: int
