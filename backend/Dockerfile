FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml README.md ./
COPY backend/factorforge ./backend/factorforge
RUN pip install --no-cache-dir fastapi==0.135.3 'uvicorn[standard]==0.42.0' pandas==2.3.2 numpy==2.2.6 python-multipart==0.0.34
RUN useradd --create-home --uid 10001 appuser && mkdir -p /app/data/imports && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
CMD ["uvicorn", "factorforge.api.main:app", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000"]
