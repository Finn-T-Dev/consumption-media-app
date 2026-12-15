"""FastAPI application entry point. Run with: uvicorn app.main:app --reload"""

from fastapi import FastAPI
from pydantic import BaseModel

from app.api import auth, games, reviews

app = FastAPI(title="Game Review API")
app.include_router(auth.router)
app.include_router(games.router)
app.include_router(reviews.router)
app.include_router(reviews.my_reviews_router)


class HealthResponse(BaseModel):
    status: str


@app.get("/api/v1/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Simple liveness check so you can confirm the server is running."""
    return HealthResponse(status="ok")
