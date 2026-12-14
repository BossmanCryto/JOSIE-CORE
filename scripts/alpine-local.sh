#!/bin/sh
# Fixed, local Alpine test environment; no network, host home, or device access.
set -eu
root="$HOME/.local/share/josie/alpine-development"
project=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
test -x "$root/usr/bin/python3" || { echo 'Alpine Python unavailable'; exit 2; }
case "${1:-check}" in
check)
  exec bwrap --ro-bind "$root" / --dev /dev --proc /proc --tmpfs /tmp --unshare-pid --unshare-net --unshare-ipc --die-with-parent --clearenv --setenv PATH /usr/sbin:/usr/bin:/sbin:/bin --setenv HOME /tmp --chdir / /bin/sh -ec 'cat /etc/os-release; python3 --version; apk --version; python3 -c "import sqlite3; print(sqlite3.sqlite_version)"'
  ;;
verify)
  exec bwrap --ro-bind "$root" / --dev /dev --proc /proc --tmpfs /tmp --ro-bind "$project/scripts" /tmp/project --unshare-pid --unshare-net --unshare-ipc --die-with-parent --clearenv --setenv PATH /usr/sbin:/usr/bin:/sbin:/bin --setenv HOME /tmp --chdir /tmp/project /bin/sh -ec 'sh linux-packages.sh self-test; sh linux-packages.sh check; python3 offline-knowledge.py self-test; python3 local-workspace.py self-test'
  ;;
*) echo 'Usage: alpine-local.sh check|verify' >&2; exit 2;;
esac
