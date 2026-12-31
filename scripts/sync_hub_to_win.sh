#!/usr/bin/env bash
set -euo pipefail
SRC_SNAP="/home/jose/.josie-hub/snapshot.json"
DEST_HOST="win"
DEST_DIR="Downloads/josie-sync"
SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=8 -o ServerAliveInterval=5 -o ServerAliveCountMax=2)

[ -f "$SRC_SNAP" ] || { echo "Missing snapshot: $SRC_SNAP" >&2; exit 1; }
ssh "${SSH_OPTS[@]}" "$DEST_HOST" "powershell -NoProfile -Command \"New-Item -ItemType Directory -Force -Path '\$HOME\\Downloads\\josie-sync' | Out-Null\""
scp "${SSH_OPTS[@]}" "$SRC_SNAP" "$DEST_HOST:$DEST_DIR/"
echo "Synced snapshot to $DEST_HOST:$DEST_DIR"
