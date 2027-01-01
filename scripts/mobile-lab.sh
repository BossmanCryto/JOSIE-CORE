#!/usr/bin/env bash
# Host-side lab: explicit package installation, isolated QEMU smoke test,
# and read-only IPA metadata inspection. No network listeners or device changes.
set -euo pipefail
cd "$(dirname "$0")/.."
mode="check"
ipa=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --setup) mode=setup; shift ;;
    --check) shift ;;
    --ipa) [ "$#" -ge 2 ] || exit 2; ipa="$2"; shift 2 ;;
    *) echo 'Usage: bash scripts/mobile-lab.sh [--setup] [--ipa /path/app.ipa]'; exit 2 ;;
  esac
done
[ "$(uname -s)" = Linux ] && [ "$(uname -m)" = x86_64 ] || { echo 'Run on an authorized x86_64 Linux host, not the local iPad shell.'; exit 2; }
if ! command -v qemu-system-x86_64 >/dev/null || ! command -v qemu-img >/dev/null; then
  if [ "$mode" != setup ]; then echo 'QEMU missing; run with --setup to install it.'; exit 2; fi
  elevate=()
  if [ "$(id -u)" -ne 0 ]; then elevate=(sudo); fi
  "${elevate[@]}" apt-get update
  "${elevate[@]}" apt-get install -y --no-install-recommends qemu-system-x86 qemu-utils
fi
qemu-system-x86_64 --version | sed -n '1p'
qemu-img --version | sed -n '1p'
python3 - <<'PY'
import json, subprocess
for accelerator in ("kvm", "tcg"):
    command=["qemu-system-x86_64","-machine",f"q35,accel={accelerator}","-m","128","-nodefaults","-display","none","-serial","none","-nic","none","-S","-qmp","stdio"]
    try:
        p=subprocess.run(command,input='{"execute":"qmp_capabilities"}\n{"execute":"query-kvm"}\n{"execute":"quit"}\n',text=True,capture_output=True,timeout=15)
        replies=[]
        for line in p.stdout.splitlines():
            try: replies.append(json.loads(line))
            except ValueError: pass
        result=next((x["return"] for x in replies if isinstance(x.get("return"),dict) and "enabled" in x["return"]),None)
        if p.returncode==0 and result is not None and (accelerator!="kvm" or result["enabled"]):
            print(f"QEMU {accelerator}: PASS (paused VM created and closed; no guest OS booted)")
            break
        print(f"QEMU {accelerator}: unavailable")
    except (OSError,subprocess.TimeoutExpired):
        print(f"QEMU {accelerator}: failed or timed out")
else:
    raise SystemExit("No accelerator passed")
PY
bash scripts/josie-cli.sh launch --check
if [ -n "$ipa" ]; then
  python3 - "$ipa" <<'PY'
import pathlib, plistlib, sys, zipfile
p=pathlib.Path(sys.argv[1])
with zipfile.ZipFile(p) as z:
    entries=[i for i in z.infolist() if i.filename.startswith("Payload/") and i.filename.count("/")==2 and i.filename.endswith(".app/Info.plist")]
    if len(entries)!=1 or entries[0].file_size>2*1024*1024:
        raise SystemExit("No unique, reasonably sized main Info.plist")
    d=plistlib.loads(z.read(entries[0]))
    for key in ("CFBundleIdentifier","CFBundleShortVersionString","MinimumOSVersion","UIDeviceFamily"):
        print(f"{key}: {d.get(key)}")
    print("Metadata only: does not verify signature or installability.")
PY
else
  echo 'No IPA supplied. Use --ipa /absolute/path/app.ipa to inspect a trusted app.'
fi
echo 'iPad installation requires an authorized signed app and supported distribution.'
echo 'QEMU is not an iPadOS IPA runtime. No USB forwarding or macOS VM was configured.'
