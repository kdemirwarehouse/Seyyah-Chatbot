FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SEYYAH_DATA_DIR=/app/data

WORKDIR /app
COPY pyproject.toml README.md ./
COPY seyyah ./seyyah
COPY data ./data
RUN pip install --no-cache-dir . && useradd --create-home app
USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import os,urllib.request as u; u.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT','8000'))" || exit 1
# Railway PORT değişkenini verir; yerelde 8000
CMD ["sh", "-c", "uvicorn seyyah.api:app_factory --factory --host 0.0.0.0 --port ${PORT:-8000}"]
