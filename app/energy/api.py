import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..shared.infrastructure import SqlAlchemyUnitOfWork
from .application import Energy
from .infrastructure import SqlAlchemyEnergyRepository


router = APIRouter()


class EnergyLogRequest(BaseModel):
    level: str
    date: datetime.date | None = None
    notes: str | None = None


class EnergyLogResponse(BaseModel):
    id: int
    date: datetime.date
    level: str
    notes: str | None
    created_at: datetime.datetime

    class Config:
        from_attributes = True


def _energy(db: Session) -> Energy:
    return Energy(SqlAlchemyEnergyRepository(db), SqlAlchemyUnitOfWork(db))


@router.post("/api/energy", response_model=EnergyLogResponse, status_code=201)
def log_energy(request: EnergyLogRequest, db: Session = Depends(get_db)):
    return _energy(db).log(request.level, request.date, request.notes)


@router.get("/api/energy/today", response_model=EnergyLogResponse | None)
def get_today_energy(db: Session = Depends(get_db)):
    return _energy(db).get_today()
