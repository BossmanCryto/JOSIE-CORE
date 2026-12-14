#!/usr/bin/env python3
"""Conservative, repeatable VS Code workspace repair. No global settings or credentials."""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SETTINGS = {
    "workbench.colorTheme": "Dark Modern",
    "workbench.reduceMotion": "on",
    "workbench.startupEditor": "none",
    "workbench.editor.enablePreview": False,
    "editor.fontSize": 15,
    "editor.lineHeight": 23,
    "editor.minimap.enabled": False,
    "editor.wordWrap": "on",
    "editor.smoothScrolling": False,
    "editor.stickyScroll.enabled": False,
    "editor.cursorSmoothCaretAnimation": "off",
    "editor.cursorBlinking": "solid",
    "editor.bracketPairColorization.enabled": True,
    "editor.guides.bracketPairs": True,
    "editor.inlineSuggest.enabled": True,
    "editor.renderWhitespace": "selection",
    "breadcrumbs.enabled": True,
    "explorer.compactFolders": True,
    "explorer.fileNesting.enabled": True,
    "explorer.fileNesting.expand": False,
    "terminal.integrated.fontSize": 15,
    "terminal.integrated.lineHeight": 1.15,
    "terminal.integrated.scrollback": 8000,
    "terminal.integrated.enablePersistentSessions": True,
    "terminal.integrated.shellIntegration.enabled": True,
    "terminal.integrated.stickyScroll.enabled": False,
    "terminal.integrated.gpuAcceleration": "auto",
    "git.confirmSync": True,
    "git.enableSmartCommit": False,
    "diffEditor.renderSideBySide": False,
    "files.watcherExclude": {
        "**/node_modules/**": True,
        "**/.venv/**": True,
        "**/__pycache__/**": True,
        "**/.git/objects/**": True
    },
    "search.exclude": {
        "**/node_modules": True, "**/.venv": True,
        "**/__pycache__": True
    }
}
BROWSER_SETTINGS = {"accessibility.accessibleView.closeOnKeyPress": True}
OBSOLETE = ("accessibility.hideAccessibleView",)
TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|//[^\r\n]*|/\*[\s\S]*?\*/')
COMMA = re.compile(r'"(?:\\.|[^"\\])*"|,(?=\s*[}\]])')

def jsonc(raw):
    raw = raw.decode("utf-8-sig")
    raw = TOKEN.sub(lambda m: m[0] if m[0].startswith('"') else " ", raw)
    raw = COMMA.sub(lambda m: m[0] if m[0].startswith('"') else "", raw)
    def unique(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise ValueError("Duplicate JSON key: " + k)
            out[k] = v
        return out
    out = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(out, dict):
        raise ValueError("Expected a JSON object")
    return out

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def encode(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()

def safe_path(root):
    path = root / ".vscode" / "settings.json"
    if path.parent.is_symlink() or path.is_symlink():
        raise ValueError("Refusing to write through symbolic links")
    return path

def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o600
    fd, tmp = tempfile.mkstemp(prefix=".josie-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            os.fchmod(f.fileno(), mode)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def apply(root, store):
    path = safe_path(root)
    original = path.read_bytes() if path.exists() else None
    obj = jsonc(original) if original is not None else {}
    old = json.loads(json.dumps(obj))
    for k in OBSOLETE:
        obj.pop(k, None)
    for k, v in SETTINGS.items():
        obj[k] = {**obj[k], **v} if isinstance(v, dict) and isinstance(obj.get(k), dict) else v
    if old == obj and original is not None:
        print("UNCHANGED:", path)
        return None
    new = encode(obj)
    assert jsonc(new) == obj
    store.mkdir(mode=0o700, parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix="vscode-", dir=store))
    if original is not None:
        (backup / "original.jsonc").write_bytes(original)
    manifest = {"root": str(root), "existed": original is not None,
                "original_sha": digest(original) if original is not None else None,
                "applied_sha": digest(new)}
    (backup / "manifest.json").write_bytes(encode(manifest))
    if (path.read_bytes() if path.exists() else None) != original:
        raise ValueError("Settings changed concurrently. No overwrite performed.")
    atomic(path, new)
    assert path.read_bytes() == new
    print("VERIFIED workspace settings:", path)
    print("BACKUP:", backup)
    return backup

def restore(root, backup):
    path = safe_path(root)
    m = json.loads((backup / "manifest.json").read_text())
    if str(root) != m["root"]:
        raise ValueError("Backup belongs to a different workspace")
    if not path.exists() or digest(path.read_bytes()) != m["applied_sha"]:
        raise ValueError("Settings changed after apply; refusing to overwrite your edits")
    if m["existed"]:
        original = (backup / "original.jsonc").read_bytes()
        if digest(original) != m["original_sha"]:
            raise ValueError("Backup integrity failed")
        atomic(path, original)
    else:
        path.unlink()
    print("RESTORED:", path)

def self_test():
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        root = base / "project"
        root.mkdir()
        path = safe_path(root)
        original = b'{// comment\n"custom": "https://example.com", "files.watcherExclude": {"custom": true}, "accessibility.hideAccessibleView": true, "editor.accessibilitySupport": "auto",}'
        atomic(path, original)
        backup = apply(root, base / "backups")
        obj = jsonc(path.read_bytes())
        assert obj["custom"] == "https://example.com"
        assert obj["files.watcherExclude"]["custom"] is True
        assert obj["editor.accessibilitySupport"] == "auto"
        assert "accessibility.hideAccessibleView" not in obj
        assert apply(root, base / "backups") is None
        restore(root, backup)
        assert path.read_bytes() == original
        backup = apply(root, base / "backups")
        path.write_bytes(b'{"edited":true}')
        try:
            restore(root, backup)
        except ValueError:
            assert path.read_bytes() == b'{"edited":true}'
        else:
            raise AssertionError("Restore should reject newer edits")
        path.write_bytes(b'{invalid')
        try:
            apply(root, base / "backups")
        except ValueError:
            assert path.read_bytes() == b'{invalid'
        else:
            raise AssertionError("Invalid settings must not be replaced")
        path.unlink()
        backup = apply(root, base / "backups")
        restore(root, backup)
        assert not path.exists()
        path.symlink_to(base / "outside")
        try:
            apply(root, base / "backups")
        except ValueError:
            pass
        else:
            raise AssertionError("Symbolic link must be rejected")
    print("SELF-TEST PASS: JSONC, merge, idempotence, rollback, edited-file protection, invalid JSON, new file, symlink")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--workspace", type=Path)
    p.add_argument("--restore", type=Path)
    a = p.parse_args()
    if a.self_test:
        self_test()
        return
    root = a.workspace.resolve() if a.workspace else Path(subprocess.check_output(
        ["git", "rev-parse", "--show-toplevel"], text=True).strip()).resolve()
    if not root.is_dir() or not (root / ".git").exists():
        p.error("Select an existing Git workspace")
    if a.restore:
        restore(root, a.restore.resolve())
        return
    store = Path.home() / ".josie" / "vscode-backups"
    backup = apply(root, store)
    if backup:
        print("ROLLBACK: python3 scripts/vscode-recovery.py --workspace", repr(str(root)), "--restore", repr(str(backup)))
    print("TOOL AUDIT:")
    for t in ("git", "gh", "python3", "node", "npm", "java", "javac", "docker", "code", "curl", "jq", "ssh"):
        print(t, shutil.which(t) or "MISSING (not installed by this script)")
    print("BROWSER USER SETTINGS (apply in Preferences: Open User Settings (JSON)):")
    print(json.dumps(BROWSER_SETTINGS, indent=2))
    print("Reload VS Code. Use Esc to close Accessible View; inspect its shortcut in Keyboard Shortcuts.")
    print("Workspace settings verified on disk; browser UI not verified.")

if __name__ == "__main__":
    main()
