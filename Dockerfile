# Streamlit dashboard. Scores with pandas only: no Java or Spark runtime in the image.
# Build after `make train && make evaluate` so models/*.joblib are in the build context;
# without them the app still starts and tells the user to run `make train`.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_DEFAULT_TIMEOUT=120 \
    PYTHONPATH=/app/src \
    MPLCONFIGDIR=/tmp/matplotlib

WORKDIR /app

COPY requirements-app.txt .
RUN pip install -r requirements-app.txt

RUN useradd --create-home --uid 1000 appuser

# config.py resolves paths from the repo root (/app), so the repo layout is kept.
COPY --chown=appuser:appuser config/ config/
COPY --chown=appuser:appuser src/ src/
COPY --chown=appuser:appuser app/ app/
COPY --chown=appuser:appuser .streamlit/ .streamlit/
COPY --chown=appuser:appuser reports/ reports/
COPY --chown=appuser:appuser models/ models/
COPY --chown=appuser:appuser tests/fixtures/sample_transactions.csv tests/fixtures/

USER appuser

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health', timeout=4)"

CMD ["python", "-m", "streamlit", "run", "app/streamlit_app.py", \
     "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
