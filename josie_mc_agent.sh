#!/usr/bin/env bash
# Usage: josie_mc_agent.sh <file> <text>   (append text to file, create it if missing, keep a .bak)
TARGET_FILE="${1:?usage: $0 <file> <text>}"
PATCH_CONTENT="${2:?usage: $0 <file> <text>}"

if [ -f "$TARGET_FILE" ]; then
  cp -p "$TARGET_FILE" "$TARGET_FILE.bak" || exit 1
  printf '%s\n' "$PATCH_CONTENT" >> "$TARGET_FILE" && echo "[+] Josie: appended to $TARGET_FILE (backup: $TARGET_FILE.bak)"
else
  mkdir -p "$(dirname "$TARGET_FILE")"
  printf '%s\n' "$PATCH_CONTENT" > "$TARGET_FILE" && echo "[+] Josie: created $TARGET_FILE"
fi
