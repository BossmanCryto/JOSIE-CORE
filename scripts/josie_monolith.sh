#!/usr/bin/env bash
# Consolidated replacement for josie_omnibus / josie_perfect / monolith_engine / final_core_handshake.
# Required: TARGET_IP and ADB_PORT (environment or first two arguments)
# Optional: DPI (default 411), INSTALL_DEPS=0, RUN_FIRECRAWL=1, FIRECRAWL_API_KEY
# Usage: ./josie_monolith.sh TARGET_IP ADB_PORT [DPI]

set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1

HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=../lib/josie_common.sh
. "$HERE/../lib/josie_common.sh"

log() { printf '[%s] %s\n' "$(date +%T)" "$*"; }
die() { log "ERROR: $*"; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || die "missing command: $1"; }
require_env() { for v in "$@"; do [ -n "${!v:-}" ] || die "set $v in your environment first"; done; }

TARGET_IP="${1:-${TARGET_IP:-}}"
: "${TARGET_IP:?Usage: ./josie_monolith.sh TARGET_IP ADB_PORT [DPI]}"

ADB_PORT="${2:-${ADB_PORT:-}}"
: "${ADB_PORT:?Set the Wireless debugging port shown on the device.}"
DPI="${3:-${DPI:-411}}"
INSTALL_DEPS="${INSTALL_DEPS:-0}"
RUN_FIRECRAWL="${RUN_FIRECRAWL:-0}"

require_private_ipv4() {
    local ip="$1" a b c d octet
    [[ "$ip" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]] || die "TARGET_IP must be a private or Tailscale IPv4 address"
    IFS=. read -r a b c d <<<"$ip"
    for octet in "$a" "$b" "$c" "$d"; do
        (( 10#$octet <= 255 )) || die "TARGET_IP is not a valid IPv4 address"
    done
    a=$((10#$a))
    b=$((10#$b))
    if ! (( a == 10 || a == 127 || (a == 192 && b == 168) || (a == 172 && b >= 16 && b <= 31) || (a == 100 && b >= 64 && b <= 127) )); then
        die "TARGET_IP must be in a private or Tailscale network"
    fi
}

require_private_ipv4 "$TARGET_IP"
[[ "$ADB_PORT" =~ ^[0-9]{1,5}$ ]] && (( 10#$ADB_PORT >= 1 && 10#$ADB_PORT <= 65535 )) ||
    die "ADB_PORT must be an integer from 1 to 65535"
[[ "$DPI" =~ ^[0-9]{3,4}$ ]] && (( 10#$DPI >= 120 && 10#$DPI <= 1000 )) ||
    die "DPI must be an integer from 120 to 1000"
[[ "$INSTALL_DEPS" == "0" || "$INSTALL_DEPS" == "1" ]] ||
    die "INSTALL_DEPS must be 0 or 1"
[[ "$RUN_FIRECRAWL" == "0" || "$RUN_FIRECRAWL" == "1" ]] ||
    die "RUN_FIRECRAWL must be 0 or 1"
if [ "$RUN_FIRECRAWL" = "1" ] && [ -z "${FIRECRAWL_API_KEY:-}" ]; then
    die "Set FIRECRAWL_API_KEY to enable Firecrawl mapping"
fi

log "[1/7] ENVIRONMENT & DEPENDENCY CHECK..."

if [ "$RUN_FIRECRAWL" = "1" ]; then
    log "[OK] Firecrawl mapping explicitly enabled"
else
    log "[SKIP] Firecrawl mapping is opt-in (RUN_FIRECRAWL=0)"
fi

log "[2/7] INSTALLING DEPENDENCIES..."
if [ "${INSTALL_DEPS:-0}" = "1" ]; then
    log "Installing core dependencies"
    if command -v pkg >/dev/null 2>&1; then
        pkg install -y android-tools python
    elif command -v apt-get >/dev/null 2>&1; then
        if [ "$(id -u)" -eq 0 ]; then
            apt-get update -y && apt-get install -y adb python3-pip
        elif command -v sudo >/dev/null 2>&1; then
            sudo apt-get update -y && sudo apt-get install -y adb python3-pip
        else
            die "sudo is required to install dependencies with apt"
        fi
    else
        die "No supported package manager found; install adb and Python manually"
    fi
    
    if [ "$RUN_FIRECRAWL" = "1" ]; then
        log "Installing optional Firecrawl dependencies"
        if command -v pkg >/dev/null 2>&1; then
            python3 -m pip install -q firecrawl-py
        else
            python3 -m pip install --break-system-packages -q firecrawl-py
        fi
    fi
    
    log "Dependencies installed"
else
    log "[SKIP] Dependency installation is opt-in (INSTALL_DEPS=0)"
fi

log "[3/7] ADB BRIDGE ESTABLISHMENT..."
need adb
need python3
PORT="$ADB_PORT"
SERIAL="$TARGET_IP:$PORT"
log "Using explicitly supplied ADB endpoint: $SERIAL"

adb start-server >/dev/null 2>&1
adb connect "$SERIAL" || die "ADB connection failed - check Wireless debugging and ADB_PORT"
adb devices | awk -v serial="$SERIAL" '$1 == serial && $2 == "device" { found = 1 } END { exit !found }' ||
    die "ADB did not report $SERIAL as an authorized device"

log "[4/7] HARDWARE CALIBRATION & DPI SETTING..."
# Set the display density/DPI on the device
adb -s "$SERIAL" shell wm density "$DPI" >/dev/null
adb -s "$SERIAL" shell settings put secure display_density_forced "$DPI" >/dev/null
adb -s "$SERIAL" shell cmd notification post -t JOSIE-CORE Calibrated "DPI set to $DPI" >/dev/null
log "[OK] Device calibrated at $DPI DPI"

log "[5/7] OPTIONAL FIRECRAWL WEB MAPPING..."
if [ "$RUN_FIRECRAWL" = "1" ]; then
    log "Mapping OpenWebUI explore links with Firecrawl..."
    if ! python3 - <<'PY'
import os
import sys

try:
    from firecrawl import FirecrawlApp
    app = FirecrawlApp(api_key=os.environ['FIRECRAWL_API_KEY'])
    map_result = app.map_url('https://openwebui.com/explore')
    links = map_result.get('links', []) if isinstance(map_result, dict) else getattr(map_result, 'links', [])
    print(f'[FIRECRAWL] Found {len(links)} automation paths')
    important_endpoints = []
    for link in links:
        href = link.get('href', '')
        if href and ('/chat' in href or '/api' in href or 'explore' in href or '/u' in href):
            important_endpoints.append(href)
    print(f'[FIRECRAWL] Key endpoints: {important_endpoints}')
except Exception as error:
    print(f'[FIRECRAWL] Mapping failed: {type(error).__name__}', file=sys.stderr)
    raise SystemExit(1)
PY
    then
        log "[WARN] Optional Firecrawl mapping failed; continuing with device setup."
    fi
else
    log "[SKIP] Firecrawl mapping not requested"
fi

log "[6/7] HARDWARE HANDSHAKE & NOTIFICATION..."
# Post final confirmation to the device
adb -s "$SERIAL" shell cmd notification post -t JOSIE-CORE Monolith-Complete "Calibrated at $DPI DPI" >/dev/null
log "[OK] Hardware calibration and notification sent"

log "[7/7] SUMMARY & EXIT..."
log "=============================================================="
log "JOSIE-MONOLITH COMPLETE"
log "  TARGET_IP:    $TARGET_IP"
log "  ADB_PORT:     $PORT"
log "  DPI:          $DPI"
log "  FIRECRAWL:    $RUN_FIRECRAWL (requested)"
log "=============================================================="
log "ADB device operations completed successfully"
