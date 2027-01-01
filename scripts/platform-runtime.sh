#!/usr/bin/env bash
set -euo pipefail
host="$(uname -s)"
case "$host" in
  Linux) platform=linux ;;
  Darwin)
    if ! command -v sw_vers >/dev/null || [[ "$(sw_vers -productName)" != macOS && "$(sw_vers -productName)" != "Mac OS X" ]]; then
      echo "This is not a macOS development host." >&2
      exit 2
    fi
    platform=macos ;;
  *) echo "Unsupported host: $host" >&2; exit 2 ;;
esac
expected="${1:-$platform}"
if [[ "$expected" != "$platform" ]]; then
  echo "Expected $expected; found $platform. Connect to the correct host first." >&2
  exit 2
fi
printf 'JOSIE platform: %s\n' "$platform"
uname -a
git --version
bash --version | sed -n '1p'
python3 --version
node --version
npm --version
curl --version | sed -n '1p'
if [[ "$platform" == macos ]]; then
  xcodebuild -version
fi
python3 -c 'import json; assert json.loads(json.dumps({"ok": True}))["ok"]; print("Python execution: PASS")'
node -e 'const data = JSON.parse(JSON.stringify({ok:true})); if (!data.ok) process.exit(1); console.log("Node execution: PASS")'
echo "JOSIE runtime checks passed."
