FROM python:3.12-slim
WORKDIR /app
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-advanced.txt
COPY backend ./backend
COPY dist ./dist
RUN useradd -m appuser && mkdir -p /app/data && chown -R appuser:appuser /app/data
USER appuser
ENV SQLITE_PATH=/app/data/resolveai.db
EXPOSE 8000
CMD ["sh","-c","uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
