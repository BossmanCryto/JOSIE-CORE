#!/bin/bash
# Fixed: valid push command, safe against missing adb
cd "$(dirname "$0")" || exit 1
command -v adb >/dev/null || { echo "adb not installed"; exit 1; }
PORT=$(adb mdns services | grep 'adb-tls-connect' | awk '{print $NF}' | cut -d':' -f2 | head -1)

if [ -n "$PORT" ]; then
  echo "[+] Josie: New port detected: $PORT"
  curl -fsS "http://127.0.0.1:5000/handshake?port=$PORT" || echo "[!] handshake service not running"
  git add -A
  git diff --cached --quiet || git commit -m "Josie: Auto-Sync Success on Port $PORT"
  git push origin HEAD && echo "[SUCCESS] JOSIE-CORE synchronized."
else
  echo "[-] Josie: No new targets found."
fi
