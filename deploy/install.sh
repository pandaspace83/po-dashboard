#!/usr/bin/env bash
# Installs the pilot inside the client's WSL2 Ubuntu (GL-5, ARCHITECTURE 18.1, 18.4, OPERATIONS 17 part C to E).
# Run as root, in WSL, after OPERATIONS 17 parts A and B are ticked. Safe to run again: it never replaces a secret that
# is already there (a new backup password would lock every old backup), and says what it changed.
#
#   sudo ./install.sh --image ghcr.io/OWNER/po-dashboard@sha256:... --tenant-id ID --client-id ID \
#     --mailbox purchasing@company.example --other-mailbox someone.else@company.example --host pc.tailnet.ts.net \
#     --model claude-... --effort high --daily-token-limit 2000000 \
#     --backup-windows-path 'C:\Users\NAME\OneDrive\po-dashboard-backups'
#
# Secrets (ARCHITECTURE 18.4) are asked for without echo, or read from files in --secrets-from DIR named
# anthropic-api-key, graph-certificate-pem and graph-certificate-thumbprint. They are never arguments, never in app.env,
# never printed. The backup password is made here, shown once, and typed back to prove it was written down.
# Support access (OPERATIONS 18) is OFF unless asked for: --enable-support-access makes the user po-support, who can run
# only deploy/support.sh's five actions as root; --disable-support-access removes the user. Tailscale's SSH door for that
# user is opened and closed by tailscale-setup.sh --support-ssh on|off.
# For tests: PO_INSTALL_ROOT puts every file under a folder; PO_INSTALL_SKIP is a comma list of wsl, docker, start.
set -euo pipefail

ROOT=${PO_INSTALL_ROOT:-}
SKIP=",${PO_INSTALL_SKIP:-},"
APP_UID=10001
APP="$ROOT/opt/po-dashboard"
say() { echo "$*"; }
die() { echo "STOP: $*" >&2; exit 1; }
skipping() { case "$SKIP" in *",$1,"*) return 0 ;; *) return 1 ;; esac; }

IMAGE= TENANT= CLIENT= MAILBOX= OTHER= HOST= MODEL= EFFORT= LIMIT= BACKUP_WIN= BACKUP_DIR=/mnt/backup FROM= DAYS=0 QUIET=0 SUPPORT=
while [ $# -gt 0 ]; do
  case "$1" in
    --image) IMAGE=${2:-}; shift 2 ;; --tenant-id) TENANT=${2:-}; shift 2 ;; --client-id) CLIENT=${2:-}; shift 2 ;;
    --mailbox) MAILBOX=${2:-}; shift 2 ;; --other-mailbox) OTHER=${2:-}; shift 2 ;; --host) HOST=${2:-}; shift 2 ;;
    --model) MODEL=${2:-}; shift 2 ;; --effort) EFFORT=${2:-}; shift 2 ;; --daily-token-limit) LIMIT=${2:-}; shift 2 ;;
    --backup-windows-path) BACKUP_WIN=${2:-}; shift 2 ;; --backup-dir) BACKUP_DIR=${2:-}; shift 2 ;;
    --secrets-from) FROM=${2:-}; shift 2 ;; --days) DAYS=${2:-}; shift 2 ;; --non-interactive) QUIET=1; shift ;;
    --enable-support-access) SUPPORT=on; shift ;; --disable-support-access) SUPPORT=off; shift ;;
    *) die "unknown option $1" ;;
  esac
done

# ---- 1. what is asked for must look right, before anything is changed
[[ "$IMAGE" =~ ^[a-z0-9./:_-]+@sha256:[0-9a-f]{64}$ ]] || die "--image must be pinned by digest (name@sha256:...), so the install is exactly what was tested"
[[ "$TENANT" =~ ^[A-Za-z0-9.-]+$ ]] || die "--tenant-id is the Microsoft 365 directory id (letters, digits, dots, dashes)"
[[ "$CLIENT" =~ ^[A-Za-z0-9.-]+$ ]] || die "--client-id is the app registration's application id"
[[ "$MAILBOX" =~ ^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+$ ]] || die "--mailbox must be the purchasing mailbox's address"
[[ "$OTHER" =~ ^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+$ ]] || die "--other-mailbox: another mailbox in the company, used to prove the app is refused it"
[ "${MAILBOX,,}" != "${OTHER,,}" ] || die "--other-mailbox must be a different mailbox"
[[ "$HOST" =~ ^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$ ]] || die "--host is the name people reach the app by (the PC's name on the tailnet)"
[[ "$MODEL" =~ ^claude-[A-Za-z0-9.-]+$ ]] || die "--model is the Claude model the bake-off picked"
case "$EFFORT" in low|medium|high|xhigh|max) ;; *) die "--effort is low, medium, high, xhigh or max (the bake-off's pick)" ;; esac
[[ "$LIMIT" =~ ^[1-9][0-9]*$ ]] || die "--daily-token-limit is a whole number: the most tokens the app may use in a day"
[[ "$DAYS" =~ ^[0-9]+$ ]] && [ "$DAYS" -le 365 ] || die "--days is 0 to 365"
[[ "$BACKUP_DIR" = /* ]] || die "--backup-dir must be a full path"
if ! skipping wsl; then [ -n "$BACKUP_WIN" ] || die "--backup-windows-path is the OneDrive folder for backups, as Windows names it"; fi
[ -z "$BACKUP_WIN" ] || [[ "$BACKUP_WIN" =~ ^[A-Za-z]:\\[^[:cntrl:]]+$ ]] || die "--backup-windows-path must look like C:\\Users\\NAME\\OneDrive\\folder"
[ -z "$FROM" ] || [ -d "$FROM" ] || die "--secrets-from is not a folder"

# ---- 2. this machine
if [ -z "$ROOT" ]; then
  [ "$(id -u)" = 0 ] || die "run as root (sudo)"
  [ "$(uname -s)" = Linux ] || die "this runs inside WSL (Linux)"
fi
if ! skipping wsl; then
  grep -qi microsoft /proc/version 2>/dev/null || die "this is not WSL"
fi
if ! skipping docker; then command -v docker >/dev/null || die "Docker Engine is not installed in WSL"; docker info >/dev/null 2>&1 || die "Docker is not running"; fi
mkdir -p "$ROOT/etc" "$APP"

# ---- 3. WSL settings: no C: drive, no Windows programs, systemd, the one backup folder (18.1)
WSLCONF=$'[boot]\nsystemd=true\n\n[automount]\nenabled=false\nmountFsTab=true\n\n[interop]\nenabled=false\nappendWindowsPath=false\n'
if [ "$(cat "$ROOT/etc/wsl.conf" 2>/dev/null || true)" != "${WSLCONF%$'\n'}" ]; then
  [ ! -f "$ROOT/etc/wsl.conf" ] || cp "$ROOT/etc/wsl.conf" "$ROOT/etc/wsl.conf.before-po-dashboard"
  printf '%s' "$WSLCONF" > "$ROOT/etc/wsl.conf"; WSL_CHANGED=1; say "changed: /etc/wsl.conf"
else WSL_CHANGED=0; say "unchanged: /etc/wsl.conf"; fi
if [ -n "$BACKUP_WIN" ]; then
  esc=${BACKUP_WIN// /\\040}
  line="$esc $BACKUP_DIR drvfs uid=$APP_UID,gid=$APP_UID,umask=077 0 0 # po-dashboard backup folder"
  touch "$ROOT/etc/fstab"; grep -v "# po-dashboard backup folder" "$ROOT/etc/fstab" > "$ROOT/etc/fstab.new" || true
  echo "$line" >> "$ROOT/etc/fstab.new"; mv "$ROOT/etc/fstab.new" "$ROOT/etc/fstab"; say "set: the backup folder line in /etc/fstab"
fi
mkdir -p "$ROOT$BACKUP_DIR"
if ! skipping wsl; then
  if [ "$WSL_CHANGED" = 1 ]; then
    say ""; say "WSL's settings changed. In Windows run 'wsl --shutdown', start Ubuntu again and run this command again: nothing else has been done yet."; exit 0
  fi
  [ -z "$(ls -A /mnt/c 2>/dev/null)" ] || die "Linux can still see the C: drive. Check /etc/wsl.conf (automount enabled=false) and 'wsl --shutdown'"
fi

# ---- 4. secrets: owner-only files for the app's user, never replaced here
SECRETS="$APP/secrets"; mkdir -p "$SECRETS"; chmod 0700 "$SECRETS"
put_secret() {  # name, value
  local file="$SECRETS/$1" tmp; tmp=$(umask 077; mktemp "$SECRETS/.new.XXXXXX")
  printf '%s\n' "$2" > "$tmp"; chmod 0400 "$tmp"; chown "$APP_UID:$APP_UID" "$tmp" 2>/dev/null || [ -n "$ROOT" ]; mv "$tmp" "$file"
  say "saved: secret $1 (read-only, owner $APP_UID)"
}
have() { [ -s "$SECRETS/$1" ]; }
ask() {  # name, prompt, hidden?
  local value=""
  if [ -n "$FROM" ] && [ -s "$FROM/$1" ]; then value=$(tr -d '\r' < "$FROM/$1"); [ -z "$ROOT" ] || :
  elif [ "$QUIET" = 1 ]; then die "--non-interactive needs $1 in --secrets-from"
  elif [ "${3:-}" = hidden ]; then read -r -s -p "$2: " value; echo >&2 # not stdout: that is the answer
  else read -r -p "$2: " value; fi
  printf '%s' "$value"
}
if have anthropic-api-key; then say "kept: secret anthropic-api-key"; else
  v=$(ask anthropic-api-key "The Anthropic API key (typing is hidden)" hidden)
  [[ "$v" =~ ^sk-ant-[A-Za-z0-9_-]{20,}$ ]] || die "that does not look like an Anthropic API key (sk-ant-...)"; put_secret anthropic-api-key "$v"; unset v
fi
if have graph-certificate-pem; then say "kept: secret graph-certificate-pem"; else
  if [ -n "$FROM" ] && [ -s "$FROM/graph-certificate-pem" ]; then v=$(tr -d '\r' < "$FROM/graph-certificate-pem")
  elif [ "$QUIET" = 1 ]; then die "--non-interactive needs graph-certificate-pem in --secrets-from"
  else read -r -p "Path of the certificate file (.pem with the private key) the administrator made: " path; [ -f "$path" ] || die "no such file"; v=$(tr -d '\r' < "$path"); fi
  case "$v" in *"PRIVATE KEY-----"*) ;; *) die "that file has no private key in it" ;; esac
  put_secret graph-certificate-pem "$v"; unset v
fi
if have graph-certificate-thumbprint; then say "kept: secret graph-certificate-thumbprint"; else
  v=$(ask graph-certificate-thumbprint "The certificate's thumbprint (40 letters and digits)")
  v=${v//[: ]/}; v=${v^^}; [[ "$v" =~ ^[0-9A-F]{40}$ ]] || die "a thumbprint is 40 hexadecimal characters"; put_secret graph-certificate-thumbprint "$v"
fi
if have backup-password; then say "kept: secret backup-password (a new one would lock every old backup)"; else
  pw=$(LC_ALL=C tr -dc 'A-HJ-NP-Za-km-z2-9' < /dev/urandom | head -c 28 || true); [ "${#pw}" = 28 ] || die "could not make a password"
  say ""; say "THE BACKUP PASSWORD (shown once; the client keeps a printed copy in a safe place; without it no backup can be read):"; say ""; say "    $pw"; say ""
  if [ "$QUIET" = 1 ]; then say "(--non-interactive: not asked to type it back)"; else
    read -r -p "Type it here to show it was written down: " again; [ "$again" = "$pw" ] || die "it did not match; nothing saved. Run this again"
  fi
  put_secret backup-password "$pw"; unset pw again
fi
chown "$APP_UID:$APP_UID" "$SECRETS" 2>/dev/null || [ -n "$ROOT" ]; chmod 0500 "$SECRETS"

# ---- 5. settings (no secret in them) and the compose file
tz=$(cat "$ROOT/etc/timezone" 2>/dev/null || true)
umask 027
cat > "$APP/app.env" <<ENV
PO_DASHBOARD_PROVIDER=anthropic
PO_DASHBOARD_APPROVED_PROVIDERS=anthropic
PO_DASHBOARD_MODEL=$MODEL
PO_DASHBOARD_EFFORT=$EFFORT
PO_DASHBOARD_DAILY_TOKEN_LIMIT=$LIMIT
PO_DASHBOARD_ALLOWED_HOSTS=$HOST
PO_DASHBOARD_GRAPH_TENANT_ID=$TENANT
PO_DASHBOARD_GRAPH_CLIENT_ID=$CLIENT
${tz:+TZ=$tz}
ENV
if [ -f "$APP/.env" ] && ! grep -qx "PO_DASHBOARD_IMAGE=$IMAGE" "$APP/.env"; then cp "$APP/.env" "$APP/.env.previous"; say "kept: the earlier image setting, for a roll back"; fi
cat > "$APP/.env" <<ENV
PO_DASHBOARD_IMAGE=$IMAGE
PO_DASHBOARD_ENV_FILE=./app.env
PO_DASHBOARD_BACKUP_DIR=$BACKUP_DIR
ENV
cp "$(dirname "$0")/compose.yaml" "$APP/compose.yaml"
cp "$(dirname "$0")/tailscale-setup.sh" "$APP/tailscale-setup.sh"; chmod 0755 "$APP/tailscale-setup.sh"
cp "$(dirname "$0")/support.sh" "$APP/support.sh"; chmod 0755 "$APP/support.sh"; chown root:root "$APP/support.sh" 2>/dev/null || [ -n "$ROOT" ]
say "written: $APP/app.env, .env, compose.yaml, tailscale-setup.sh and support.sh"
SUDOERS="$ROOT/etc/sudoers.d/po-dashboard-support"
if [ "$SUPPORT" = on ]; then
  mkdir -p "$ROOT/etc/sudoers.d"
  { for a in status bundle logs restart rollback; do echo "po-support ALL=(root) NOPASSWD: /opt/po-dashboard/support.sh $a"; done; } > "$SUDOERS.new"
  chmod 0440 "$SUDOERS.new"
  if command -v visudo >/dev/null; then visudo -cf "$SUDOERS.new" >/dev/null || { rm -f "$SUDOERS.new"; die "the support rules did not pass visudo"; }; fi
  mv "$SUDOERS.new" "$SUDOERS"
  if [ -z "$ROOT" ]; then id po-support >/dev/null 2>&1 || useradd --create-home --shell /bin/bash --comment "PO Dashboard support" po-support; passwd -l po-support >/dev/null; fi
  say "support access: the user po-support may run support.sh status, bundle, logs, restart and rollback, and nothing else"
  say "next: tailscale-setup.sh --support-ssh on, and the end date goes in the tailnet's access policy (docs/TAILSCALE.md)"
elif [ "$SUPPORT" = off ]; then
  rm -f "$SUDOERS"
  if [ -z "$ROOT" ] && id po-support >/dev/null 2>&1; then userdel -r po-support 2>/dev/null || true; fi
  say "support access: removed (the user po-support and its rules). Now run tailscale-setup.sh --support-ssh off"
fi

# ---- 6. start, then prove the mailbox scope and record the mailbox
if skipping docker || skipping start; then say "not started (test run)"; else
  cd "$APP"
  docker compose pull
  docker compose up -d --no-build
  for _ in $(seq 60); do [ "$(docker compose ps --format '{{.Health}}' app 2>/dev/null)" = healthy ] && break; sleep 2; done
  [ "$(docker compose ps --format '{{.Health}}' app)" = healthy ] || die "the app is not healthy: docker compose logs app"
  say "the app is up"
  docker compose exec -T app po-dashboard mailbox connect-graph --mailbox "$MAILBOX" --other "$OTHER" --days "$DAYS" \
    || die "the mailbox check failed: the administrator's steps (B1, B2) are not done. Fix them and run this again"
fi
say ""; say "Done."
say "Next: create the first admin:  cd $APP && docker compose exec app po-dashboard user create-admin <email>"
