import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..shared.infrastructure import SqlAlchemyUnitOfWork
from .application import TaskNotFoundError, Tasks
from .domain import TaskCategory
from .infrastructure import SqlAlchemyTaskRepository


router = APIRouter()


class TaskCreate(BaseModel):
    title: str
    category: TaskCategory
    due_date: datetime.date | None = None


class TaskResponse(BaseModel):
    title: str
    category: TaskCategory
    due_date: datetime.date | None = None
    id: int
    is_completed: bool
    created_at: datetime.datetime

    class Config:
        from_attributes = True


class TaskUpdate(BaseModel):
    is_completed: bool | None = None


def _tasks(db: Session) -> Tasks:
    return Tasks(SqlAlchemyTaskRepository(db), SqlAlchemyUnitOfWork(db))


@router.post("/api/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    return _tasks(db).create(task.title, task.category, task.due_date)


@router.get("/api/tasks", response_model=list[TaskResponse])
def get_tasks(energy_level: str | None = None, db: Session = Depends(get_db)):
    return _tasks(db).list(energy_level)


@router.patch("/api/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task_update: TaskUpdate, db: Session = Depends(get_db)):
    try:
        return _tasks(db).update_completion(task_id, task_update.is_completed)
    except TaskNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.delete("/api/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    try:
        _tasks(db).delete(task_id)
    except TaskNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
