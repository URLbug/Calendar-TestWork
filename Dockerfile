FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_PATH=/data/calendar.db

WORKDIR /app
COPY backend/ ./backend/
COPY frontend/ ./frontend/
RUN mkdir -p /data && useradd --create-home --uid 10001 calendar \
    && chown calendar:calendar /data
USER calendar
EXPOSE 8000
CMD ["python", "-m", "backend.server"]
