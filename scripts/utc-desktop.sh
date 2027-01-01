#!/usr/bin/env bash
# Native desktop diagnostics; no background process or network listener.
set -euo pipefail
case "${1:-check}" in
  check)
    printf 'Desktop: %s (%s)\n' "${XDG_CURRENT_DESKTOP:-unknown}" "${XDG_SESSION_TYPE:-unknown}"
    for t in xprop xwininfo xfce4-screenshooter xdg-open busctl systemctl ssh; do
      if command -v "$t" >/dev/null 2>&1; then printf '%s: available\n' "$t"; else printf '%s: missing\n' "$t"; fi
    done
    if command -v xprop >/dev/null && [ -n "${DISPLAY:-}" ] && xprop -root _NET_ACTIVE_WINDOW >/dev/null 2>&1; then
      echo 'X11 display: reachable'
    else
      echo 'X11 display: unavailable'
    fi
    if command -v busctl >/dev/null && busctl --user status >/dev/null 2>&1; then echo 'D-Bus user session: reachable'; else echo 'D-Bus user session: unavailable'; fi
    echo 'No new services or remote access enabled.'
    ;;
  open)
    case "${2:-}" in
      debian) url=https://www.debian.org/ ;;
      swift) url=https://developer.apple.com/swift/ ;;
      *) echo 'Usage: utc-desktop.sh open debian|swift' >&2; exit 2 ;;
    esac
    [ -n "${DISPLAY:-}" ] || { echo 'No active display' >&2; exit 2; }
    command -v xdg-open >/dev/null
    xdg-open "$url"
    ;;
  *) echo 'Usage: utc-desktop.sh check | open debian|swift' >&2; exit 2 ;;
esac
