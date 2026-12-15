import traceback

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..ai.dependencies import get_ai
from ..ai.ollama import OllamaAdapter
from ..database import get_db
from ..shared.infrastructure import SqlAlchemyUnitOfWork
from .application import DateIdeaGenerationError, Relationships
from .infrastructure import SqlAlchemyRelationshipRepository


router = APIRouter()


class DateIdea(BaseModel):
    title: str
    description: str
    vibe: str


class DateIdeasResponse(BaseModel):
    ideas: list[DateIdea]


class TextDraftRequest(BaseModel):
    vibe: str


class TextDraftResponse(BaseModel):
    drafted_text: str


def _relationships(db: Session) -> Relationships:
    return Relationships(
        SqlAlchemyRelationshipRepository(db),
        SqlAlchemyUnitOfWork(db),
    )


@router.get("/api/date-ideas/generate", response_model=DateIdeasResponse)
async def generate_date_ideas_endpoint(
    db: Session = Depends(get_db),
    ai: OllamaAdapter = Depends(get_ai),
):
    try:
        result = await _relationships(db).generate_date_ideas(ai)
        return DateIdeasResponse(**result)
    except DateIdeaGenerationError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error
    except Exception as error:
        print(f"Date generation failed: {type(error).__name__}: {str(error)}")
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate date ideas: {str(error)}",
        ) from error


@router.post("/api/text-draft", response_model=TextDraftResponse)
async def draft_text_endpoint(
    request: TextDraftRequest,
    db: Session = Depends(get_db),
    ai: OllamaAdapter = Depends(get_ai),
):
    try:
        drafted_text = await _relationships(db).draft_text(request.vibe, ai)
        return TextDraftResponse(drafted_text=drafted_text)
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Failed to draft text. Is Ollama running?",
        ) from error
