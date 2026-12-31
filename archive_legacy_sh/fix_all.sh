#!/usr/bin/env bash
# Validate local prerequisites and rebuild Monolith without changing system packages.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
shopt -s nullglob
cd "$(dirname "$0")"

for tool in git python3 java javac; do
  command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
git diff --check

sh_files=(*.sh lib/*.sh scripts/*.sh)
for file in "${sh_files[@]}"; do
  [[ -f "$file" ]] && bash -n "$file"
done
if command -v shellcheck >/dev/null; then
  shellcheck "${sh_files[@]}"
fi

py_files=(./*.py)
if (( ${#py_files[@]} > 0 )); then
  python3 -B - "${py_files[@]}" <<'PY'
import pathlib
import sys

failed = False
for name in sys.argv[1:]:
    path = pathlib.Path(name)
    try:
        compile(path.read_bytes(), name, "exec")
    except (OSError, SyntaxError, ValueError) as error:
        print(f"Syntax error in {name}: {error}", file=sys.stderr)
        failed = True
raise SystemExit(1 if failed else 0)
PY
fi

python3 -B -W ignore -c 'import flask, requests, google.generativeai, google.cloud.secretmanager'
if command -v codex >/dev/null; then
  codex login status
else
  echo "codex not found in PATH (skipping codex login check)" >&2
fi
python3 -B -m unittest discover

staging=$(mktemp -d "$PWD/.out.XXXXXX")
cleanup() {
  if [[ -n "${staging:-}" && -d "$staging" ]]; then
    rm -rf -- "$staging"
  fi
}
trap cleanup EXIT

javac -d "$staging" src/com/jose/monolith/Monolith.java
output=$(java -cp "$staging" com.jose.monolith.Monolith)
printf '%s\n' "$output"
[[ "$output" == *"Monolith-Core Global: Online and Synchronized."* ]] || {
  echo "Unexpected Monolith output" >&2
  exit 1
}
rm -rf -- out
mv -- "$staging" out
staging=""
echo "Local checks passed"
