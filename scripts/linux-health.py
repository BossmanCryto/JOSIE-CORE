#!/usr/bin/env python3
"""Portable Linux health diagnostics, with no network scanning or system changes."""
import argparse
import platform
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

GROUPS = {
    "hardware": ("lsusb", "lspci", "lsblk", "lscpu", "udevadm"),
    "resources": ("free", "vmstat", "df", "uptime"),
    "network": ("ip", "ss", "curl", "openssl", "ssh"),
    "desktop": ("xprop", "xwininfo", "xrandr", "xfce4-screenshooter", "busctl", "gdbus", "xdg-open"),
    "development": ("git", "python3", "node", "npm", "cc", "make", "swift", "xcodebuild"),
    "mobile": ("adb", "fastboot", "idevice_id"),
    "models": ("ollama", "llama-cli", "llama-server"),
    "packages": ("apt-get", "dpkg", "dnf", "apk", "pacman", "zypper", "brew", "nix-env", "xbps-query"),
    "virtualization": ("qemu-system-x86_64", "docker", "podman"),
}
CHECKS = (
    ("USB inventory", ("lsusb",)),
    ("PCI inventory", ("lspci",)),
    ("Block device sizes and types", ("lsblk", "-o", "NAME,SIZE,TYPE")),
    ("CPU architecture", ("uname", "-m")),
    ("Memory", ("free", "-h")),
    ("Root filesystem", ("df", "-h", "/")),
    ("Uptime", ("uptime",)),
    ("Local socket totals", ("ss", "-s")),
    ("TLS library", ("openssl", "version")),
    ("Git", ("git", "--version")),
    ("Debian package consistency", ("dpkg", "--audit")),
)
def distro():
    for path in (Path("/etc/os-release"), Path("/usr/lib/os-release")):
        if path.is_file():
            values = dict(line.split("=", 1) for line in path.read_text(errors="replace").splitlines() if "=" in line and not line.startswith("#"))
            return values.get("PRETTY_NAME", values.get("ID", "unknown")).strip('"')
    return platform.system()

def inventory():
    print("Distribution:", distro())
    print("Host:", platform.system(), platform.machine())
    present = absent = 0
    for label, tools in GROUPS.items():
        yes = [tool for tool in tools if shutil.which(tool)]
        no = [tool for tool in tools if not shutil.which(tool)]
        present += len(yes)
        absent += len(no)
        print(f"{label}: {len(yes)}/{len(tools)} available")
        if yes: print("  present:", ", ".join(yes))
        if no: print("  missing:", ", ".join(no))
    print(f"Tool inventory: {present} available, {absent} missing")
    print("Python SQLite:", sqlite3.sqlite_version)
    print("Home free MiB:", shutil.disk_usage(Path.home()).free // 1048576)
    return 0

def classify(args, result):
    if result.returncode != 0:
        return "REVIEW"
    if args[0] == "dpkg" and (result.stdout.strip() or result.stderr.strip()):
        return "REVIEW"
    return "PASS"

def execute(args, which=shutil.which, run=subprocess.run):
    if not which(args[0]):
        return "SKIP", "Tool unavailable on this host"
    try:
        result = run(args, capture_output=True, text=True, errors="replace", timeout=8)
        return classify(args, result), result.stdout.strip()[:4000]
    except (OSError, subprocess.TimeoutExpired):
        return "REVIEW", "Execution unavailable or timed out"

def check():
    results = []
    for label, args in CHECKS:
        print("\n===", label, "===", flush=True)
        status, output = execute(args)
        if output: print(output)
        print(status)
        results.append(status)
    print("\nSummary:", results.count("PASS"), "PASS,", results.count("SKIP"), "SKIP,", results.count("REVIEW"), "REVIEW")
    print("No system settings, package repositories or device permissions changed.")
    return int("REVIEW" in results)

def self_test():
    result = lambda rc, out="", err="": subprocess.CompletedProcess([], rc, out, err)
    assert classify(("git",), result(0)) == "PASS"
    assert classify(("git",), result(1)) == "REVIEW"
    assert classify(("dpkg",), result(0, "broken package")) == "REVIEW"
    assert execute(("missing-tool",), which=lambda _: None)[0] == "SKIP"
    assert execute(("git",), which=lambda _: "/fixture/git", run=lambda *a, **k: result(0, "fixture")) == ("PASS", "fixture")
    print("PASS: success, failure, missing tools, package warnings and fixed argument execution")
    return 0

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="inventory", choices=("inventory", "check", "self-test"))
    args = parser.parse_args()
    if args.action == "self-test": return self_test()
    if platform.system() != "Linux":
        print("This adapter targets Linux; use the existing Apple or host adapter.")
        return 2
    return inventory() if args.action == "inventory" else check()

if __name__ == "__main__":
    sys.exit(main())
