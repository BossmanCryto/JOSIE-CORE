#!/usr/bin/env bash
set -euo pipefail
SRC_SNAP="/home/jose/.josie-hub/snapshot.json"
SRC_DROP="/home/jose/bin/drop-random"
DEST_DIR="Downloads/josie-sync"
SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=8 -o ServerAliveInterval=5 -o ServerAliveCountMax=2)

[ -f "$SRC_SNAP" ] || { echo "Missing snapshot: $SRC_SNAP" >&2; exit 1; }
FILES=("$SRC_SNAP")
[ -f "$SRC_DROP" ] && FILES+=("$SRC_DROP")
[ -f "/home/jose/tmp-drops/manifest.csv" ] && FILES+=("/home/jose/tmp-drops/manifest.csv")

for DEST_HOST in hp15 hp15-jose; do
  ssh "${SSH_OPTS[@]}" "$DEST_HOST" "powershell -NoProfile -Command \"New-Item -ItemType Directory -Force -Path 'Downloads\\josie-sync' | Out-Null; Get-Service sshd,TermService | Select-Object Name,Status\""
  scp "${SSH_OPTS[@]}" "${FILES[@]}" "$DEST_HOST:$DEST_DIR/"
  echo "Synced snapshot + fleet artifacts to $DEST_HOST:$DEST_DIR"
done
