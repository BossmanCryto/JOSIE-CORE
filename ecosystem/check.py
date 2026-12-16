#!/usr/bin/env python3
"""Report ecosystem repository health via the authenticated GitHub CLI."""
import json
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
            row.update(branch=meta["defaultBranchRef"]["name"],
                       permission=meta["viewerPermission"], archived=meta["isArchived"])
            runs = gh("run", "list", "-R", repo, "--branch", row["branch"],
                      "--limit", "1", "--json", "status,conclusion,url")
            row["latest_default_branch_run"] = runs[0] if runs else None
        except (RuntimeError, OSError, subprocess.TimeoutExpired, ValueError, KeyError) as exc:
            row["error"] = type(exc).__name__
        report.append(row)
    print(json.dumps(report, indent=2))
    return int(any("error" in row or row.get("archived") for row in report))

if __name__ == "__main__":
    sys.exit(main())
