FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY app/web/package*.json app/web/
RUN cd app/web && npm ci
COPY app/ui app/ui
COPY app/web app/web
RUN cd app/web && npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src src
COPY app/__init__.py app/__init__.py
COPY app/contracts app/contracts
COPY app/agents app/agents
COPY app/orchestrator app/orchestrator
COPY app/domain app/domain
COPY --from=frontend /build/app/web/dist app/web/dist
ENV PYTHONPATH=/app/src:/app
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "team_amazon.api:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
