#!/usr/bin/env python3
"""Read-only, offline Google Keep Takeout audit. Reports counts, never note text."""
import argparse
import collections
import datetime
import hashlib
import json
import pathlib
import tempfile
import zipfile

MAX_MEMBER = 16 * 1024 * 1024
MAX_JSON_TOTAL = 128 * 1024 * 1024
MAX_MEMBERS = 50000


def audit(paths):
    groups = collections.defaultdict(set)
    deleted = set()
    records = 0
    skipped = 0
    total = 0
    archives = []
    for path in paths:
        count = 0
        with zipfile.ZipFile(path) as z:
            members = z.infolist()
            if len(members) > MAX_MEMBERS:
                raise ValueError("Archive member limit exceeded")
            for member in members:
                if member.is_dir() or not member.filename.lower().endswith(".json"):
                    continue
                total += member.file_size
                if member.file_size > MAX_MEMBER or total > MAX_JSON_TOTAL:
                    raise ValueError("JSON size limit exceeded")
                try:
                    obj = json.loads(z.read(member))
                except (ValueError, UnicodeError):
                    skipped += 1
                    continue
                if not isinstance(obj, dict):
                    skipped += 1
                    continue
                ts = obj.get("createdTimestampUsec")
                if type(ts) is not int or ts <= 0 or ts > 253402300799000000:
                    skipped += 1
                    continue
                if not any(k in obj for k in ("textContent", "listContent", "title")):
                    skipped += 1
                    continue
                # Timestamp grouping is a heuristic; preserve all source files.
                # Compare actual text/list/title, not filename or formatting.
                content = [obj.get(k) for k in ("title", "textContent", "listContent")]
                digest = hashlib.sha256(json.dumps(content, sort_keys=True,
                    ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
                groups[ts].add(digest)
                if obj.get("isTrashed") is True:
                    deleted.add(ts)
                records += 1
                count += 1
            archives.append({"archive": pathlib.Path(path).name, "note_records": count})
    def day(ts):
        return datetime.datetime.fromtimestamp(ts / 1000000,
            datetime.timezone.utc).date().isoformat()
    return {"archives": archives, "note_records": records,
            "distinct_creation_timestamps": len(groups),
            "repeated_records_by_timestamp_and_content": records - sum(map(len, groups.values())),
            "timestamps_with_multiple_content_versions": sum(len(v) > 1 for v in groups.values()),
            "timestamps_ever_marked_trashed": len(deleted),
            "earliest_utc_date": day(min(groups)) if groups else None,
            "latest_utc_date": day(max(groups)) if groups else None,
            "non_note_or_invalid_json": skipped,
            "identity_method": "creation timestamp heuristic; not proof of note identity",
            "source_files_modified": False}


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "fixture.zip"
        ts = 1609459200000000
        with zipfile.ZipFile(p, "w") as z:
            for name, body, trashed in (("a", "one", False), ("b", "one", True),
                                       ("c", "two", False)):
                z.writestr(name + ".json", json.dumps({"createdTimestampUsec": ts,
                    "title": "fixture", "textContent": body, "isTrashed": trashed}))
            z.writestr("unrelated.json", "{}")
            z.writestr("index.html", "fixture")
        result = audit([p])
        assert result["note_records"] == 3
        assert result["distinct_creation_timestamps"] == 1
        assert result["repeated_records_by_timestamp_and_content"] == 1
        assert result["timestamps_with_multiple_content_versions"] == 1
        assert result["timestamps_ever_marked_trashed"] == 1
        assert result["non_note_or_invalid_json"] == 1
    print("Archive audit self-test passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="*", type=pathlib.Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.archives:
        print(json.dumps(audit(args.archives), indent=2))
    else:
        parser.error("Specify ZIP archives or --self-test")
