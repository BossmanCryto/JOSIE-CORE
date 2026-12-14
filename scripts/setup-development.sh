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
    "${admin[@]}" apt-get install -y --no-install-recommends git gh curl ca-certificates wget jq python3 python3-venv python3-pip build-essential openjdk-21-jdk-headless openssh-client ripgrep tmux unzip zip libatomic1
    ;;
  Darwin)
    platform=macos
    if ! command -v sw_vers >/dev/null || ! command -v brew >/dev/null; then
      echo "Use a real macOS host with Homebrew installed." >&2; exit 2
    fi
    brew update
    brew install git gh curl jq python openjdk@21 ripgrep tmux wget
    for formula in git gh curl jq python openjdk@21 ripgrep tmux wget; do
      if brew outdated --quiet "$formula" | grep -Fxq "$formula"; then brew upgrade "$formula"; fi
    done
    export PATH="$(brew --prefix openjdk@21)/bin:$PATH"
    ;;
  *) echo "Unsupported host." >&2; exit 2 ;;
esac

echo "=== NODE.JS ==="
export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
NVM_RELEASE=v0.42.0
if [ ! -s "$NVM_DIR/nvm.sh" ]; then
  if [ -e "$NVM_DIR" ]; then
    echo "Existing incomplete NVM directory; inspect before replacing: $NVM_DIR" >&2
    exit 2
  fi
  git clone --depth 1 --branch "$NVM_RELEASE" https://github.com/nvm-sh/nvm.git "$NVM_DIR"
fi
. "$NVM_DIR/nvm.sh"
# Existing NVM installs are preserved; report their version rather than forcibly rewriting them.
echo "NVM: $(nvm --version)"
nvm install --lts
nvm use --lts
nvm alias default "$(node -v)"
node -e 'const [a,b]=process.versions.node.split(".").map(Number); if(a<22 || (a===22&&b<12)) process.exit(1)'
node -v
npm -v
npx -v
echo "=== NPM RELEASE METADATA (not installation) ==="
for pkg in npm @wonderwhy-er/desktop-commander @vscode/vsce; do
  npm view "$pkg@latest" version engines --json --fetch-retries=1 --fetch-timeout=15000 || echo "Metadata unavailable: $pkg"
done

echo "=== PYTHON ==="
VENV="$HOME/.venvs/josie"
python3 -m venv "$VENV"
. "$VENV/bin/activate"
python -m pip install --upgrade pip setuptools wheel
python -m pip install --upgrade flask requests httpx pydantic python-dotenv pytest
python -m pip check
python -m pip list --outdated --format=columns --timeout 10 --retries 1 || echo 'Python update inventory unavailable'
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
echo 'For future Bash shells: source "$HOME/.nvm/nvm.sh"; nvm use default; source "$HOME/.venvs/josie/bin/activate"'
echo 'System packages follow the configured OS repositories; no full OS upgrade or unreviewed global npm upgrade was performed.'
