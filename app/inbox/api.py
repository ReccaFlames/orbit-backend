import datetime

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..ai.dependencies import get_ai
from ..ai.ollama import OllamaAdapter
from ..database import get_db
from ..relationships.application import Relationships
from ..relationships.infrastructure import SqlAlchemyRelationshipRepository
from ..shared.infrastructure import SqlAlchemyUnitOfWork
from ..study.application import Study
from ..study.infrastructure import SqlAlchemyStudyRepository
from ..tasks.application import Tasks
from ..tasks.infrastructure import SqlAlchemyTaskRepository
from .application import Inbox
from .infrastructure import SqlAlchemyInboxRepository


router = APIRouter()


class InboxItemCreate(BaseModel):
    raw_text: str


class InboxItemResponse(BaseModel):
    raw_text: str
    id: int
    created_at: datetime.datetime
    processed: bool

    class Config:
        from_attributes = True


def _inbox(db: Session) -> Inbox:
    unit_of_work = SqlAlchemyUnitOfWork(db)
    return Inbox(
        repository=SqlAlchemyInboxRepository(db),
        tasks=Tasks(SqlAlchemyTaskRepository(db), unit_of_work),
        study=Study(SqlAlchemyStudyRepository(db), unit_of_work),
        relationships=Relationships(
            SqlAlchemyRelationshipRepository(db),
            unit_of_work,
        ),
        unit_of_work=unit_of_work,
    )


@router.post(
    "/api/inbox",
    response_model=InboxItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_and_process_inbox(
    item: InboxItemCreate,
    db: Session = Depends(get_db),
    ai: OllamaAdapter = Depends(get_ai),
):
    return await _inbox(db).capture_and_process(item.raw_text, ai)


@router.get("/api/inbox", response_model=list[InboxItemResponse])
def get_unprocessed_inbox(db: Session = Depends(get_db)):
    return _inbox(db).list_unprocessed()
