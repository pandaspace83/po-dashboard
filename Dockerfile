# One image, two commands (ARCHITECTURE 18.1): `po-dashboard serve` (the app, exactly one process) and
# `po-dashboard reader` (the reader container's supervisor, 18.2). No secret, document or database is ever baked in
# (DEC-13). Users: app 10001 (the app; its group may enter the reader's socket folder), worker 10003 (reads documents).
FROM python:3.13-slim-bookworm AS build
COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev

FROM python:3.13-slim-bookworm
# Tesseract for scanned pages (English only) and restic for the nightly encrypted backups (ARCHITECTURE 18.7).
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng restic tzdata \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 app && useradd --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app \
    && groupadd --gid 10003 worker \
    && useradd --uid 10003 --gid worker --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin worker \
    && mkdir /data && chown app:app /data \
    && mkdir -p /run/reader && chown root:app /run/reader && chmod 0750 /run/reader
COPY --from=build /app /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PO_DASHBOARD_DATA=/data
USER app
WORKDIR /app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"
ENTRYPOINT ["po-dashboard"]
CMD ["serve"]
