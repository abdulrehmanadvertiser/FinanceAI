"""
FinanceAI - FastAPI entry point.

Run from the project root (with .venv activated):
    uvicorn app.main:app --reload --app-dir backend
"""
from datetime import datetime, timezone

from fastapi import FastAPI

# The FastAPI "app" object is what Uvicorn serves.
# title/version/description appear on the auto-generated docs page (/docs).
app = FastAPI(
    title="FinanceAI API",
    version="0.1.0",
    description=(
        "AI-Powered Personal Finance and Expense Intelligence System "
        "using NLP - backend API."
    ),
)


@app.get("/")
def root():
    """Welcome endpoint: confirms the API is reachable."""
    return {
        "message": "Welcome to the FinanceAI API",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    """Health check: used later by the frontend (and by us) to see if the backend is up."""
    return {
        "status": "ok",
        "service": "financeai-backend",
        "version": app.version,
        "time": datetime.now(timezone.utc).isoformat(),
    }
