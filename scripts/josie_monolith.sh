#!/usr/bin/env bash
# Consolidated replacement for josie_omnibus / josie_perfect / monolith_engine / final_core_handshake.
# Required env: TARGET_IP
# Optional env: ADB_PORT, DPI (default 411), INSTALL_DEPS=1, DO_PUSH=1, FIRECRAWL_API_KEY
HERE="$(cd "$(dirname "$0")" && pwd)"
. "$HERE/../lib/josie_common.sh"
require_env TARGET_IP
DPI="${DPI:-411}"

if [ "${INSTALL_DEPS:-0}" = "1" ]; then
  log "Installing dependencies"
  $SUDO apt-get update -y && $SUDO apt-get install -y nmap adb git gh python3-pip || die "apt failed"
  [ -n "${FIRECRAWL_API_KEY:-}" ] && pip3 install --break-system-packages -q firecrawl-py google-generativeai
fi
need adb

PORT="${ADB_PORT:-}"
if [ -z "$PORT" ]; then
  need nmap
  log "Scanning $TARGET_IP for Wireless Debugging port"
  PORT="$(find_adb_port "$TARGET_IP")"
fi
[ -n "$PORT" ] || die "no ADB port found; set ADB_PORT"

adb start-server >/dev/null 2>&1
adb connect "$TARGET_IP:$PORT"
sleep 2
if adb devices | grep -q "$TARGET_IP:$PORT.*device"; then
  log "Connected on $PORT; setting density $DPI"
  adb -s "$TARGET_IP:$PORT" shell "wm density $DPI"
  adb -s "$TARGET_IP:$PORT" shell "cmd notification post -t JOSIE-CORE Monolith 'Bridge active on $PORT'"
else
  die "handshake failed; turn Wireless Debugging on"
fi

if [ "${DO_PUSH:-0}" = "1" ]; then
  cd "$HERE/.." || die "repo root missing"
  safe_push "Monolith sync: port $PORT, ${DPI} dpi"
fi
