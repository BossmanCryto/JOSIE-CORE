#!/usr/bin/env python3
"""Inventory and test development capabilities without installing packages."""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import urllib.request
from datetime import datetime, timezone

SOURCE = "https://raw.githubusercontent.com/github-linguist/linguist/main/lib/linguist/languages.yml"
ROOT = Path.home() / ".local/share/josie/language-knowledge"

def catalog():
    with urllib.request.urlopen(SOURCE, timeout=20) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("Catalog exceeds size limit")
    # Extract only top-level names and their type from this known YAML layout.
    entries = {}
    name = None
    for line in raw.decode("utf-8").splitlines():
        match = re.fullmatch(r"([^\s#].*):\s*", line)
        if match:
            name = match.group(1).strip("'\"")
        elif name and re.fullmatch(r"  type: (programming|data|markup|prose)", line):
            entries[name] = line.split(": ", 1)[1]
    if len(entries) < 100:
        raise ValueError("Unexpected catalog format")
    return {"source": SOURCE, "sha256": hashlib.sha256(raw).hexdigest(),
            "entries": entries}

def commands():
    result = {}
    for folder in os.get_exec_path():
        if not os.path.isabs(folder):
            continue
        try:
            for p in Path(folder).iterdir():
                if p.is_file() and os.access(p, os.X_OK):
                    result.setdefault(p.name, str(p))
        except OSError:
            continue
    return result

def test_all():
    tests = [
        ("POSIX shell", [["sh", "-c", "echo 42"]]),
        ("Bash", [["bash", "-c", "echo $((6*7))"]]),
        ("Dash", [["dash", "-c", "echo $((6*7))"]]),
        ("Zsh", [["zsh", "-f", "-c", "echo $((6*7))"]]),
        ("Python", [["python3", "-I", "-c", "print(6*7)"]]),
        ("JavaScript", [["node", "-e", "console.log(6*7)"]]),
        ("Perl", [["perl", "-e", "print 6*7, qq(\\n)"]]),
        ("AWK", [["awk", "BEGIN {print 6*7}"]]),
        ("SQL (SQLite via Python)", [["python3", "-I", "-c", "import sqlite3; print(sqlite3.connect(':memory:').execute('SELECT 6*7').fetchone()[0])"]]),
        ("C", [["gcc", "main.c", "-o", "test-c"], ["./test-c"]]),
        ("C++", [["g++", "main.cpp", "-o", "test-cpp"], ["./test-cpp"]]),
        ("Rust", [["rustc", "main.rs", "-o", "test-rust"], ["./test-rust"]]),
        ("Ruby", [["ruby", "-e", "puts 6*7"]]),
        ("PHP", [["php", "-r", "echo 6*7, PHP_EOL;"]]),
        ("Lua", [["lua", "-e", "print(6*7)"]]),
        ("Go", [["go", "run", "main.go"]]),
        ("Java", [["java", "Main.java"]]),
        ("Julia", [["julia", "--startup-file=no", "-e", "println(6*7)"]]),
        ("R", [["Rscript", "--vanilla", "-e", "cat(6*7)"]]),
        ("Swift", [["swift", "main.swift"]]),
    ]
    files = {
        "main.c": '#include <stdio.h>\nint main(void){printf("%d\\n",6*7);}\n',
        "main.cpp": '#include <iostream>\nint main(){std::cout<<6*7<<"\\n";}\n',
        "main.rs": 'fn main(){println!("{}",6*7);}\n',
        "main.go": 'package main\nimport "fmt"\nfunc main(){fmt.Println(6*7)}\n',
        "Main.java": 'class Main {public static void main(String[] args){System.out.println(6*7);}}\n',
        "main.swift": 'print(6*7)\n',
    }
    results = {}
    with tempfile.TemporaryDirectory(prefix="josie-language-") as tmp:
        for name, source in files.items():
            (Path(tmp) / name).write_text(source)
        env = dict(os.environ, GOTOOLCHAIN="local", GOPROXY="off", GOSUMDB="off",
                   GOCACHE=str(Path(tmp)/"go-cache"))
        for name, steps in tests:
            if not shutil.which(steps[0][0]):
                results[name] = {"status": "missing", "runtime": steps[0][0]}
                continue
            try:
                for step in steps:
                    proc = subprocess.run(step, cwd=tmp, env=env, capture_output=True,
                                          text=True, timeout=25, check=True)
                results[name] = {"status": "pass" if proc.stdout.strip() == "42" else "fail",
                                 "output": proc.stdout.strip()[:200]}
            except (OSError, subprocess.SubprocessError) as exc:
                results[name] = {"status": "fail", "detail": str(exc)[:200]}
    return results

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-catalog", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.umask(0o077)
    path = ROOT / "inventory.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    data["updated"] = datetime.now(timezone.utc).isoformat()
    data["commands"] = commands()
    if args.refresh_catalog:
        try:
            data["catalog"] = catalog()
            data.pop("catalog_error", None)
        except Exception as exc:
            data["catalog_error"] = str(exc)
    if args.test:
        data["tests"] = test_all()
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2, sort_keys=True))
    temp.replace(path)
    print("Executable names on PATH:", len(data["commands"]))
    if "catalog" in data:
        print("Catalog:", dict(collections.Counter(data["catalog"]["entries"].values())))
    if "catalog_error" in data:
        print("Catalog error:", data["catalog_error"])
    for name, result in data.get("tests", {}).items():
        print(name + ":", result["status"])
    print("Saved:", path)

if __name__ == "__main__":
    main()
