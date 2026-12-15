# One image, two commands (ARCHITECTURE 18.1): `po-dashboard serve` (the app, exactly one process) and
# `po-dashboard reader` (the reader container's supervisor, 18.2). No secret, document or database is ever baked in
# (DEC-13). Users: app 10001 (the app; its group may enter the reader's socket folder), worker 10003 (reads documents).
# Base images are pinned by digest, so a build uses exactly what was checked; Dependabot proposes newer ones weekly.
FROM python:3.15-slim-bookworm@sha256:703fe652e2a2e47adbeaad9e7513221004a80f013c7c2e01a5ddccf2854c43cc AS build
COPY --from=ghcr.io/astral-sh/uv:0.12@sha256:3af4716e991d6956a41e573eab705d0ee08500cd829ed30293eb8472f372c65a /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev

# The tests' own environment: the same packages plus the dev group (pytest, ruff, mypy)
FROM build AS build-dev
RUN uv sync --frozen

# restic from its own release, not Debian 12's, which is built with Go 1.19 and carries 95 known Go issues (TC-SEC-08).
# An exact release, checked against the checksum written here before it is used.
FROM python:3.15-slim-bookworm@sha256:703fe652e2a2e47adbeaad9e7513221004a80f013c7c2e01a5ddccf2854c43cc AS restic
ARG TARGETARCH
ARG RESTIC_VERSION=0.20.0
ARG RESTIC_SHA256_amd64=0ccd9fa7885074a24603b051e01bf9bd8b5e45d6a1791e9d9887e9e9372107f7
ARG RESTIC_SHA256_arm64=1188daded239bccb5952a01d2ad33e77a0d3dc34f9d9fc1e7fdda618d44938ef
RUN set -eu; \
    case "$TARGETARCH" in amd64) sum="$RESTIC_SHA256_amd64" ;; arm64) sum="$RESTIC_SHA256_arm64" ;; \
      *) echo "no pinned restic for $TARGETARCH"; exit 1 ;; esac; \
    python -c "import bz2, hashlib, sys, urllib.request; v, a, s = sys.argv[1:4]; \
url = f'https://github.com/restic/restic/releases/download/v{v}/restic_{v}_linux_{a}.bz2'; \
data = urllib.request.urlopen(url, timeout=120).read(); \
sys.exit('restic: checksum mismatch') if hashlib.sha256(data).hexdigest() != s else None; \
open('/restic', 'wb').write(bz2.decompress(data))" "$RESTIC_VERSION" "$TARGETARCH" "$sum"; \
    chmod 0755 /restic; /restic version

FROM python:3.15-slim-bookworm@sha256:703fe652e2a2e47adbeaad9e7513221004a80f013c7c2e01a5ddccf2854c43cc AS base
# Tesseract for scanned pages (English only); every Debian package brought up to its latest security update when the
# image is built, so a fix published for Debian 12 is in the next build (TC-SEC-08). restic comes from its own stage.
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tzdata \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 app && useradd --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app \
    && groupadd --gid 10003 worker \
    && useradd --uid 10003 --gid worker --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin worker \
    && mkdir /data && chown app:app /data \
    && mkdir -p /run/reader && chown root:app /run/reader && chmod 0750 /run/reader
# /usr/bin, because the backup code runs restic with PATH=/usr/bin:/bin only (ops/offsite.py): nothing elsewhere is run
COPY --from=restic /restic /usr/bin/restic
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PO_DASHBOARD_DATA=/data
WORKDIR /app

# CI only (`docker build --target test`): the runtime image with the dev packages and the tests, so the whole suite runs
# on Linux, as the app user, against the reader container (ARCHITECTURE 18.9). Never shipped.
FROM base AS test
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
COPY --from=build-dev /app /app
COPY tests ./tests
COPY evals ./evals
COPY scripts ./scripts
COPY test-evidence ./test-evidence
COPY docs ./docs
COPY .github ./.github
COPY deploy ./deploy
COPY Dockerfile ./Dockerfile
USER app
ENTRYPOINT ["pytest"]
CMD ["-q", "-p", "no:cacheprovider"]

# The image that ships: this stage must stay last, so a plain `docker build .` makes it.
FROM base AS runtime
COPY --from=build /app /app
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"
ENTRYPOINT ["po-dashboard"]
CMD ["serve"]
