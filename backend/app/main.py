"""
FinanceAI - FastAPI entry point.

Run from the project root (with .venv activated):
    uvicorn app.main:app --reload --app-dir backend
API docs: http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from .config import CATEGORIES, CORS_ORIGINS, DATABASE_URL
from .database import engine, init_db
from .routes import assistant, chats, me, messages, reports, system, transactions


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()          # runs once when the server starts: create tables if missing
    yield


app = FastAPI(
    title="FinanceAI API",
    version="0.2.0",
    description=(
        "AI-Powered Personal Finance and Expense Intelligence System "
        "using NLP - backend API."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(me.router)
app.include_router(messages.router)
app.include_router(transactions.router)
app.include_router(reports.router)
app.include_router(assistant.router)
app.include_router(chats.router)
app.include_router(system.router)


@app.get("/")
def root():
    """Welcome endpoint: confirms the API is reachable."""
    return {"message": "Welcome to the FinanceAI API", "docs": "/docs"}


@app.get("/health")
def health():
    """Health check: is the server up, and can it reach the database?"""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "service": "financeai-backend",
        "version": app.version,
        "database": DATABASE_URL.split(":", 1)[0],
        "time": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/categories", response_model=list[str], tags=["meta"])
def categories():
    return CATEGORIES
