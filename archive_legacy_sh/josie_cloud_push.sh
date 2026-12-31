#!/usr/bin/env bash
# Commit and push local changes. Env: REPO_DIR (default: this repo), BRANCH (default: current branch)
REPO_DIR="${REPO_DIR:-$(cd "$(dirname "$0")" && pwd)}"
cd "$REPO_DIR" || { echo "missing $REPO_DIR"; exit 1; }
BRANCH="${BRANCH:-$(git rev-parse --abbrev-ref HEAD)}"

if [ -n "$(git status --porcelain)" ]; then
  git add -A
  git commit -m "JOSIE-CORE: Autonomous System Update [GREEN]"
  git pull --rebase origin "$BRANCH" && git push origin "$BRANCH" && echo "[SUCCESS] Josie: cloud sync complete."
else
  echo "[-] Nothing to push."
fi
