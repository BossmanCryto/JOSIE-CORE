#!/usr/bin/env bash
# Installs Shizuku and aShell from APKs in ./apks and sets display density.
# Env: TARGET_IP (required), ADB_PORT (default 42015), DPI (default 384), DISABLE_GOOGLE_AS=1 (opt-in)
HERE="$(cd "$(dirname "$0")" && pwd)"
. "$HERE/lib/josie_common.sh"
require_env TARGET_IP
need adb
SERIAL="$TARGET_IP:${ADB_PORT:-42015}"
DPI="${DPI:-384}"

log "[1/3] Connecting to $SERIAL"
adb connect "$SERIAL" || die "adb connect failed"

log "[2/3] Installing APKs from $HERE/apks"
for a in shizuku ashell; do
  f="$HERE/apks/$a.apk"
  if [ -f "$f" ]; then adb -s "$SERIAL" install -r "$f" || log "WARN: $a install failed"
  else log "WARN: $f missing (run deploy_pro_tools.sh first)"; fi
done

log "[3/3] Display density $DPI"
adb -s "$SERIAL" shell wm density "$DPI"
[ "${DISABLE_GOOGLE_AS:-0}" = "1" ] && adb -s "$SERIAL" shell pm disable-user --user 0 com.google.android.as
adb -s "$SERIAL" shell cmd notification post -t JOSIE-CORE BIRTHDAY "Monolith active at ${DPI} dpi"
log "Done."
