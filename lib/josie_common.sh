#!/usr/bin/env bash
# shellcheck disable=SC2034  # SUDO is consumed by scripts that source this library
# Shared helpers for JOSIE-CORE. Use: . "$(dirname "$0")/lib/josie_common.sh"
SUDO=""
if [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1; then SUDO="sudo"; fi
log() { printf '[%s] %s\n' "$(date +%T)" "$*"; }
die() { log "ERROR: $*"; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || die "missing command: $1"; }
require_env() { for v in "$@"; do [ -n "${!v:-}" ] || die "set $v in your environment first"; done; }
find_adb_port() {
  nmap -p 30000-49000 "$1" --open -Pn 2>/dev/null | grep -E '^[0-9]+/tcp +open' | head -1 | cut -d/ -f1
}
safe_push() {
  local branch="${2:-main}"
  git add -A
  git diff --cached --quiet || git commit -m "$1"
  git pull --rebase origin "$branch" && git push origin "$branch"
}
