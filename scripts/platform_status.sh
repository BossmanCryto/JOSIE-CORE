#!/usr/bin/env bash
set -euo pipefail
printf 'JOSIE platform status\n'
printf 'Platform: '; uname -s
for tool in git gh python3 codex opencode node; do
  if command -v "$tool" >/dev/null 2>&1; then
    printf '%s: installed\n' "$tool"
  else
    printf '%s: unavailable\n' "$tool"
  fi
done
if command -v gh >/dev/null 2>&1; then
  if gh auth status >/dev/null 2>&1; then
    printf 'GitHub authentication: verified\n'
  else
    printf 'GitHub authentication: unavailable\n'
  fi
fi
