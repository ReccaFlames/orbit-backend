# app/database.py
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

ORBIT_DIR = Path.home() / ".orbit"
ORBIT_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_URL = f"sqlite:///{ORBIT_DIR / 'orbit.db'}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_schema() -> None:
    from .energy.infrastructure import EnergyLogRow
    from .inbox.infrastructure import InboxItemRow
    from .relationships.infrastructure import RelationshipNoteRow
    from .study.infrastructure import StudySessionRow
    from .tasks.infrastructure import TaskRow

    _ = (EnergyLogRow, InboxItemRow, RelationshipNoteRow, StudySessionRow, TaskRow)
    Base.metadata.create_all(bind=engine)
