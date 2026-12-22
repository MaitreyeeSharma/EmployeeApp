# syntax=docker/dockerfile:1

# ---- Build stage: compile wheels for the app and all dependencies ----------------------------
FROM python:3.12-slim AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build
COPY pyproject.toml README.md ./
COPY src ./src
RUN python -m pip wheel --wheel-dir /wheels .

# ---- Runtime stage: install wheels only, run as an unprivileged user -------------------------
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    WORKFORCE_DB_PATH=/app/data/workforce.db \
    WORKFORCE_LOG_LEVEL=INFO \
    ALLOWED_WEBSOCKET_ORIGIN=localhost:5006

RUN groupadd --system app \
    && useradd --system --gid app --home-dir /app --no-create-home app

WORKDIR /app
RUN --mount=type=bind,from=builder,source=/wheels,target=/wheels \
    python -m pip install --no-index --find-links=/wheels workforce-analytics

COPY app.py ./
RUN mkdir -p /app/data && chown -R app:app /app

USER app
EXPOSE 5006
VOLUME ["/app/data"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5006/liveness', timeout=4)"]

# Shell form via sh -c so ALLOWED_WEBSOCKET_ORIGIN can be set at `docker run` time.
CMD ["sh", "-c", "exec panel serve app.py --address 0.0.0.0 --port 5006 --allow-websocket-origin \"$ALLOWED_WEBSOCKET_ORIGIN\" --liveness"]
