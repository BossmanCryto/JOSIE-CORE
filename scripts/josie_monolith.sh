#!/usr/bin/env bash
# Consolidated replacement for josie_omnibus / josie_perfect / monolith_engine / final_core_handshake.
# Required env: TARGET_IP
# Optional env: ADB_PORT, DPI (default 411), INSTALL_DEPS=1, DO_PUSH=1, FIRECRAWL_API_KEY, GEMINI_API_KEY
# Usage: ./josie_monolith.sh TARGET_IP [ADB_PORT] [DPI] [INSTALL_DEPS=1] [DO_PUSH=1]

set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1

HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=../lib/josie_common.sh
. "$HERE/../lib/josie_common.sh"

log() { printf '[%s] %s\n' "$(date +%T)" "$*"; }
die() { log "ERROR: $*"; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || die "missing command: $1"; }
require_env() { for v in "$@"; do [ -n "${!v:-}" ] || die "set $v in your environment first"; done; }

TARGET_IP="${1:-}"
: "${TARGET_IP:?Usage: ./josie_monolith.sh TARGET_IP [ADB_PORT] [DPI] [INSTALL_DEPS=1] [DO_PUSH=1]}"

ADB_PORT="${2:-}"
DPI="${3:-411}"
INSTALL_DEPS="${INSTALL_DEPS:-1}"
DO_PUSH="${DO_PUSH:-1}"

log "[1/7] ENVIRONMENT & DEPENDENCY CHECK..."
# Validate TARGET_IP
require_env TARGET_IP

# Firecrawl API Key - conditional installation
if [ -n "${FIRECRAWL_API_KEY:-}" ]; then
    log "[OK] FIRECRAWL_API_KEY present - will install firecrawl-py"
    INSTALL_FIRECRAWL=1
else
    log "[WARN] FIRECRAWL_API_KEY not set - skipping firecrawl installation"
    INSTALL_FIRECRAWL=0
fi

# Gemini API Key - for AI features
if [ -n "${GEMINI_API_KEY:-}" ]; then
    log "[OK] GEMINI_API_KEY present - AI features enabled"
else
    log "[WARN] GEMINI_API_KEY not set - AI features disabled"
fi

# GitHub Token - for repo operations
if [ -n "${GITHUB_TOKEN:-}" ]; then
    log "[OK] GITHUB_TOKEN present - git operations enabled"
else
    log "[WARN] GITHUB_TOKEN not set - some git operations may fail"
fi

log "[2/7] INSTALLING DEPENDENCIES..."
if [ "${INSTALL_DEPS:-0}" = "1" ]; then
    log "Installing core dependencies"
    if ! $SUDO apt-get update -y || ! $SUDO apt-get install -y nmap adb git gh python3-pip; then
        die "apt failed"
    fi
    
    # Install firecrawl if key available and requested
    if [ "${INSTALL_FIRECRAWL:-0}" = "1" ]; then
        log "Installing firecrawl-py and google-generativeai"
        pip3 install --break-system-packages -q firecrawl-py google-generativeai 2>/dev/null && \
            log "[OK] firecrawl-py and google-generativeai installed" || \
            log "[WARN] firecrawl installation failed"
    fi
    
    log "Dependencies installed"
else
    log "[SKIP] Dependency installation skipped (INSTALL_DEPS=0)"
fi

log "[3/7] ADB BRIDGE ESTABLISHMENT..."
# ADB port configuration
PORT="${ADB_PORT:-}"
if [ -z "$PORT" ]; then
    log "Scanning $TARGET_IP for Wireless Debugging port"
    # Use the find_adb_port function from josie_common.sh
    PORT="$(find_adb_port "$TARGET_IP")"
fi
[ -n "$PORT" ] || die "no ADB port found; set ADB_PORT"
log "Using ADB port: $PORT"

adb start-server >/dev/null 2>&1
sleep 2
adb connect "$TARGET_IP:$PORT"
sleep 2

if ! adb devices | grep -q "$TARGET_IP:$PORT"; then
    log "[WARN] ADB connection to $TARGET_IP:$PORT failed - trying :42015"
    PORT="42015"
    adb connect "$TARGET_IP:$PORT"
    sleep 2
fi

if adb devices | grep -q "$TARGET_IP:$PORT"; then
    log "[OK] ADB connected to $TARGET_IP:$PORT"
else
    die "ADB connection failed - cannot proceed"
fi

log "[4/7] HARDWARE CALIBRATION & DPI SETTING..."
# Set the display density/DPI on the device
adb shell "wm density $DPI; settings put secure display_density_forced $DPI" >/dev/null 2>&1
adb shell "cmd notification post -t 'JOSIE-CORE' 'Calibrated' 'DPI set to $DPI'" >/dev/null 2>&1
log "[OK] Device calibrated at $DPI DPI"

log "[5/7] FIRECRAWL WEB MAPPING (if key available)..."
if [ "${INSTALL_FIRECRAWL:-0}" = "1" ]; then
    log "Mapping OpenWebUI explore links with Firecrawl..."
    python3 -c "
import os
from firecrawl import FirecrawlApp
try:
    app = FirecrawlApp(api_key=os.environ['FIRECRAWL_API_KEY'])
    map_result = app.map_url('https://openwebui.com/explore')
    num_links = len(map_result.get('links', []))
    log f'[FIRECRAWL] Found {num_links} automation paths'
    
    # Extract key endpoints
    important_endpoints = []
    for link in map_result.get('links', []):
        href = link.get('href', '')
        if href and ('/chat' in href or '/api' in href or 'explore' in href or '/u' in href):
            important_endpoints.append(href)
    log f'[FIRECRAWL] Key endpoints: {important_endpoints}'
except Exception as e:
    log f'[FIRECRAWL] Error: {type(e).__name__}: {e}'
"
else
    log "[SKIP] FIRECRAWL_API_KEY not set - skipping web mapping"
fi

log "[6/7] HARDWARE HANDSHAKE & NOTIFICATION..."
# Post final confirmation to the device
adb shell "cmd notification post -t 'JOSIE-CORE' 'Monolith Complete' 'Calibrated at $DPI DPI, Firecrawl: ${INSTALL_FIRECRAWL:-0} maps'" >/dev/null 2>&1
log "[OK] Hardware calibration and notification sent"

log "[7/7] SUMMARY & EXIT..."
log "=============================================================="
log "JOSIE-MONOLITH COMPLETE"
log "  TARGET_IP:    $TARGET_IP"
log "  ADB_PORT:     $PORT"
log "  DPI:          $DPI"
log "  FIRECRAWL:    ${INSTALL_FIRECRAWL:-0} (installed)"
log "  GEMINI_API:   ${GEMINI_API_KEY:+set} $(echo ${GEMINI_API_KEY:-} | cut -c1-8)..."
log "  GITHUB_TOKEN: ${GITHUB_TOKEN:+set} (*** masked)"
log "=============================================================="
log "All operations completed successfully"
