#!/usr/bin/env bash
# JOSIE CLI: explicit commands; no hidden background execution.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
# Setup runs in a child process; reload its selected runtime on future invocations.
case "${1:-help}" in
  help|-h|--help|setup|update|packages) ;;
  *)
    export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
    if [ -s "$NVM_DIR/nvm.sh" ]; then
      set +u
      . "$NVM_DIR/nvm.sh" --no-use
      if ! nvm use --silent default >/dev/null; then
        echo "NVM default unavailable; run JOSIE update." >&2
      fi
      set -u
    fi
    ;;
esac
case "${1:-help}" in
  help|-h|--help)
    printf '%s\n' 'JOSIE CLI' 'launch      Verify runtime and launch host switcher; --repair installs missing dependencies' 'hosts       Interactive HUMMIE Linux / macOS switcher' 'portfolio   Catalog or compare authorized repositories' 'utc-desktop Check native desktop or open Debian/Swift documentation' 'offline     Local project notes and model runtime inventory' 'workspace   Local terminal interface and model adapters' 'native      Native system readiness, notification info and explicit test' 'packages    Native Linux package plan, check, install or self-test' 'capabilities  Report task placement for this host without installing anything' 'apple       Read-only USB readiness and IPA metadata inspection [IPA_PATH]' 'apple-sdk   Verify Apple SDK or compile SwiftUI smoke test on macOS' 'ci-status   Inspect GitHub workflow results without modifying jobs' 'rootshell   Launch host controller or check RootShell connection readiness' 'remote      Check and launch official Desktop Commander setup' 'audit       Read-only configuration and host diagnostics' 'fix         Repair workspace settings with backups' 'verify      Run fixture tests' 'linux       Validate current Linux host' 'macos       Validate current macOS host' 'full        Host checks, settings repair, UI agent build' 'restore     Restore a specified backup: restore PATH' 'setup       Install development dependencies (explicit)' 'update      Refresh supported packages, latest Node LTS and Python environment' 'versions    Report active tool versions and current npm package metadata' 'inventory   Read-only JSON inventory of host, tools, source and gaps' ;;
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
  rootshell)
    case "$(uname -s)" in
      Linux) ;;
      Darwin) command -v sw_vers >/dev/null || { echo 'Use a real remote host, not the iPad local shell.' >&2; exit 2; } ;;
      *) echo 'Unsupported host.' >&2; exit 2 ;;
    esac
    case "${2:-}" in
      --check)
        echo '=== ROOTSHELL CONNECTION READINESS ==='
        printf 'Host OS: %s\n' "$(uname -s)"
        printf 'Host account: %s\n' "$(id -un)"
        for t in ssh sshd tailscale tailscaled gh tmux; do
          if command -v "$t" >/dev/null; then echo "$t: installed"; else echo "$t: missing"; fi
        done
        if [ "$(id -u)" -eq 0 ]; then echo 'Root session detected. Do not expose it to a network.'; fi
        if [ -n "${CODESPACE_NAME:-}" ] && [[ "${CODESPACE_NAME:-}" =~ ^[a-zA-Z0-9-]+$ ]]; then
          printf 'Authenticated browser entry: https://github.com/codespaces/%s\n' "${CODESPACE_NAME:-}"
        fi
        echo 'Native RootShell SSH requires an authorized reachable host with SSH and authentication configured.'
        echo 'No new network services or public ports were enabled.'
        ;;
      --gateway)
        if [ -n "${CODESPACE_NAME:-}" ]; then echo 'Already inside a Codespace; use rootshell without --gateway.' >&2; exit 2; fi
        command -v gh >/dev/null || { echo 'GitHub CLI required on the gateway.' >&2; exit 2; }
        gh auth status >/dev/null 2>&1 || { echo 'Authenticate GitHub CLI on the gateway first.' >&2; exit 2; }
        echo 'Choose the existing authorized Codespace; an SSH server is required there.'
        gh codespace ssh
        ;;
      '') bash scripts/hummie-hosts.sh ;;
      *) echo 'Usage: josie-cli.sh rootshell [--check|--gateway]' >&2; exit 2 ;;
    esac ;;
  launch)
    case "${2:-}" in ''|--check|--repair) ;; *) echo 'Usage: josie-cli.sh launch [--check|--repair]' >&2; exit 2 ;; esac
    mode="${2:-}"
    case "$(uname -s)" in
      Linux) platform=linux ;;
      Darwin) command -v sw_vers >/dev/null || { echo 'Connect to a real Mac first.' >&2; exit 2; }; platform=macos ;;
      *) echo 'Use a real Linux or macOS host.' >&2; exit 2 ;;
    esac
    echo '=== JOSIE / HUMMIE LAUNCH ==='
    readiness() {
      command -v python3 >/dev/null || return 1
      local report
      report="$(bash "$ROOT/scripts/josie-cli.sh" inventory)" || return 1
      printf '%s\n' "$report"
      printf '%s\n' "$report" | python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(1 if d["missing_required"] or not d["python_environment"]["present"] or not d["python_environment"]["versions"] else 0)' || return 1
      "$HOME/.venvs/josie/bin/python" -m pip check
    }
    if ! readiness; then
      if [ "$mode" != --repair ]; then
        echo 'Dependency check failed. Use launch --repair for explicit dependency installation.' >&2
        exit 2
      fi
      bash "$ROOT/scripts/josie-cli.sh" update
      readiness || { echo 'Dependency repair could not be verified.' >&2; exit 2; }
    fi
    bash "$ROOT/scripts/josie-cli.sh" "$platform"
    bash "$ROOT/scripts/josie-cli.sh" verify
    bash "$ROOT/scripts/josie-cli.sh" rootshell --check
    echo 'HOST CHECKS PASS; native iPad SSH and a separate Mac still require live verification.'
    if [ "$mode" != --check ] && [ -t 0 ] && [ -t 1 ]; then
      bash "$ROOT/scripts/josie-cli.sh" hosts
    fi ;;
  portfolio) shift; python3 scripts/repo-portfolio.py "$@" ;;
  utc-desktop) shift; bash scripts/utc-desktop.sh "$@" ;;
  offline) shift; python3 scripts/offline-knowledge.py "$@" ;;
  workspace) shift; python3 scripts/local-workspace.py "$@" ;;
  native) shift; python3 scripts/native-system.py "$@" ;;
  packages) shift; sh scripts/linux-packages.sh "$@" ;;
  capabilities)
    python3 - <<'PY'
import json, os, pathlib, platform, shutil
system=platform.system()
root=pathlib.Path.cwd()
tools={k:bool(shutil.which(k)) for k in ("git","gh","python3","node","npm","ssh","sshd","tailscale","docker","qemu-system-x86_64","idevice_id","xcodebuild","xcrun")}
usb=pathlib.Path("/dev/bus/usb").is_dir() if system=="Linux" else None
kvm=os.access("/dev/kvm",os.R_OK|os.W_OK) if system=="Linux" else None
disk=shutil.disk_usage(root).free//(1024**2)
cloud=bool(os.environ.get("CODESPACES") or os.environ.get("GITHUB_ACTIONS"))
print(json.dumps({"host":platform.node(),"os":system,"arch":platform.machine(),"cloud_marker":cloud,"free_disk_mib":disk,"tools":tools,"usb_bus_present":usb,"kvm_accessible":kvm,"recommended_tasks":{"source_and_tests":"eligible" if tools["git"] and tools["python3"] else "tools_missing","portfolio":"requires GitHub auth" if tools["gh"] else "GitHub CLI missing","linux_vm":"requires guest and runtime test" if kvm and tools["qemu-system-x86_64"] else "not ready","apple_compile":"requires SDK check" if system=="Darwin" and tools["xcodebuild"] else "use authorized macOS runner","physical_apple_device":"requires device detection and trust" if usb and not cloud else "not verified","large_builds":"prefer cloud" if disk<4096 else "check memory and job requirements"}},indent=2))
PY
    ;;
  apple) shift; python3 scripts/apple-readiness.py "$@" ;;
  apple-sdk) shift; bash scripts/apple-sdk.sh "$@" ;;
  ci-status)
    command -v gh >/dev/null || { echo 'GitHub CLI required.' >&2; exit 2; }
    gh run list --repo BossmanCryto/JOSIE-CORE --branch dev/linux-macos-runtime --limit 10 --json databaseId,headSha,name,status,conclusion,url
    ;;

  hosts) bash scripts/hummie-hosts.sh ;;
  audit) python3 scripts/josie-settings.py --audit-only ;;
  fix) python3 scripts/josie-settings.py ;;
  verify)
    sh scripts/linux-packages.sh self-test
    python3 scripts/offline-knowledge.py self-test
    python3 scripts/local-workspace.py self-test
    python3 scripts/native-system.py self-test
    python3 scripts/repo-portfolio.py self-test
    python3 scripts/apple-readiness.py --self-test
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
  setup|update)
    if [ "${2:-}" = --core ]; then sh scripts/linux-packages.sh install; else bash scripts/setup-development.sh; fi ;;
  inventory)
    python3 - <<'PY'
import json, os, platform, shutil, subprocess, sys
from pathlib import Path
def run(args):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=8)
        output=(p.stdout or p.stderr).strip().splitlines()
        return {"status":"ok" if p.returncode==0 else "error","version":output[0][:250] if output and p.returncode==0 else None}
    except (OSError,subprocess.TimeoutExpired):
        return {"status":"unavailable","version":None}
tools={}
required={"bash","git","python3","node","npm","npx","curl","ssh"}
for name in sorted(required|{"gh","jq","java","javac","tmux","code","docker","brew","swift","xcodebuild"}):
    path=shutil.which(name)
    args=[name,"-V" if name in ("ssh","tmux") else "-version" if name in ("java","javac","xcodebuild") else "--version"]
    result=run(args) if path else {"status":"missing","version":None}
    tools[name]={"required":name in required,**result}
if tools["node"]["status"]=="ok":
    v=tools["node"]["version"].lstrip("v").split(".")
    try:
        if tuple(map(int,v[:2]))<(22,12): tools["node"]["status"]="outdated"
    except ValueError: tools["node"]["status"]="unknown"
root=Path.cwd()
scripts={str(p.relative_to(root)):run(["bash","-n",str(p)])["status"] for p in sorted((root/"scripts").glob("*.sh"))}
venv=Path.home()/".venvs/josie/bin/python"
packages={}
if venv.is_file():
    p=subprocess.run([str(venv),"-c","import importlib.metadata as m,json; print(json.dumps({p:m.version(p) for p in ['flask','requests','httpx','pydantic','python-dotenv','pytest','pip']}))"],capture_output=True,text=True,timeout=10)
    if p.returncode==0: packages=json.loads(p.stdout)
report={"host":{"os":platform.system(),"architecture":platform.machine(),"codespace":bool(os.getenv("CODESPACES"))},"revision":run(["git","rev-parse","--short","HEAD"])["version"],"tools":tools,"shell_syntax":scripts,"python_environment":{"present":venv.is_file(),"versions":packages},"missing_required":[k for k,v in tools.items() if v["required"] and v["status"]!="ok"],"external_checks":{"desktop_commander":"requires connector verification","mac_remote":"requires authorized reachable Mac","rootshell":"requires live client confirmation","api_auth":"not tested"}}
print(json.dumps(report,indent=2))
PY
    ;;
  versions)
    for tool in git gh python3 node npm npx java curl ssh; do
      if command -v "$tool" >/dev/null; then
        case "$tool" in
          ssh) "$tool" -V 2>&1 ;;
          java) "$tool" -version 2>&1 ;;
          *) "$tool" --version ;;
        esac
      else echo "$tool: MISSING"; fi
    done
    if command -v npm >/dev/null; then
      for pkg in npm @wonderwhy-er/desktop-commander @vscode/vsce; do
        npm view "$pkg@latest" version engines --json --fetch-retries=1 --fetch-timeout=15000 || echo "Metadata unavailable: $pkg"
      done
    fi ;;
  *) echo 'Unknown command; use help' >&2; exit 2 ;;
esac
