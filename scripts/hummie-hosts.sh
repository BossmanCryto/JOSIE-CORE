#!/usr/bin/env bash
# Interactive host switching, not OS emulation. Only explicitly authorized destinations.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OS="$(uname -s)"
MAC_TARGET=""
if [ "$OS" != Linux ] && { [ "$OS" != Darwin ] || ! command -v sw_vers >/dev/null; }; then
  echo "Run on an actual Linux or macOS host, not the local iPad shell." >&2
  exit 2
fi
if [ "${1:-}" = "--check" ]; then
  echo "Host: $OS"
  for tool in bash ssh gh git python3; do
    command -v "$tool" || printf 'Missing: %s\n' "$tool"
  done
  exit 0
fi
if [ ! -t 0 ] || [ ! -t 1 ]; then
  echo "An interactive terminal is required." >&2
  exit 2
fi
local_shell() {
  (cd "$ROOT" && bash -i)
}
while :; do
  printf '\n=== HUMMIE / JOSIE host switcher ===\n'
  printf 'Controller: %s\n' "$OS"
  printf '%s\n' '1) Linux' '2) macOS' '3) Host diagnostics' '4) Quit'
  printf 'Select: '
  IFS= read -r choice || break
  case "$choice" in
    1)
      if [ "$OS" = Linux ]; then
        echo "Local Linux shell. Type exit to return to menu."
        local_shell || echo "Linux shell ended."
      elif command -v gh >/dev/null; then
        echo "Select your existing Codespace. Type exit to return."
        gh codespace ssh || echo "Codespace connection failed; verify GitHub authorization."
      else
        echo "GitHub CLI is missing on this host."
      fi
      ;;
    2)
      if [ "$OS" = Darwin ]; then
        echo "Local Mac shell. Type exit to return to menu."
        sw_vers
        local_shell || echo "Mac shell ended."
        continue
      fi
      if [ -z "$MAC_TARGET" ]; then
        printf 'Authorized Mac SSH destination (user@hostname; blank to cancel): '
        IFS= read -r MAC_TARGET || break
      fi
      if [ -z "$MAC_TARGET" ]; then continue; fi
      if [[ ! "$MAC_TARGET" =~ ^[a-zA-Z0-9_][a-zA-Z0-9_.-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]]; then
        echo "Invalid destination. Use user@hostname or user@IPv4-address."
        MAC_TARGET=""
        continue
      fi
      echo "Confirm the SSH host key against your Mac. Type exit to return."
      if ! ssh -t -o ConnectTimeout=10 -o ForwardAgent=no -o ClearAllForwardings=yes "$MAC_TARGET" 'if [ "$(uname -s)" = Darwin ] && command -v sw_vers >/dev/null; then sw_vers; exec /bin/bash -i; else echo "Destination is not macOS" >&2; exit 2; fi'; then
        echo "Mac connection failed or ended with an error."
        MAC_TARGET=""
      fi
      ;;
    3) bash "$ROOT/scripts/host-runtime.sh" || echo "Host checks reported a failure." ;;
    4|q|quit) break ;;
    *) echo "Select 1, 2, 3, or 4." ;;
  esac
done
