#!/usr/bin/env bash
# Cross-platform Apple development checks. No signing, credentials or device changes.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mode="${1:---check}"
case "$mode" in --check|--compile) ;; *) echo 'Usage: apple-sdk.sh [--check|--compile]' >&2; exit 2;; esac
python3 scripts/apple-readiness.py --self-test
python3 scripts/apple-readiness.py
if [ "$(uname -s)" != Darwin ] || ! command -v sw_vers >/dev/null; then
  echo 'Apple SDK compilation: NOT AVAILABLE on this host. Use a macOS runner.'
  if [ "$mode" = --compile ]; then exit 2; fi
  exit 0
fi
sw_vers
xcodebuild -version
xcrun swiftc --version
sdk="$(xcrun --sdk iphonesimulator --show-sdk-path)"
sdk_version="$(xcrun --sdk iphonesimulator --show-sdk-version)"
arch="$(uname -m)"
case "$arch" in arm64|x86_64) ;; *) echo "Unsupported architecture: $arch" >&2; exit 2;; esac
printf 'iOS simulator SDK: %s (%s)\n' "$sdk_version" "$arch"
if [ "$mode" = --check ]; then exit 0; fi
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/Smoke.swift" <<'SWIFT'
import SwiftUI

@main
struct JOSIESDKSmoke: App {
    var body: some Scene {
        WindowGroup {
            VStack {
                Text("JOSIE")
                Text("Apple SDK compilation check")
            }
        }
    }
}
SWIFT
xcrun --sdk iphonesimulator swiftc -parse-as-library \
  -sdk "$sdk" -target "$arch-apple-ios$sdk_version-simulator" \
  -emit-executable "$tmp/Smoke.swift" -o "$tmp/JOSIESDKSmoke"
test -s "$tmp/JOSIESDKSmoke"
file "$tmp/JOSIESDKSmoke"
echo 'SwiftUI simulator executable compilation: PASS'
echo 'No app bundle installed, no device build signed, no certificate obtained.'
