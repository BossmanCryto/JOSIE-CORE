#!/usr/bin/env bash
# Re-establish the display density over ADB. Env: TARGET_IP (required), ADB_PORT (required, changes every Wireless Debugging session), DPI (default 411)
: "${TARGET_IP:?export TARGET_IP first}"
: "${ADB_PORT:?export ADB_PORT first (see Wireless Debugging screen)}"
DPI="${DPI:-411}"
SERIAL="$TARGET_IP:$ADB_PORT"
adb connect "$SERIAL" || exit 1
adb -s "$SERIAL" shell "wm density $DPI; settings put secure display_density_forced $DPI"
adb -s "$SERIAL" shell cmd notification post -t MONOLITH-CORE Status "System re-calibrated at ${DPI} dpi"
