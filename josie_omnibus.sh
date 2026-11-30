#!/bin/bash
# JOSIE-CORE: UNIVERSAL MONOLITH (V22-AUTO) - fixed
# Required env: TARGET_IP (device IP). Optional: ADB_PORT, REPO_DIR
set -u
TARGET_IP="${TARGET_IP:?export TARGET_IP first}"
REPO_DIR="${REPO_DIR:-$HOME/Monolith-Core-Global}"
SUDO=""; [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null && SUDO="sudo"

echo "[1/4] Preparing packages..."
echo 'Acquire::ForceIPv4 "true";' | $SUDO tee /etc/apt/apt.conf.d/99force-ipv4 >/dev/null
$SUDO apt-get update -y && $SUDO apt-get install -y nmap adb git gh python3-pip zip unzip

echo "[2/4] Scanning for Wireless Debugging port..."
ACTIVE_PORT="${ADB_PORT:-}"
if [ -z "$ACTIVE_PORT" ]; then
  ACTIVE_PORT=$(nmap -p 30000-49000 "$TARGET_IP" --open -Pn | grep -E '/tcp +open' | head -1 | grep -oE '^[0-9]+')
fi
[ -z "$ACTIVE_PORT" ] && { echo "[!] No port found. Set ADB_PORT manually."; exit 1; }

echo "[3/4] Connecting ADB on $TARGET_IP:$ACTIVE_PORT..."
adb kill-server && adb start-server
adb connect "$TARGET_IP:$ACTIVE_PORT"
sleep 2
if adb devices | grep -q "$TARGET_IP:$ACTIVE_PORT"; then
  echo "[SUCCESS] Handshake confirmed."
  adb shell "wm density 411"
else
  echo "[ERROR] Handshake failed. Turn Wireless Debugging ON."
fi

echo "[4/4] Pushing to GitHub..."
cd "$REPO_DIR" || { echo "Missing $REPO_DIR"; exit 1; }
git add -A
git diff --cached --quiet || git commit -m "Integrated autonomy: port scan + header fix + 411 DPI"
git push origin main
