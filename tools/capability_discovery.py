#!/usr/bin/env python3
"""Bounded, read-only capability discovery for the current Linux host."""
import argparse
import datetime
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
import urllib.error
import urllib.request

TOOLS = ("python3", "node", "npm", "git", "gh", "curl", "openssl",
         "bwrap", "busybox", "ollama", "opencode", "codex", "firecrawl")
PUBLIC_ENDPOINTS = {
    "firecrawl_docs": "https://docs.firecrawl.dev/mcp-server",
    "github": "https://github.com",
    "apple_developer": "https://developer.apple.com/account/",
}

def command(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=8)
        return {"ok": p.returncode == 0, "exit": p.returncode,
                "output": p.stdout.strip()[:300]}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"ok": False, "error": type(e).__name__}

def probe(url):
    try:
        with urllib.request.urlopen(url, timeout=8) as response:
            return {"ok": 200 <= response.status < 300, "http": response.status}
    except urllib.error.HTTPError as e:
        return {"ok": False, "http": e.code}
    except OSError as e:
        return {"ok": False, "error": type(e).__name__}

def collect(online=False):
    disk = shutil.disk_usage("/")
    checks = {"python": command(["python3", "--version"])}
    for tool in ("node", "git", "openssl"):
        if shutil.which(tool):
            checks[tool] = command([tool, "--version"] if tool != "openssl" else [tool, "version"])
    if shutil.which("dpkg"):
        checks["package_audit"] = command(["dpkg", "--audit"])
    launcher = Path.home()/".local/bin/josie-alpine"
    checks["alpine_launcher"] = {"ok": launcher.is_file(), "kind": "presence_only"}
    if online:
        checks.update({name: probe(url) for name, url in PUBLIC_ENDPOINTS.items()})
        checks["ollama_local"] = probe("http://127.0.0.1:11434/api/version")
    return {"checks": checks, "tools": {name: bool(shutil.which(name)) for name in TOOLS},
            "disk_free_bytes": disk.free,
            "next": ["Use existing cloud workspace for heavy builds"] if disk.free < 2**31 else [],
            "limitations": ["Reachability is not authentication", "Presence is not runtime verification",
                            "No automatic installation, credentials, or account changes"]}

def save(root, result):
    os.umask(0o077)
    root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with sqlite3.connect(root/"history.sqlite3") as db:
        db.execute("CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, stamp TEXT, result TEXT)")
        previous = db.execute("SELECT result FROM runs ORDER BY id DESC LIMIT 1").fetchone()
        prior = json.loads(previous[0]) if previous else {}
        result["changes"] = {key: {"previous": prior.get("checks", {}).get(key, {}).get("ok"),
                                   "current": value["ok"]} for key, value in result["checks"].items()
                             if prior.get("checks", {}).get(key, {}).get("ok") != value["ok"]}
        cur = db.execute("INSERT INTO runs(stamp,result) VALUES(?,?)", (stamp, json.dumps(result)))
        ident = cur.lastrowid
        db.commit()
        assert json.loads(db.execute("SELECT result FROM runs WHERE id=?", (ident,)).fetchone()[0]) == result
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    report = {"run": ident, "timestamp": stamp, **result}
    with tempfile.NamedTemporaryFile(mode="w", dir=root, delete=False) as f:
        json.dump(report, f, indent=2)
        tmp = Path(f.name)
    tmp.replace(root/"latest.json")
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="Probe a fixed list of public/local endpoints")
    parser.add_argument("--state-dir", type=Path, default=Path.home()/".local/state/josie/portable-discovery")
    args = parser.parse_args()
    print(json.dumps(save(args.state_dir, collect(args.online)), indent=2))

if __name__ == "__main__":
    main()
