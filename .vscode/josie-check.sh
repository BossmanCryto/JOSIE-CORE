set -euo pipefail
umask 077
for c in codex flock timeout python3; do
  command -v "$c" >/dev/null || { echo "Missing $c"; exit 127; }
done
mkdir -p "$HOME/.cache/josie"
exec 9>"$HOME/.cache/josie/check.lock"
flock -n 9 || { echo 'A Codex check is already running.'; exit 75; }
codex --version
timeout 25 codex mcp list --json | python3 -c 'import sys,json
for item in json.load(sys.stdin):
 print(item["name"],item["auth_status"] if item["enabled"] else "disabled")'
if timeout 15 codex login status; then :
else
  rc=$?
  if [[ $rc != 1 || $1 != connect ]]; then echo "Sign-in check stopped ($rc). No model request."; exit "$rc"; fi
  timeout 600 codex login --device-auth
  timeout 15 codex login status
fi
if [[ $1 != connect ]]; then echo 'Local checks complete. No model request.'; exit 0; fi
reply=$(mktemp)
trap 'rm -f -- "$reply"' EXIT
echo 'Starting one short model check.'
timeout -k 5 75 codex exec --ephemeral --sandbox read-only -o "$reply" 'Do not use tools. Return only CODEX_CONNECTED.' </dev/null
[[ $(cat "$reply") == CODEX_CONNECTED ]] || { echo 'Unexpected model reply.'; exit 65; }
echo 'Verified Codex response.'
