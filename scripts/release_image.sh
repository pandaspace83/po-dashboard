#!/usr/bin/env bash
# Builds the runtime image and pushes it under a version tag and the commit's short id, then prints its digest
# (GL-4, ARCHITECTURE 18.9, TC-OPS-17). Usage: scripts/release_image.sh <registry>/<owner>/<name> <vN.N.N>
# The caller has already signed in to the registry (the release workflow does, with the job's own token). The image holds
# the code and its packages only: no secret, no document, no data (.dockerignore, DEC-13), which the script also checks.
set -euo pipefail
cd "$(dirname "$0")/.."
REPO=${1:?usage: release_image.sh <registry>/<owner>/<name> <vN.N.N>}
TAG=${2:?usage: release_image.sh <registry>/<owner>/<name> <vN.N.N>}
case "$TAG" in v[0-9]*.[0-9]*.[0-9]*) ;; *) echo "The tag must look like v1.2.3, not $TAG."; exit 1 ;; esac
case "$REPO" in *[A-Z]*) echo "A registry name must be lower case: $REPO"; exit 1 ;; esac
docker info >/dev/null 2>&1 || { echo "Start Docker first."; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "The working tree is not clean; release from a committed state."; exit 1; }
SHA=$(git rev-parse --short=12 HEAD)

# --pull --no-cache: every release has the Debian security updates published today, never a Mac's old layers (DEF-067)
docker build --pull --no-cache -t "$REPO:$TAG" -t "$REPO:$SHA" .
# nothing that must stay out of an image that is public (DEC-13)
leftovers=$(docker run --rm --entrypoint sh "$REPO:$TAG" -c 'ls -d /app/real-docs /app/tests /app/data /app/.git /app/deploy 2>/dev/null; find /app /data /run /root /home -xdev \( -name "*.pem" -o -name "*.key" -o -name "app.env" -o -name "*.sqlite*" -o -name "*.db" \) -not -path "/app/.venv/*" 2>/dev/null' || true)
[ -z "$leftovers" ] || { echo "The image holds files that must not be in it: $leftovers"; exit 1; }
# it starts and answers
docker run --rm "$REPO:$TAG" --help >/dev/null

docker push "$REPO:$TAG"
docker push "$REPO:$SHA"
DIGEST=$(docker image inspect "$REPO:$TAG" --format '{{index .RepoDigests 0}}')
echo "Pushed $DIGEST"
