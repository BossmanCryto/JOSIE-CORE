#!/usr/bin/env bash
# JOSIE CLI: explicit commands; no hidden background execution.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
case "${1:-help}" in
  help|-h|--help)
    printf '%s\n' 'JOSIE CLI' 'hosts       Interactive HUMMIE Linux / macOS switcher' 'remote      Check and launch official Desktop Commander setup' 'audit       Read-only configuration and host diagnostics' 'fix         Repair workspace settings with backups' 'verify      Run fixture tests' 'linux       Validate current Linux host' 'macos       Validate current macOS host' 'full        Host checks, settings repair, UI agent build' 'restore     Restore a specified backup: restore PATH' 'setup       Install development dependencies (explicit)' ;;
  remote)
    case "$(uname -s)" in
      Linux) platform=linux ;;
      Darwin) command -v sw_vers >/dev/null || { echo 'Use a real macOS host.' >&2; exit 2; }; platform=macos ;;
      *) echo 'Use an authorized Linux or macOS host.' >&2; exit 2 ;;
    esac
    command -v curl >/dev/null || { echo 'curl is missing.' >&2; exit 2; }
    [ -t 0 ] || { echo 'Interactive approval required.' >&2; exit 2; }
    installer=$(mktemp)
    trap 'rm -f "$installer"' EXIT
    curl -fSL --retry 2 --connect-timeout 15 --max-time 120 "https://raw.githubusercontent.com/wonderwhy-er/DesktopCommanderMCP/main/scripts/remote/remote-$platform.sh" -o "$installer"
    sh -n "$installer"
    printf 'Run official Desktop Commander installer on this host? [y/N] '
    read -r answer
    case "$answer" in y|Y|yes|YES) sh "$installer" ;; *) echo 'Cancelled.' ;; esac ;;
  hosts) bash scripts/hummie-hosts.sh ;;
  audit) python3 scripts/josie-settings.py --audit-only ;;
  fix) python3 scripts/josie-settings.py ;;
  verify)
    python3 scripts/vscode-recovery.py --self-test
    python3 scripts/vscode-performance.py --self-test
    python3 scripts/josie-settings.py --self-test
    if command -v node >/dev/null; then
      python3 scripts/build-settings-agent.py --self-test
    else
      echo 'Agent syntax check unavailable: Node missing' >&2; exit 1
    fi ;;
  linux)
    [ "$(uname -s)" = Linux ] || { echo 'Current host is not Linux' >&2; exit 2; }
    bash scripts/host-runtime.sh ;;
  macos)
    [ "$(uname -s)" = Darwin ] && command -v sw_vers >/dev/null || { echo 'Current host is not macOS. Use an authorized Mac or GitHub Actions.' >&2; exit 2; }
    bash scripts/host-runtime.sh ;;
  full) python3 scripts/josie-settings.py --full ;;
  restore)
    [ "$#" -eq 2 ] || { echo 'Usage: josie restore PATH' >&2; exit 2; }
    python3 scripts/vscode-recovery.py --workspace "$ROOT" --restore "$2" ;;
  setup) bash scripts/setup-development.sh ;;
  *) echo 'Unknown command; use help' >&2; exit 2 ;;
esac
