#!/usr/bin/env bash
# shellcheck disable=SC2329  # cleanup is registered with trap
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
shopt -s nullglob

repo_dir=$(cd "$(dirname "$0")/.." && pwd)
cd "$repo_dir"
umask 077
state="${XDG_STATE_HOME:-$HOME/.local/state}/josie"
mkdir -p "$state"
chmod 700 "$state"

exec 9>"$state/maintenance.lock"
if ! flock -n 9; then
    exit 0
fi

temp=$(mktemp -d)
staging=""
cleanup() {
    if [[ -n "$staging" && -d "$staging" ]]; then
        rm -rf -- "$staging"
    fi
    if [[ -d "$temp" ]]; then
        rm -rf -- "$temp"
    fi
}
trap cleanup EXIT

: >"$state/maintenance.log"
chmod 600 "$state/maintenance.log"
exec >"$state/maintenance.log" 2>&1
date -u +"%Y-%m-%dT%H:%M:%SZ"

status=0
check() {
    "$@" || status=1
}

check find . -xdev -xtype l -print
check git status --short
check git diff --check

sh_files=(*.sh lib/*.sh scripts/*.sh)
for file in "${sh_files[@]}"; do
    [[ -f "$file" ]] && check bash -n "$file"
done
check python3 -B -m unittest discover -v
check python3 -B -W ignore -c 'import flask, requests, google.generativeai, google.cloud.secretmanager'
if command -v codex >/dev/null; then
    check codex login status
else
    echo "codex not found in PATH (skipping codex login check)" >&2
fi

if javac -d "$temp" src/com/jose/monolith/Monolith.java; then
    if output=$(java -cp "$temp" com.jose.monolith.Monolith) &&
       [[ "$output" == *"Monolith-Core Global: Online and Synchronized."* ]]; then
        printf '%s\n' "$output"
        if [[ "$status" -eq 0 ]]; then
            staging=$(mktemp -d "$PWD/.out.XXXXXX")
            cp -R -- "$temp"/. "$staging"/
            rm -rf -- out
            mv -- "$staging" out
            staging=""
        fi
    else
        status=1
    fi
else
    status=1
fi

echo "Exit status $status"
exit "$status"
