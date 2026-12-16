#!/bin/sh
# JOSIE portable host diagnostics. No package installs or repository writes.
set -u
failed=0
printf '%s\n' '=== JOSIE CORE HOST CHECK ==='
uname -s
for tool in git curl; do
    if command -v "$tool" >/dev/null 2>&1; then
        printf '%s: available\n' "$tool"
    else
        printf '%s: missing\n' "$tool" >&2
        failed=1
    fi
done
if command -v git >/dev/null 2>&1; then
    if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
        git status --short || failed=1
    else
        printf '%s\n' 'Not inside a Git worktree; run from JOSIE-CORE.' >&2
        failed=1
    fi
fi
probe() {
    name=$1
    url=$2
    allowed=$3
    if code=$(curl -sS --connect-timeout 5 --max-time 12 -o /dev/null -w '%{http_code}' "$url"); then
        printf '%s HTTP %s\n' "$name" "$code"
        case ",$allowed," in
            *",$code,"*) return 0 ;;
        esac
    else
        printf '%s: transport error\n' "$name" >&2
    fi
    failed=1
}
if command -v curl >/dev/null 2>&1; then
    probe OpenAI https://api.openai.com/v1/models 200,401
    probe GitHub https://api.github.com 200
    probe Desktop-Commander https://mcp.desktopcommander.app/ 200
fi
printf '%s\n' 'HTTP checks do not establish API authorization or device registration.'
if [ "$failed" -ne 0 ]; then
    printf '%s\n' 'CHECKS INCOMPLETE' >&2
    exit 1
fi
printf '%s\n' 'HOST CHECKS PASSED'
