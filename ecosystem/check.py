#!/usr/bin/env python3
"""Report ecosystem repository health via the authenticated GitHub CLI."""
import argparse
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-count", type=int, help="Known account-wide count from an independently authorized inventory")
    args = parser.parse_args()
    manifest = json.loads(Path(__file__).with_name("repositories.json").read_text())
    owner = manifest["owner"]
    report = []
    entries = {entry["name"]: entry for entry in manifest["repositories"]}
    try:
        visible = gh("repo", "list", owner, "--limit", "1000", "--json", "name")
    except (RuntimeError, OSError, subprocess.TimeoutExpired, ValueError):
        print(json.dumps({"scope": {"status": "discovery_failed"}, "repositories": []}, indent=2))
        return 2
    discovered = {entry["name"] for entry in visible}
    known = set(entries)
    for name in discovered - known:
        entries[name] = {"name": name, "role": "discovered by current credentials"}
    missing = known - discovered
    incomplete = bool(missing) or (args.expected_count is not None and len(discovered) != args.expected_count)
    scope = {"manifest_count": len(known), "credential_visible_count": len(discovered),
             "expected_account_count": args.expected_count,
             "manifest_missing_from_discovery": len(missing),
             "additional_visible_count": len(discovered - known),
             "status": "incomplete" if incomplete else
                       "count_matches" if args.expected_count is not None else "credential_scope_only"}
    for entry in sorted(entries.values(), key=lambda item: item["name"].casefold()):
        repo = f"{owner}/{entry['name']}"
        row = {"repository": repo, "role": entry["role"]}
        try:
            meta = gh("repo", "view", repo, "--json",
                      "defaultBranchRef,viewerPermission,isArchived")
            row.update(branch=(meta.get("defaultBranchRef") or {}).get("name") or None,
                       permission=meta["viewerPermission"], archived=meta["isArchived"])
            url = f"https://github.com/{repo}.git"
            remote = subprocess.run(["git", "-c", "credential.helper=", "-c",
                                     "credential.https://github.com.helper=!gh auth git-credential",
                                     "ls-remote", "--symref", url, "HEAD"],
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
    # The report may contain private repository names. Keep it local.
    print(json.dumps({"scope": scope, "repositories": report}, indent=2))
    if incomplete:
        return 2
    return int(any("error" in row or row.get("archived") or row.get("https_git") == "failed" for row in report))

if __name__ == "__main__":
    sys.exit(main())
