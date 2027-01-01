#!/usr/bin/env python3
"""One bounded, reversible settings workflow for JOSIE Codespaces."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

recovery = load("recovery", "vscode-recovery.py")
performance = load("performance", "vscode-performance.py")
OVERLAY = {"terminal.integrated.accessibleViewFocusOnCommandExecution": False}
PROFILE = {**performance.PROFILE, **OVERLAY}

def targets(root, home):
    result = [("workspace", root / ".vscode" / "settings.json")]
    for base in (".vscode-remote", ".vscode-server", ".vscode-server-insiders"):
        p = home / base / "data" / "Machine" / "settings.json"
        if p.is_file():
            result.append(("remote candidate", p))
    return result

def audit(root, home):
    print("=== CONFIGURATION LAYERS ===")
    for label, path in targets(root, home):
        if not path.exists():
            print(label, path, "not created")
            continue
        if path.is_symlink() or path.parent.is_symlink():
            print(label, path, "symlink; skipped")
            continue
        try:
            cfg = recovery.jsonc(path.read_bytes())
            status = {k: cfg.get(k, "<inherited>") for k in OVERLAY}
            print(label, path, json.dumps(status))
            print("Language overrides:", ", ".join(k for k in cfg if k.startswith("[") and k.endswith("]")) or "none")
        except (OSError, ValueError) as exc:
            print(label, path, "unreadable or invalid JSON:", type(exc).__name__)
    print("Browser User, profile, keybindings, policy and effective values: inspect within VS Code.")
    print("No full settings files, environment variables, credentials or terminal history are printed.")

def apply(root, store):
    recovery.SETTINGS = PROFILE
    recovery.OBSOLETE = ()
    backup = recovery.apply(root, store)
    path = recovery.safe_path(root)
    for attempt in range(1, 4):
        cfg = recovery.jsonc(path.read_bytes())
        valid = all(
            isinstance(cfg.get(k), dict) and all(cfg[k].get(a) == b for a,b in v.items())
            if isinstance(v, dict) else cfg.get(k) == v
            for k,v in PROFILE.items()
        )
        if valid:
            print("Workspace verification PASS, attempt", attempt)
            return backup
        # Do not fight concurrent editors, policies or Settings Sync.
        print("Configuration drift detected; not overwriting concurrent changes.")
        break
    raise RuntimeError("Workspace configuration did not converge; inspect before retrying.")

def self_test():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        root = base / "project"
        root.mkdir()
        path = recovery.safe_path(root)
        initial = b'{"terminal.integrated.accessibleViewFocusOnCommandExecution":true,"editor.accessibilitySupport":"auto","custom":42}'
        recovery.atomic(path, initial)
        backup = apply(root, base / "backup")
        cfg = recovery.jsonc(path.read_bytes())
        assert cfg["terminal.integrated.accessibleViewFocusOnCommandExecution"] is False
        assert cfg["editor.accessibilitySupport"] == "auto"
        assert cfg["custom"] == 42
        assert apply(root, base / "backup") is None
        recovery.restore(root, backup)
        assert path.read_bytes() == initial
    print("UNIFIED SELF-TEST PASS")

def command(args, timeout=120):
    return subprocess.run(args, check=True, timeout=timeout)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--build-agent", action="store_true")
    parser.add_argument("--full", action="store_true", help="Also check the host runtime and build the settings agent")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    root = Path(subprocess.check_output(["git","rev-parse","--show-toplevel"], text=True).strip()).resolve()
    home = Path.home()
    os.chdir(root)
    host_failed = False
    if args.full:
        try:
            command(["bash", str(HERE/"host-runtime.sh")], timeout=60)
        except (OSError, subprocess.SubprocessError) as exc:
            print("HOST CHECK FAILED:", type(exc).__name__)
            host_failed = True
    audit(root, home)
    performance.report(root, "BASELINE")
    if args.audit_only:
        return
    command([sys.executable, str(HERE/"vscode-recovery.py"), "--self-test"])
    command([sys.executable, str(HERE/"vscode-performance.py"), "--self-test"])
    self_test()
    backup = apply(root, home/".josie"/"vscode-backups")
    if backup:
        import shlex
        print("Rollback: python3 scripts/vscode-recovery.py --restore", shlex.quote(str(backup)))
    audit(root, home)
    performance.report(root, "POST-WRITE")
    print("=== TOOL AVAILABILITY ===")
    for tool in ("git","gh","python3","node","npm","npx","java","javac","docker","code","curl","jq","ssh"):
        print(tool, shutil.which(tool) or "MISSING")
    if args.build_agent or args.full:
        if not all(shutil.which(t) for t in ("node","npx")):
            raise SystemExit("Agent build blocked: Node.js or npx not available. Workspace repair completed.")
        command([sys.executable, str(HERE/"build-settings-agent.py"), "--self-test"])
        # Unique output avoids overwriting any earlier package.
        out = home/".josie"/("josie-settings-agent-"+str(os.getpid())+".vsix")
        command([sys.executable, str(HERE/"build-settings-agent.py"), "--output", str(out)], timeout=240)
        if shutil.which("code"):
            try:
                command(["code","--install-extension",str(out)],timeout=120)
                print("CLI installation returned success; browser activation still unverified.")
            except (OSError, subprocess.SubprocessError):
                print("CLI installation failed. Use Extensions: Install from VSIX with",out)
        else:
            print("Use Extensions: Install from VSIX with",out)
    print("=== NEXT CHECK ===")
    print("Reload the VS Code window, run JOSIE: Audit Settings if installed, and test terminal input.")
    print("Browser settings, shortcut conflicts, remote user overrides and UI behavior are not verified by this command.")
    print("No automatic background loop, global resets, permission changes or extra Codespaces.")
    if host_failed:
        raise SystemExit("Workspace steps completed, but host runtime check failed.")

if __name__ == "__main__":
    main()
