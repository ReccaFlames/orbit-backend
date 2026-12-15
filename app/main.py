from contextlib import asynccontextmanager

from fastapi import FastAPI

from .database import create_schema
from .energy.api import router as energy_router
from .inbox.api import router as inbox_router
from .relationships.api import router as relationships_router
from .study.api import router as study_router
from .tasks.api import router as tasks_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_schema()
    yield


app = FastAPI(
    title="Orbit API",
    description="Local-first AI orchestrator for life, career, and relationships.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "Orbit backend is running locally."}


app.include_router(energy_router)
app.include_router(tasks_router)
app.include_router(study_router)
app.include_router(relationships_router)
app.include_router(inbox_router)
