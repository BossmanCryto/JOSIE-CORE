#!/usr/bin/env python3
"""Inventory or compare authorized GitHub repositories without changing them."""
import argparse
import concurrent.futures
import json
import re
import subprocess
from urllib.parse import quote

def gh(*args):
    p = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=30)
    if p.returncode:
        raise RuntimeError("GitHub request failed; check authorization")
    return json.loads(p.stdout)

def tree(name, ref):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", name):
        raise ValueError("Use owner/repository")
    d = gh("api", f"repos/{name}/git/trees/{quote(ref, safe='')}?recursive=1")
    if d.get("truncated"):
        raise RuntimeError("Incomplete tree; cannot compare reliably")
    return {x["path"]: x["sha"] for x in d["tree"] if x["type"] == "blob"}

def summarize(repo):
    name = repo["nameWithOwner"]
    ref = (repo.get("defaultBranchRef") or {}).get("name")
    row = {"repository": name, "branch": ref, "fork": repo.get("isFork"),
           "archived": repo.get("isArchived"), "private": repo.get("isPrivate")}
    if not ref:
        return {**row, "status": "empty_or_no_default_branch"}
    try:
        files = tree(name, ref)
        return {**row, "status": "indexed", "tracked_files": len(files),
                "python": sum(p.endswith(".py") for p in files),
                "swift": sum(p.endswith(".swift") for p in files),
                "shell": sum(p.endswith(".sh") for p in files),
                "web": sum(p.endswith((".js", ".ts", ".tsx", ".jsx")) for p in files),
                "workflows": sum(p.startswith(".github/workflows/") for p in files),
                "xcodegen": "project.yml" in files,
                "xcode": any(p.endswith(".xcodeproj/project.pbxproj") for p in files)}
    except (RuntimeError, ValueError, KeyError, OSError, subprocess.TimeoutExpired):
        return {**row, "status": "unavailable_or_incomplete"}

def compare(a, b):
    shared = set(a) & set(b)
    same = sorted(p for p in shared if a[p] == b[p])
    different = sorted(p for p in shared if a[p] != b[p])
    only_a, only_b = sorted(set(a) - set(b)), sorted(set(b) - set(a))
    union = len(set(a) | set(b))
    return {"files_a": len(a), "files_b": len(b), "identical": len(same),
            "identical_percent_of_union": round(100 * len(same) / union, 2) if union else None,
            "different": different, "only_a": only_a, "only_b": only_b,
            "action": "Review differing and unique files; do not delete or overwrite automatically."}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    inv = sub.add_parser("inventory")
    inv.add_argument("owner")
    cmp = sub.add_parser("compare")
    cmp.add_argument("repo_a")
    cmp.add_argument("repo_b")
    cmp.add_argument("--ref-a", default="main")
    cmp.add_argument("--ref-b", default="main")
    sub.add_parser("self-test")
    args = p.parse_args()
    if args.mode == "self-test":
        result = compare({"same":"1","diff":"2","a":"3"},{"same":"1","diff":"4","b":"5"})
        assert result["identical"] == 1 and result["different"] == ["diff"]
        assert result["only_a"] == ["a"] and result["only_b"] == ["b"]
        assert result["identical_percent_of_union"] == 25.0
        print("Portfolio comparison: PASS")
        return
    try:
        if args.mode == "inventory":
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", args.owner):
                p.error("Invalid owner")
            repos = gh("repo", "list", args.owner, "--limit", "1000", "--json",
                       "nameWithOwner,defaultBranchRef,isFork,isArchived,isPrivate")
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
                result = list(pool.map(summarize, repos))
            print(json.dumps({"visible_count": len(repos), "limit":1000,
                              "scope":"Repositories visible to the current GitHub CLI credentials",
                              "repositories":sorted(result,key=lambda x:x["repository"].lower())},indent=2))
        else:
            print(json.dumps(compare(tree(args.repo_a,args.ref_a),
                                     tree(args.repo_b,args.ref_b)),indent=2))
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as e:
        p.exit(2, f"Portfolio check failed: {e}\n")

if __name__ == "__main__":
    main()
