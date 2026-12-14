#!/usr/bin/env python3
"""Measure remote host conditions and apply a reversible lightweight editor profile."""
import argparse
import importlib.util
import os
import shutil
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

spec = importlib.util.spec_from_file_location("recovery", Path(__file__).with_name("vscode-recovery.py"))
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)

PROFILE = {
    "workbench.reduceMotion": "on",
    "editor.minimap.enabled": False,
    "editor.smoothScrolling": False,
    "editor.cursorSmoothCaretAnimation": "off",
    "editor.stickyScroll.enabled": False,
    "terminal.integrated.stickyScroll.enabled": False,
    "terminal.integrated.scrollback": 3000,
    "terminal.integrated.persistentSessionScrollback": 1000,
    "git.autofetch": False,
    "files.watcherExclude": {
        "**/node_modules/**": True, "**/.venv/**": True,
        "**/__pycache__/**": True, "**/.git/objects/**": True
    },
    "search.exclude": {
        "**/node_modules": True, "**/.venv": True, "**/__pycache__": True
    }
}

def run(args, root, timeout=8):
    try:
        p = subprocess.run(args, cwd=root, capture_output=True, text=True, timeout=timeout)
        return p.stdout.strip() if p.returncode == 0 else "Unavailable (exit %s)" % p.returncode
    except (OSError, subprocess.TimeoutExpired):
        return "Unavailable or timed out"

def report(root, label):
    print("\n=== " + label + " ===", flush=True)
    print("Logical CPUs:", os.cpu_count())
    print("Host load averages (1, 5, 15 min):", os.getloadavg())
    total, used, free = shutil.disk_usage(root)
    print("Disk free: %.1f GiB" % (free / 2**30))
    if Path("/proc/meminfo").exists():
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith(("MemTotal:", "MemAvailable:", "SwapTotal:", "SwapFree:")):
                print(line)
        print("Top processes (CPU averages; no command arguments):")
        print("\n".join(run(["ps", "-eo", "pid,comm,pcpu,rss", "--sort=-pcpu"], root).splitlines()[:9]))
        for p in ("cpu.max", "memory.max", "memory.current"):
            f = Path("/sys/fs/cgroup") / p
            if f.is_file():
                print(p + ":", f.read_text().strip())
    times = []
    for _ in range(3):
        start = time.monotonic()
        try:
            p = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            if p.returncode == 0:
                times.append((time.monotonic() - start)*1000)
        except (OSError, subprocess.TimeoutExpired):
            pass
    print("Median tracked Git status latency: %.1f ms" % statistics.median(times) if times else "Git timing unavailable")
    print("Browser/UI latency is not measured by this report.")

def profile(root, store):
    recovery.SETTINGS = PROFILE
    recovery.OBSOLETE = ()
    return recovery.apply(root, store)

def self_test():
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        root = base / "project"
        root.mkdir()
        path = recovery.safe_path(root)
        raw = b'{"editor.accessibilitySupport":"auto","custom":42,"terminal.integrated.scrollback":10000,"search.exclude":{"custom":true}}'
        recovery.atomic(path, raw)
        backup = profile(root, base / "backup")
        obj = recovery.jsonc(path.read_bytes())
        assert obj["editor.accessibilitySupport"] == "auto"
        assert obj["custom"] == 42 and obj["search.exclude"]["custom"]
        assert obj["terminal.integrated.scrollback"] == 3000
        assert profile(root, base / "backup") is None
        recovery.restore(root, backup)
        assert path.read_bytes() == raw
    print("PERFORMANCE PROFILE SELF-TEST PASS")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    root = Path(subprocess.check_output(["git","rev-parse","--show-toplevel"], text=True).strip()).resolve()
    report(root, "BASELINE" if not args.report_only else "CURRENT CONDITIONS")
    if args.report_only:
        return
    self_test()
    backup = profile(root, Path.home()/".josie"/"vscode-backups")
    if backup:
        import shlex
        print("Rollback: python3 scripts/vscode-recovery.py --restore", shlex.quote(str(backup)))
    report(root, "IMMEDIATE POST-WRITE CONDITIONS")
    print("Reload VS Code, then run python3 scripts/vscode-performance.py --report-only")
    print("Immediate metrics do not establish an editor speedup. No services, extensions, credentials or accessibility settings were changed.")

if __name__ == "__main__":
    main()
