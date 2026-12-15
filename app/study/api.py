import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..ai.dependencies import get_ai
from ..ai.ollama import OllamaAdapter
from ..database import get_db
from ..shared.infrastructure import SqlAlchemyUnitOfWork
from .application import Study, StudySessionNotFoundError
from .infrastructure import SqlAlchemyStudyRepository


router = APIRouter()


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


class StreakResponse(BaseModel):
    current_streak: int
    longest_streak: int
    total_sessions: int


class HintRequest(BaseModel):
    problem_description: str


class HintResponse(BaseModel):
    hint: str


def _study(db: Session) -> Study:
    return Study(SqlAlchemyStudyRepository(db), SqlAlchemyUnitOfWork(db))


@router.get("/api/study", response_model=list[StudySessionResponse])
def get_study(energy_level: str | None = None, db: Session = Depends(get_db)):
    return _study(db).list_sessions(energy_level)


@router.delete("/api/study/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_study_session(session_id: int, db: Session = Depends(get_db)):
    try:
        _study(db).delete(session_id)
    except StudySessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/api/study/streak", response_model=StreakResponse)
def get_study_streak(db: Session = Depends(get_db)):
    return _study(db).streak()


@router.post("/api/study/hint", response_model=HintResponse)
async def get_study_hint(
    request: HintRequest,
    db: Session = Depends(get_db),
    ai: OllamaAdapter = Depends(get_ai),
):
    try:
        hint = await _study(db).hint(request.problem_description, ai)
        return HintResponse(hint=hint)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Failed to generate hint. Is Ollama running?",
        ) from error
