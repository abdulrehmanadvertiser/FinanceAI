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
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from . import auth
from .config import CATEGORIES, CORS_ORIGINS, DATABASE_URL, FRONTEND_DIST, LOGIN_REQUIRED
from .database import engine, init_db
from .routes import assistant, chats, me, messages, reports, system, transactions


@asynccontextmanager
async def lifespan(app: FastAPI):
    auth.check_settings()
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
    # the API documentation is only for the laptop, not for the public internet
    **({"docs_url": None, "redoc_url": None, "openapi_url": None} if LOGIN_REQUIRED else {}),
)

app.middleware("http")(auth.require_login)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(me.router)
app.include_router(messages.router)
app.include_router(transactions.router)
app.include_router(reports.router)
app.include_router(assistant.router)
app.include_router(chats.router)
app.include_router(system.router)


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


class WebApp(StaticFiles):
    """The built React app. Only the files in /assets have a new name in every
    version; all others are checked for a new version each time."""

    def file_response(self, full_path, *args, **kwargs):
        response = super().file_response(full_path, *args, **kwargs)
        in_assets = "assets" in str(full_path).replace("\\", "/").split("/")
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable" if in_assets else "no-cache"
        return response


if FRONTEND_DIST.is_dir():
    app.mount("/", WebApp(directory=FRONTEND_DIST, html=True), name="web")      # last: /api comes first
else:
    @app.get("/")
    def root():
        """Welcome endpoint: confirms the API is reachable."""
        return {"message": "Welcome to the FinanceAI API", "docs": "/docs"}
