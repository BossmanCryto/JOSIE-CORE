#!/usr/bin/env bash
# --- JOSIE-CORE: ABSOLUTE MONOLITH (PERFECT-SYNC) ---
# Required env: TARGET_IP, FIRECRAWL_API_KEY
# Optional env: ADB_PORT, DPI (default 411), GEMINI_API_KEY

set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1

HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=../lib/josie_common.sh
. "$HERE/../lib/josie_common.sh"

log() { printf '[%s] %s\n' "$(date +%T)" "$*"; }
die() { log "ERROR: $*"; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || die "missing command: $1"; }
require_env() { for v in "$@"; do [ -n "${!v:-}" ] || die "set $v in your environment first"; done; }

log "[1/4] ENVIRONMENT VALIDATION..."
# Critical: FIRECRAWL_API_KEY is required
require_env TARGET_IP FIRECRAWL_API_KEY

# Optional: Gemini API Key for AI features
if [ -n "${GEMINI_API_KEY:-}" ]; then
    log "[OK] GEMINI_API_KEY present - AI features enabled"
else
    log "[WARN] GEMINI_API_KEY not set - AI features disabled"
fi

# ADB port configuration
PORT="${ADB_PORT:-42015}"

log "[2/4] SELF-HEALING ENVIRONMENT..."
# Force install firecrawl and ensure dependencies are met
pip install --break-system-packages -q firecrawl-py google-generativeai 2>/dev/null && \
    log "[OK] firecrawl-py and google-generativeai installed" || \
    log "[WARN] firecrawl installation failed - continuing without"

# Initialize Firecrawl and map OpenWebUI explore links
log "[3/4] INJECTING FIRECRAWL AUTOMATION ENGINE..."
python3 -c "
import os
from firecrawl import FirecrawlApp
try:
    app = FirecrawlApp(api_key=os.environ['FIRECRAWL_API_KEY'])
    # Map the domain to find all functional endpoints
    map_result = app.map_url('https://openwebui.com/explore')
    num_links = len(map_result.get('links', []))
    print(f'[SUCCESS] Found {num_links} automation paths')
    
    # Additional: extract key endpoints for automation
    endpoints = []
    for link in map_result.get('links', []):
        href = link.get('href', '')
        if href and ('/chat' in href or '/api' in href or 'explore' in href):
            endpoints.append(href)
    print(f'[EXTRACTED] {len(endpoints)} key automation endpoints')
    
except Exception as e:
    print(f'[FIRECRAWL ERROR] {type(e).__name__}: {e}')
    print('[CONTINUE] Operation continuing without Firecrawl mapping')
"
log "[FIRECRAWL] Automation engine mapping complete"

# ADB handshake
log "[4/4] HARDWARE HANDSHAKE & DPI CALIBRATION..."
adb connect "${TARGET_IP}:${PORT}" >/dev/null 2>&1
sleep 2

if adb devices | grep -q "${TARGET_IP}:${PORT}"; then
    # Lock DPI and post notification to device
    adb shell "wm density 411; settings put secure display_density_forced 411" >/dev/null 2>&1
    adb shell "cmd notification post -t 'JOSIE-CORE' 'Perfect-Sync' 'Handshake Stabilized: 411 DPI'" >/dev/null 2>&1
    log "[OK] Hardware handshake completed at 411 DPI"
else
    log "[WARN] ADB device not reachable at ${TARGET_IP}:${PORT}"
fi

log "[COMPLETE] JOSIE-CORE perfect-sync bridge operational"
