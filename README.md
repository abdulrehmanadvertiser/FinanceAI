# FinanceAI

AI-Powered Personal Finance and Expense Intelligence System Using NLP
The Islamia University of Bahawalpur - NLP Course Project

## Structure
- `backend/` - FastAPI application (Python 3.12)
- `frontend/` - React + Vite dashboard (not created yet)
- `ml/` - datasets, training code and trained models for the NLP pipeline
- `docs/` - project documentation

## Run the backend (Windows PowerShell)
```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --app-dir backend
```
Then open http://127.0.0.1:8000/docs
