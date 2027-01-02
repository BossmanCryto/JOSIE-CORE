#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd "$(dirname "$0")" && pwd)
temp_dir=$(mktemp -d)
trap 'rm -rf -- "$temp_dir"' EXIT
mkdir -p "$temp_dir/bin"

cat >"$temp_dir/bin/adb" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*" >>"$TEST_CALLS"
if [ "$1" = "connect" ]; then
    printf 'connected to %s\n' "$2"
elif [ "$1" = "devices" ]; then
    printf 'List of devices attached\n%s\tdevice\n' "$TEST_SERIAL"
fi
EOF
cat >"$temp_dir/bin/apt-get" <<'EOF'
#!/usr/bin/env bash
printf 'apt-get unexpectedly invoked\n' >&2
exit 99
EOF
chmod +x "$temp_dir/bin/"*

calls="$temp_dir/calls"
output=$(PATH="$temp_dir/bin:$PATH" TEST_CALLS="$calls" TEST_SERIAL="100.66.159.200:5555" \
    bash "$repo_root/scripts/josie_monolith.sh" 100.66.159.200 5555)
grep -Fq 'connect 100.66.159.200:5555' "$calls"
if [[ "$output" != *"Dependency installation is opt-in"* ]]; then
    echo "dependency installation is not reported as opt-in" >&2
    exit 1
fi
if [[ "$output" == *"apt-get unexpectedly invoked"* ]]; then
    echo "dependency installation ran without opt-in" >&2
    exit 1
fi

: >"$calls"
if PATH="$temp_dir/bin:$PATH" TEST_CALLS="$calls" TEST_SERIAL="100.66.159.200:5555" \
    bash "$repo_root/scripts/josie_monolith.sh" 8.8.8.8 5555 >"$temp_dir/invalid-target.log" 2>&1; then
    echo "public target was accepted" >&2
    exit 1
fi
if [ -s "$calls" ]; then
    echo "ADB ran for a rejected target" >&2
    exit 1
fi

if PATH="$temp_dir/bin:$PATH" TEST_CALLS="$calls" TEST_SERIAL="100.66.159.200:5555" \
    bash "$repo_root/scripts/josie_monolith.sh" 100.66.159.200 65536 >"$temp_dir/invalid-port.log" 2>&1; then
    echo "invalid ADB port was accepted" >&2
    exit 1
fi

echo "Monolith smoke tests passed."
