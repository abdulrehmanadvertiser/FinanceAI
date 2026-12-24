# The whole app in one container: FastAPI serves the API and the built React app.

FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
# "today" and "this month" must follow Pakistan time, not the server's clock
ENV TZ=Asia/Karachi FINANCEAI_ONLINE=1 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/app backend/app
COPY ml/models/category_clf.joblib ml/models/intent_clf.joblib ml/models/
COPY ml/models/ner_v2_seed1/model-best ml/models/ner_v2_seed1/model-best
COPY --from=web /web/dist frontend/dist
RUN useradd --create-home financeai
USER financeai
CMD ["sh", "-c", "exec uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port ${PORT:-10000}"]
