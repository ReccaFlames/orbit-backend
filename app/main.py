# app/main.py
import datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from .database import engine, get_db, Base
from . import models, schemas
from .services import ollama_service


# 1. Lifespan event to create tables on startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


# 2. Initialize FastAPI
app = FastAPI(
    title="Orbit API",
    description="Local-first AI orchestrator for life, career, and relationships.",
    version="0.1.0",
    lifespan=lifespan
)


# --- Basic Health Check ---
@app.get("/health", tags=["System"])
def health_check():
    return {"status": "Orbit backend is running locally."}


# --- Inbox Routes (Frictionless Capture) ---
@app.post("/api/inbox", response_model=schemas.InboxItemResponse, status_code=status.HTTP_201_CREATED)
async def create_and_process_inbox(item: schemas.InboxItemCreate, db: Session = Depends(get_db)):
    # 1. Frictionless Capture: Save raw text immediately
    db_item = models.InboxItem(raw_text=item.raw_text)
    db.add(db_item)
    db.commit()
    db.refresh(db_item)

    # 2. AI Orchestration: Call local LLM
    try:
        parsed_data = await ollama_service.process_brain_dump(item.raw_text)

        # 3. State Routing: Save to respective tables

        # Process Tasks
        for t in parsed_data.get("tasks", []):
            new_task = models.Task(
                title=t["title"],
                category=models.TaskCategory(t["category"])
            )
            db.add(new_task)

        # Process Study Sessions (SMART UPSERT)
        today = datetime.date.today()
        for s in parsed_data.get("study_sessions", []):
            new_study = models.StudySession(
                date=datetime.date.today(),
                topic=s.get("topic"),
                leetcode_problem_url=s.get("leetcode_problem_url")
            )
            db.add(new_study)

        # Process Relationship Notes
        for r in parsed_data.get("relationship_notes", []):
            new_note = models.RelationshipNote(
                type=models.NoteType(r["type"]),
                title=r["title"]
            )
            db.add(new_note)

        # Mark as successfully processed
        db_item.processed = True
        db.commit()

    except Exception as e:
        # If AI fails, we don't crash. The item remains unprocessed for manual retry.
        print(f"AI Processing failed: {e}")
        db.rollback()  # Ensure we rollback the failed transaction cleanly

    return db_item


@app.get("/api/inbox", response_model=List[schemas.InboxItemResponse])
def get_unprocessed_inbox(db: Session = Depends(get_db)):
    return db.query(models.InboxItem).filter(models.InboxItem.processed == False).all()


# --- Task Routes ---
@app.post("/api/tasks", response_model=schemas.TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(task: schemas.TaskCreate, db: Session = Depends(get_db)):
    db_task = models.Task(**task.model_dump())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


@app.get("/api/tasks", response_model=List[schemas.TaskResponse])
def get_tasks(
        energy_level: str | None = None,  # Optional query parameter
        db: Session = Depends(get_db)
):
    query = db.query(models.Task).filter(models.Task.is_completed == False)

    # If energy level is provided, filter by category complexity
    if energy_level:
        if energy_level == "LOW":
            # Only show quick, easy tasks (GROCERY, CHORE)
            query = query.filter(models.Task.category.in_([
                models.TaskCategory.GROCERY,
                models.TaskCategory.CHORE
            ])).limit(3)
        elif energy_level == "MEDIUM":
            # Show everything except complex ERRAND tasks
            query = query.limit(5)
        else:  # HIGH
            # Show all tasks
            query = query.limit(10)

    return query.all()


# Quick schema for study/notes just for testing
class StudyResponse(schemas.BaseModel):
    id: int
    topic: str | None

    class Config:
        from_attributes = True


@app.get("/api/study", response_model=List[schemas.StudySessionResponse])
def get_study(
        energy_level: str | None = None,
        db: Session = Depends(get_db)
):
    query = db.query(models.StudySession).order_by(models.StudySession.date.desc())

    # If energy level is LOW, only show today's session (micro-learning)
    if energy_level == "LOW":
        today = datetime.date.today()
        query = query.filter(models.StudySession.date == today).limit(1)

    return query.all()


@app.patch("/api/tasks/{task_id}", response_model=schemas.TaskResponse)
def update_task(task_id: int, task_update: schemas.TaskUpdate, db: Session = Depends(get_db)):
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task_update.is_completed is not None:
        db_task.is_completed = task_update.is_completed

    db.commit()
    db.refresh(db_task)
    return db_task


@app.delete("/api/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")

    db.delete(db_task)
    db.commit()
    return None


@app.delete("/api/study/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_study_session(session_id: int, db: Session = Depends(get_db)):
    db_session = db.query(models.StudySession).filter(models.StudySession.id == session_id).first()
    if not db_session:
        raise HTTPException(status_code=404, detail="Study session not found")

    db.delete(db_session)
    db.commit()
    return None


@app.get("/api/study/streak", response_model=schemas.StreakResponse)
def get_study_streak(db: Session = Depends(get_db)):
    """Calculate current consecutive-day study streak based on UNIQUE dates."""

    # Get all UNIQUE dates where a study session occurred, ordered descending
    unique_dates_query = db.query(models.StudySession.date).distinct().order_by(models.StudySession.date.desc()).all()
    unique_dates = [row[0] for row in unique_dates_query]  # Extract just the date objects

    total_sessions = db.query(models.StudySession).count()

    if not unique_dates:
        return schemas.StreakResponse(current_streak=0, longest_streak=0, total_sessions=0)

    today = datetime.date.today()
    last_date = unique_dates[0]

    # Check if the streak is alive (studied today or yesterday)
    if (today - last_date).days > 1:
        current_streak = 0
    else:
        current_streak = 1
        for i in range(1, len(unique_dates)):
            diff = (unique_dates[i - 1] - unique_dates[i]).days
            if diff == 1:
                current_streak += 1
            else:
                break  # Streak broken

    # Calculate longest streak
    longest_streak = 0
    temp_streak = 0
    for i in range(len(unique_dates)):
        if i == 0:
            temp_streak = 1
        else:
            diff = (unique_dates[i - 1] - unique_dates[i]).days
            if diff == 1:
                temp_streak += 1
            else:
                longest_streak = max(longest_streak, temp_streak)
                temp_streak = 1
    longest_streak = max(longest_streak, temp_streak)

    return schemas.StreakResponse(
        current_streak=current_streak,
        longest_streak=longest_streak,
        total_sessions=total_sessions
    )


@app.get("/api/date-ideas/generate", response_model=schemas.DateIdeasResponse)
async def generate_date_ideas_endpoint(db: Session = Depends(get_db)):
    # 1. Fetch all relationship notes
    notes = db.query(models.RelationshipNote).all()

    if not notes:
        preferences_text = "No specific preferences recorded yet. Generate 3 universally appealing, thoughtful weekend date ideas."
    else:
        preferences_text = "\n".join([f"- [{note.type.value}] {note.title}: {note.details or ''}" for note in notes])

    # 2. Call the AI service with better error handling
    try:
        result = await ollama_service.generate_date_ideas(preferences_text)
        print(f"AI Result: {result}")  # Debug log

        # Validate the result structure
        if "ideas" not in result:
            print(f"ERROR: Missing 'ideas' key in result: {result}")
            raise HTTPException(status_code=500, detail="AI returned invalid format")

        # Validate each idea has required fields
        for idea in result["ideas"]:
            if not all(k in idea for k in ["title", "description", "vibe"]):
                print(f"ERROR: Idea missing required fields: {idea}")
                raise HTTPException(status_code=500, detail="AI returned incomplete date ideas")

        return schemas.DateIdeasResponse(**result)

    except Exception as e:
        print(f"Date generation failed: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()  # Print full stack trace
        raise HTTPException(status_code=500, detail=f"Failed to generate date ideas: {str(e)}")


@app.post("/api/text-draft", response_model=schemas.TextDraftResponse)
async def draft_text_endpoint(request: schemas.TextDraftRequest, db: Session = Depends(get_db)):
    # Fetch relationship notes for context
    notes = db.query(models.RelationshipNote).all()

    if not notes:
        context = "She loves spending quality time together and appreciates thoughtful gestures."
    else:
        context = "\n".join([f"- {note.title}" for note in notes])

    try:
        drafted_text = await ollama_service.draft_proactive_text(vibe=request.vibe, context=context)
        return schemas.TextDraftResponse(drafted_text=drafted_text)
    except Exception as e:
        print(f"Text drafting failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to draft text. Is Ollama running?")


@app.post("/api/energy", response_model=schemas.EnergyLogResponse, status_code=status.HTTP_201_CREATED)
def log_energy(request: schemas.EnergyLogRequest, db: Session = Depends(get_db)):
    # Default to today if no date provided
    log_date = request.date or datetime.date.today()

    # Check if energy already logged for this date (upsert)
    existing = db.query(models.EnergyLog).filter(models.EnergyLog.date == log_date).first()

    if existing:
        # Update existing log
        existing.level = models.EnergyLevel(request.level)
        existing.notes = request.notes
        db.commit()
        db.refresh(existing)
        return existing
    else:
        # Create new log
        new_log = models.EnergyLog(
            date=log_date,
            level=models.EnergyLevel(request.level),
            notes=request.notes
        )
        db.add(new_log)
        db.commit()
        db.refresh(new_log)
        return new_log


@app.get("/api/energy/today", response_model=schemas.EnergyLogResponse | None)
def get_today_energy(db: Session = Depends(get_db)):
    today = datetime.date.today()
    return db.query(models.EnergyLog).filter(models.EnergyLog.date == today).first()


# app/main.py (Add to the bottom)

@app.post("/api/study/hint", response_model=schemas.HintResponse)
async def get_study_hint(request: schemas.HintRequest):
    """Generate a Socratic hint for a LeetCode problem."""
    if not request.problem_description.strip():
        raise HTTPException(status_code=400, detail="Problem description cannot be empty")

    try:
        hint = await ollama_service.generate_socratic_hint(request.problem_description)
        return schemas.HintResponse(hint=hint)
    except Exception as e:
        print(f"Hint generation failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate hint. Is Ollama running?")


# app/main.py (Replace the existing GET /api/study/streak endpoint)

@app.get("/api/study/streak", response_model=dict)
def get_study_streak(db: Session = Depends(get_db)):
    """Calculate streak and daily goal based on energy level."""

    # Get unique dates
    unique_dates_query = db.query(models.StudySession.date).distinct().order_by(models.StudySession.date.desc()).all()
    unique_dates = [row[0] for row in unique_dates_query]

    total_sessions = db.query(models.StudySession).count()

    # Get today's energy level
    today = datetime.date.today()
    today_energy = db.query(models.EnergyLog).filter(models.EnergyLog.date == today).first()

    # Set daily goal based on energy
    if today_energy:
        if today_energy.level == models.EnergyLevel.HIGH:
            daily_goal_minutes = 45
            goal_description = "Tackle a hard problem"
        elif today_energy.level == models.EnergyLevel.MEDIUM:
            daily_goal_minutes = 20
            goal_description = "Review concepts"
        else:  # LOW
            daily_goal_minutes = 10
            goal_description = "Light review only"
    else:
        daily_goal_minutes = 20
        goal_description = "Complete your check-in first"

    # Check if studied today
    studied_today = today in unique_dates if unique_dates else False

    # Calculate current streak
    if not unique_dates:
        current_streak = 0
    else:
        last_date = unique_dates[0]
        if (today - last_date).days > 1:
            current_streak = 0
        else:
            current_streak = 1
            for i in range(1, len(unique_dates)):
                diff = (unique_dates[i - 1] - unique_dates[i]).days
                if diff == 1:
                    current_streak += 1
                else:
                    break

    # Calculate longest streak
    longest_streak = 0
    temp_streak = 0
    for i in range(len(unique_dates)):
        if i == 0:
            temp_streak = 1
        else:
            diff = (unique_dates[i - 1] - unique_dates[i]).days
            if diff == 1:
                temp_streak += 1
            else:
                longest_streak = max(longest_streak, temp_streak)
                temp_streak = 1
    longest_streak = max(longest_streak, temp_streak)

    return {
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "total_sessions": total_sessions,
        "studied_today": studied_today,
        "daily_goal_minutes": daily_goal_minutes,
        "goal_description": goal_description
    }
