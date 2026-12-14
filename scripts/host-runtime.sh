#!/usr/bin/env bash
# Report the actual host and build tools. No network scanning or system changes.
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -s)" in
  Linux)
    echo "Host: Linux"
    uname -m
    if command -v ip >/dev/null; then
      ip -brief address show
    fi
    bash scripts/platform-runtime.sh linux
    echo "Apple Xcode builds require a macOS host."
    ;;
  Darwin)
    echo "Host: macOS"
    sw_vers
    uname -m
    bash scripts/platform-runtime.sh macos
    if command -v xcodebuild >/dev/null && xcodebuild -version; then
      xcodebuild -showsdks
    else
      echo "Xcode unavailable or not configured."
    fi
    ;;
  *) echo "Unsupported host"; exit 2 ;;
esac
echo "=== Apple project discovery ==="
find . -path './.git' -prune -o -path './node_modules' -prune -o -type d \( -name '*.xcodeproj' -o -name '*.xcworkspace' \) -print
echo "No IPA was built or signed. An actual app project and authorized Apple signing are required."
echo "=== Optional interactive Mac ==="
echo "Use SSH only with an explicitly configured, authorized Mac host."
echo "A GitHub Actions macOS runner is temporary; it is not a persistent remote desktop."
