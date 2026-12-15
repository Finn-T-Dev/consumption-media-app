"""FastAPI application entry point. Run with: uvicorn app.main:app --reload"""

from fastapi import FastAPI
from pydantic import BaseModel

from app.api import auth

app = FastAPI(title="Game Review API")
app.include_router(auth.router)


class HealthResponse(BaseModel):
    status: str


@app.get("/api/v1/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Simple liveness check so you can confirm the server is running."""
    return HealthResponse(status="ok")
