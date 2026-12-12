FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# 1) dependencies first (cached unless requirements.txt changes)
COPY requirements.txt .
RUN pip install -r requirements.txt

# 2) app code, owned by a non-root user (security best practice)
RUN useradd --create-home appuser && mkdir -p /data && chown appuser /app /data
COPY --chown=appuser . .
USER appuser

# 3) bake the data into the image: fetch recalls + build the vector index
ARG RECALLS_SINCE=2021-01-01
RUN python -m ingestion.fetch_recalls --since ${RECALLS_SINCE} \
 && python -m ingestion.build_index

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:' + __import__('os').environ.get('PORT','8000') + '/health')"

# hosts like Render set $PORT; default to 8000 locally
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
