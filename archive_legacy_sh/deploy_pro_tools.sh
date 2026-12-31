#!/usr/bin/env bash
# Downloads Shizuku and aShell into ./apks and installs them. Env: TARGET_IP (required), ADB_PORT (default 42015)
HERE="$(cd "$(dirname "$0")" && pwd)"
. "$HERE/lib/josie_common.sh"
require_env TARGET_IP
need adb; need curl
SERIAL="$TARGET_IP:${ADB_PORT:-42015}"
mkdir -p "$HERE/apks"

log "[1/2] Downloading Shizuku and aShell"
curl -fL --retry 3 "https://github.com/RikkaApps/Shizuku/releases/download/v13.5.4/shizuku-v13.5.4-release.apk" -o "$HERE/apks/shizuku.apk" || die "Shizuku download failed"
curl -fL --retry 3 "https://github.com/pujie92/aShell/releases/download/v1.2.1/aShell-v1.2.1.apk" -o "$HERE/apks/ashell.apk" || die "aShell download failed"
( cd "$HERE/apks" && sha256sum -- *.apk ) | tee "$HERE/apks/checksums.txt"
log "Compare these hashes with the release pages before trusting them."

log "[2/2] Installing on $SERIAL"
adb connect "$SERIAL" || die "adb connect failed"
adb -s "$SERIAL" install -r "$HERE/apks/shizuku.apk"
adb -s "$SERIAL" install -r "$HERE/apks/ashell.apk"
log "Done."
