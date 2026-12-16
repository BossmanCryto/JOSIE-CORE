#!/usr/bin/env python3
"""Report ecosystem repository health via the authenticated GitHub CLI."""
import json
import os
import subprocess
import sys
from pathlib import Path

def gh(*args):
    result = subprocess.run(
        ["gh", *args], capture_output=True, text=True, timeout=25
    )
    if result.returncode:
        raise RuntimeError("GitHub CLI request failed; check authentication and access")
    return json.loads(result.stdout)

def main():
    manifest = json.loads(Path(__file__).with_name("repositories.json").read_text())
    owner = manifest["owner"]
    report = []
    for entry in manifest["repositories"]:
        repo = f"{owner}/{entry['name']}"
        row = {"repository": repo, "role": entry["role"]}
        try:
            meta = gh("repo", "view", repo, "--json",
                      "defaultBranchRef,viewerPermission,isArchived")
            row.update(branch=(meta.get("defaultBranchRef") or {}).get("name") or None,
                       permission=meta["viewerPermission"], archived=meta["isArchived"])
            url = f"https://github.com/{repo}.git"
            remote = subprocess.run(["git", "ls-remote", "--symref", url, "HEAD"],
                                    capture_output=True, text=True, timeout=30,
                                    env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
            row["https_git"] = ("failed" if remote.returncode else
                                "ok" if remote.stdout.strip() else "empty_or_no_head")
            if row["branch"]:
                runs = gh("run", "list", "-R", repo, "--branch", row["branch"],
                          "--limit", "1", "--json", "status,conclusion,url")
                row["latest_default_branch_run"] = runs[0] if runs else None
            else:
                row["latest_default_branch_run"] = None
        except (RuntimeError, OSError, subprocess.TimeoutExpired, ValueError, KeyError) as exc:
            row["error"] = type(exc).__name__
        report.append(row)
    print(json.dumps(report, indent=2))
    return int(any("error" in row or row.get("archived") or row.get("https_git") == "failed" for row in report))

if __name__ == "__main__":
    sys.exit(main())
