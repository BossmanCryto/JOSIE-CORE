#!/usr/bin/env bash
set -eo pipefail
trap 'printf "Setup stopped at line %s (exit %s). Review the preceding error.\n" "$LINENO" "$?" >&2' ERR
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
case "$(uname -s)" in
  Linux)
    platform=linux
    if ! command -v apt-get >/dev/null; then
      echo "This installer requires Ubuntu or Debian." >&2; exit 2
    fi
    admin=()
    if [ "$(id -u)" -ne 0 ]; then admin=(sudo); fi
    "${admin[@]}" apt-get update
    "${admin[@]}" apt-get install -y --no-install-recommends git gh curl ca-certificates wget jq python3 python3-venv python3-pip build-essential openjdk-21-jdk-headless openssh-client ripgrep tmux unzip zip
    ;;
  Darwin)
    platform=macos
    if ! command -v sw_vers >/dev/null || ! command -v brew >/dev/null; then
      echo "Use a real macOS host with Homebrew installed." >&2; exit 2
    fi
    brew install git gh curl jq python node@24 openjdk@21 ripgrep tmux wget
    export PATH="$(brew --prefix node@24)/bin:$(brew --prefix openjdk@21)/bin:$PATH"
    ;;
  *) echo "Unsupported host." >&2; exit 2 ;;
esac

echo "=== NODE.JS ==="
if [ "$platform" = linux ]; then
  export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
  if [ ! -s "$NVM_DIR/nvm.sh" ]; then
    git clone --depth 1 --branch v0.40.7 https://github.com/nvm-sh/nvm.git "$NVM_DIR"
  fi
  . "$NVM_DIR/nvm.sh"
  nvm install 24
  nvm alias default 24
  nvm use 24
fi

echo "=== PYTHON ==="
VENV="$HOME/.venvs/josie"
python3 -m venv "$VENV"
. "$VENV/bin/activate"
python -m pip install --upgrade pip setuptools wheel
python -m pip install flask requests httpx pydantic python-dotenv pytest
python -m pip check
python -c 'import flask,requests,httpx,pydantic; print("Python dependencies: PASS")'

echo "=== RUNTIME AND SOURCE CHECKS ==="
bash scripts/platform-runtime.sh "$platform"
python - <<'PY'
import ast, os, pathlib, subprocess
for raw in subprocess.check_output(["git", "ls-files", "-z"]).split(b"\0"):
    if not raw:
        continue
    p = pathlib.Path(os.fsdecode(raw))
    if p.suffix == ".py":
        ast.parse(p.read_bytes(), filename=str(p))
    elif p.suffix == ".sh":
        subprocess.run(["bash", "-n", str(p)], check=True)
print("Tracked Python and shell syntax: PASS")
PY

echo "=== JAVA MONOLITH ==="
BUILD_DIR="$(mktemp -d)"
trap 'rm -rf "$BUILD_DIR"' EXIT
javac -d "$BUILD_DIR" src/com/jose/monolith/Monolith.java
java -cp "$BUILD_DIR" com.jose.monolith.Monolith

echo "=== API REACHABILITY (not authentication) ==="
for url in https://api.github.com https://api.openai.com/v1/models https://api.firecrawl.dev https://mcp.desktopcommander.app/; do
  curl -sS --connect-timeout 5 --max-time 15 -o /dev/null -w "%{http_code} $url\n" "$url" || echo "Connection unavailable: $url"
done
echo "=== WORKSPACE ==="
git status --short
gh --version
df -h .
echo "Development setup checks complete."
echo "Live API authorization, device pairing, deployment and persistent macOS provisioning were not performed."
if [ "$platform" = linux ]; then
  echo 'For future shells: source "$HOME/.nvm/nvm.sh"; nvm use 24; source "$HOME/.venvs/josie/bin/activate"'
else
  echo 'For future shells: export PATH="$(brew --prefix node@24)/bin:$(brew --prefix openjdk@21)/bin:$PATH"; source "$HOME/.venvs/josie/bin/activate"'
fi
