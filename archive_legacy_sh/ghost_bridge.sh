#!/usr/bin/env bash
# JOSIE-CORE ghost-shell reconnect loop. Env: PHONE_IP (default 10.10.10.1), PORT (default 5555), INTERVAL (default 30)
PHONE_IP="${PHONE_IP:-10.10.10.1}"
PORT="${PORT:-5555}"
INTERVAL="${INTERVAL:-30}"
SERIAL="$PHONE_IP:$PORT"
command -v adb >/dev/null 2>&1 || { echo "adb not installed"; exit 1; }
trap 'echo; echo "[STOP] bridge stopped"; exit 0' INT TERM

echo "[START] JOSIE-CORE bridge -> $SERIAL"
while true; do
  if ! adb devices | grep -q "^${SERIAL}[[:space:]]*device"; then
    echo "[RECONNECT] link lost, connecting..."
    adb connect "$SERIAL" >/dev/null 2>&1
    sleep 2
    if [ "$(adb -s "$SERIAL" get-state 2>/dev/null)" = "device" ]; then
      echo "[OK] link active"
    fi
  fi
  sleep "$INTERVAL"
done
