#!/bin/bash
cd "$(dirname "$0")" || exit 1

has_systemd() { command -v systemctl >/dev/null 2>&1 && systemctl is-system-running >/dev/null 2>&1; }

if has_systemd; then
  STATUS=$(systemctl is-active josie-bridge.service)
else
  pgrep -f "bridge_agent.py|bridge_worker.py" >/dev/null && STATUS=active || STATUS=inactive
fi

if [ "$STATUS" = "active" ]; then
  echo "[+] Josie: System green. Syncing..."
  git add -A
  git diff --cached --quiet || git commit -m "JOSIE-CORE: Autopilot Sync [STATUS: ACTIVE]"
  git pull --rebase origin main && git push origin main
else
  echo "[!] Josie: System red. Attempting self-repair..."
  if has_systemd; then
    systemctl restart josie-bridge.service
  else
    nohup python3 bridge_agent.py >/tmp/josie_bridge.log 2>&1 &
    echo "bridge_agent.py started (log: /tmp/josie_bridge.log)"
  fi
fi
