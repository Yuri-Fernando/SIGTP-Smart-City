FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 SIGTP_DB=/app/runtime/sigtp.sqlite3
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend /app/backend
COPY frontend /app/frontend
COPY datasets /app/datasets
RUN mkdir -p /app/runtime
EXPOSE 8000
CMD ["uvicorn", "sigtp.api:app", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000"]
