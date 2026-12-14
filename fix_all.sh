#!/usr/bin/env bash
# JOSIE-CORE fix_all.sh - one command: bash fix_all.sh
# Installs tools, retries failures, syntax-checks scripts, compiles Monolith.
cd "$(dirname "$0")" || exit 1
SUDO=""; [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null && SUDO="sudo"
FAILED=""

retry() {
  for i in 1 2 3 4 5; do
    echo ">> $1 (try $i)"
    if eval "$2"; then echo "[ok] $1"; return 0; fi
    $SUDO rm -f /var/lib/apt/lists/lock /var/lib/dpkg/lock* /var/cache/apt/archives/lock 2>/dev/null
    $SUDO dpkg --configure -a 2>/dev/null
    sleep 5
  done
  echo "[FAILED] $1"; FAILED="$FAILED [$1]"; return 1
}

retry "apt update" "$SUDO apt-get update -y"
retry "base tools" "$SUDO apt-get install -y git curl wget nodejs npm python3 python3-pip default-jdk-headless"
retry "python deps" "pip3 install --break-system-packages flask google-generativeai google-cloud-secret-manager 2>/dev/null || pip3 install flask google-generativeai google-cloud-secret-manager"

for f in *.sh; do
  [ -e "$f" ] || continue
  chmod +x "$f"
  bash -n "$f" && echo "[ok] $f" || { echo "[bad syntax] $f"; FAILED="$FAILED [$f]"; }
done
for f in *.py; do
  [ -e "$f" ] || continue
  python3 -m py_compile "$f" && echo "[ok] $f" || { echo "[bad python] $f"; FAILED="$FAILED [$f]"; }
done

J=$(find src -name Monolith.java 2>/dev/null | head -1)
if [ -n "$J" ]; then
  retry "compile Monolith" "mkdir -p out && javac -d out '$J'"
  java -cp out com.jose.monolith.Monolith
fi

git status -sb
echo
[ -z "$FAILED" ] && echo "ALL GOOD" || echo "STILL BROKEN: $FAILED"
