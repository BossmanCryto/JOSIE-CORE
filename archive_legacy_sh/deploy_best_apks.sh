#!/usr/bin/env bash
# Installs Shizuku, Termux and aShell over ADB. Env: TARGET_IP (required), ADB_PORT (default 42015)
HERE="$(cd "$(dirname "$0")" && pwd)"
. "$HERE/lib/josie_common.sh"
require_env TARGET_IP
need adb; need curl
PORT="${ADB_PORT:-42015}"
SERIAL="$TARGET_IP:$PORT"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

log "[1/3] Downloading APKs"
dl() { curl -fL --retry 3 "$1" -o "$TMP/$2" || die "download failed: $2 (check the release URL still exists)"; }
dl "https://github.com/RikkaApps/Shizuku/releases/download/v13.5.4/shizuku-v13.5.4-release.apk" shizuku.apk
dl "https://github.com/termux/termux-app/releases/download/v0.118.0/termux-app_v0.118.0+github-debug_arm64-v8a.apk" termux.apk
dl "https://github.com/pujie92/aShell/releases/download/v1.2.1/aShell-v1.2.1.apk" ashell.apk
( cd "$TMP" && sha256sum -- *.apk ) | tee "$HERE/apk_checksums.txt"
log "Compare these hashes with the publisher's release page before trusting them."

log "[2/3] Installing on $SERIAL"
adb connect "$SERIAL" || die "adb connect failed"
for a in shizuku termux ashell; do
  adb -s "$SERIAL" install -r "$TMP/$a.apk" || log "WARN: $a install failed"
done

log "[3/3] Launching Termux"
adb -s "$SERIAL" shell am start -n com.termux/.app.TermuxActivity
log "Done. In Termux run: pkg install tmux -y"
