#!/usr/bin/env bash
# The only thing the support user may run, as root (GL-5, ARCHITECTURE 18.12, OPERATIONS 18). Five fixed actions and
# nothing else: no shell, no arguments, no container shell, no files. The data stays where only the app reads it.
#   status    which containers run and whether they are healthy
#   bundle    counts, times and fixed words about how the app is doing (no document text)
#   logs      the last 300 lines of the app's and the reader's logs (ids and counts, never document text)
#   restart   restart both containers
#   rollback  go back to the image that ran before the last install, if there is one
set -euo pipefail
APP=${PO_SUPPORT_DIR:-/opt/po-dashboard}
[ $# = 1 ] || { echo "usage: support.sh status|bundle|logs|restart|rollback" >&2; exit 2; }
cd "$APP"
case "$1" in
  status)   exec docker compose ps ;;
  bundle)   exec docker compose exec -T app po-dashboard support-bundle ;;
  logs)     exec docker compose logs --no-color --tail 300 app reader ;;
  restart)  exec docker compose restart ;;
  rollback)
    [ -f .env.previous ] || { echo "There is no earlier install to go back to." >&2; exit 1; }
    cp .env .env.rolled-back-from
    cp .env.previous .env
    exec docker compose up -d --no-build ;;
  *) echo "usage: support.sh status|bundle|logs|restart|rollback" >&2; exit 2 ;;
esac
