# One image, two commands (ARCHITECTURE 18.1): `po-dashboard serve` (the app, exactly one process) and
# `po-dashboard reader` (the reader container's supervisor, 18.2). No secret, document or database is ever baked in
# (DEC-13). Users: app 10001 (the app; its group may enter the reader's socket folder), worker 10003 (reads documents).
# Base images are pinned by digest, so a build uses exactly what was checked; Dependabot proposes newer ones weekly.
FROM python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3 AS build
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

# restic, built from its released source (TC-SEC-08, ARCHITECTURE 19.5, DEC-111). Not Debian 12's (Go 1.19, 95 known Go
# issues) and not restic's own binary, whose Go 1.27.4 and older parts have known issues in code restic uses to reach
# Azure. The source is checked against the checksum restic publishes; the parts are restic's own go.mod with three raised
# (deploy/restic/go.mod), checked against go.sum. Built without the `selfupdate` tag, so restic cannot replace itself.
FROM golang:1.27.5-alpine@sha256:8a75a689dd0c842764e6df05ff6d8a06fd2c2824f3668352f747bef28e6b39fa AS restic
ARG RESTIC_VERSION=0.20.0
ARG RESTIC_SOURCE_SHA256=7def5bbe05e62640f7b030b865b6f304701fd876f7836f5a6a603b56e1f4e30a
ENV CGO_ENABLED=0 GOTOOLCHAIN=local GOFLAGS=-mod=readonly
WORKDIR /src
RUN wget -q -O /tmp/restic.tar.gz "https://github.com/restic/restic/releases/download/v${RESTIC_VERSION}/restic-${RESTIC_VERSION}.tar.gz" \
    && echo "${RESTIC_SOURCE_SHA256}  /tmp/restic.tar.gz" | sha256sum -c - \
    && tar -xzf /tmp/restic.tar.gz --strip-components=1 && rm /tmp/restic.tar.gz
COPY deploy/restic/go.mod deploy/restic/go.sum ./
RUN go mod download && go mod verify
RUN go build -trimpath -tags disable_grpc_modules -ldflags "-s -w -X main.version=${RESTIC_VERSION}" -o /restic ./cmd/restic \
    && /restic version

FROM python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3 AS base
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
