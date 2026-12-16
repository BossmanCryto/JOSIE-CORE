#!/usr/bin/env python3
"""Local project notebook and offline runtime inventory. No network access."""
import argparse
import os
import platform
import shutil
import sqlite3
import tempfile
from pathlib import Path

def connect(path):
    path = Path(path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.umask(0o077)
    con = sqlite3.connect(path)
    path.chmod(0o600)
    con.execute("CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL, source TEXT NOT NULL, UNIQUE(title, source))")
    return con

def add(con, title, body, source):
    con.execute("INSERT INTO notes(title,body,source) VALUES(?,?,?) ON CONFLICT(title,source) DO UPDATE SET body=excluded.body", (title,body,source))
    con.commit()

def search(con, query):
    terms = query.casefold().split()
    if not terms:
        return []
    return [(title,body,source) for title,body,source in con.execute("SELECT title,body,source FROM notes ORDER BY id") if all(t in (title+" "+body).casefold() for t in terms)][:20]

def status():
    print("Platform:", platform.system(), platform.machine())
    print("Python:", platform.python_version())
    print("SQLite:", sqlite3.sqlite_version)
    print("Disk free MiB:", shutil.disk_usage(Path.home()).free // (1024*1024))
    for name in ("ollama", "llama-cli", "llama-server", "python3", "ssh", "xdg-open"):
        print(name + ":", "available" if shutil.which(name) else "missing")
    print("Local notebook: no cloud credentials or network required")
    print("Model inventory only; no model inference verified")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", default=str(Path.home()/".local/share/josie/offline/notes.sqlite3"))
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("self-test")
    imp = sub.add_parser("add")
    imp.add_argument("file", type=Path)
    imp.add_argument("--title", required=True)
    imp.add_argument("--source", required=True)
    find = sub.add_parser("search")
    find.add_argument("query")
    sub.add_parser("list")
    args = p.parse_args()
    if args.cmd == "status":
        status()
        return
    if args.cmd == "self-test":
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"fixture.sqlite3"
            with connect(path) as con:
                add(con,"Fixture","Portable local knowledge","synthetic test")
                add(con,"Fixture","Portable updated knowledge","synthetic test")
                assert len(search(con,"portable knowledge")) == 1
                assert search(con,"updated")
                assert not search(con,"absent")
                assert path.stat().st_mode & 0o077 == 0
            with connect(path) as con:
                assert search(con,"updated")
            print("PASS: import, deduplication, retrieval, persistence, private file mode")
        return
    with connect(args.db) as con:
        if args.cmd == "add":
            if not args.file.is_file() or args.file.stat().st_size > 2*1024*1024:
                p.error("Select a UTF-8 text file at most 2 MiB")
            add(con,args.title,args.file.read_text(encoding="utf-8"),args.source)
            print("Saved explicitly selected note locally")
        elif args.cmd == "search":
            for title,body,source in search(con,args.query):
                print(title + " [" + source + "]")
                print(body[:1200])
        elif args.cmd == "list":
            for title,source in con.execute("SELECT title,source FROM notes ORDER BY id"):
                print(title + " [" + source + "]")

if __name__ == "__main__":
    main()
