# app/database.py
import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# 1. Define the database path (~/.orbit/orbit.db)
ORBIT_DIR = Path.home() / ".orbit"
ORBIT_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_URL = f"sqlite:///{ORBIT_DIR / 'orbit.db'}"

# 2. Create the SQLAlchemy engine
# check_same_thread=False is required for FastAPI/SQLite
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

# 3. Create a SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# 4. Create a Base class for our models
class Base(DeclarativeBase):
    pass


# Dependency to get the DB session in our API routes
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
