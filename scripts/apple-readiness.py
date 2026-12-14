#!/usr/bin/env python3
"""Read-only Apple app and USB readiness checks; does not install, pair or sign."""
import argparse
import json
import pathlib
import platform
import plistlib
import shutil
import subprocess
import tempfile
import zipfile

MAX_PLIST = 2 * 1024 * 1024

def inspect_ipa(path):
    with zipfile.ZipFile(path) as z:
        entries = z.infolist()
        names = [e.filename for e in entries]
        if len(names) != len(set(names)):
            raise ValueError("Duplicate archive paths")
        for name in names:
            p = pathlib.PurePosixPath(name)
            if p.is_absolute() or ".." in p.parts or "\\" in name:
                raise ValueError("Unsafe archive path")
        candidates = [n for n in names if len(n.split("/")) == 3
                      and n.startswith("Payload/")
                      and n.split("/")[1].endswith(".app")
                      and n.endswith("/Info.plist")]
        if len(candidates) != 1:
            raise ValueError("Expected exactly one top-level application Info.plist")
        info = z.getinfo(candidates[0])
        if info.file_size > MAX_PLIST:
            raise ValueError("Info.plist exceeds inspection limit")
        with z.open(info) as f:
            raw = f.read(MAX_PLIST + 1)
        if len(raw) > MAX_PLIST:
            raise ValueError("Info.plist exceeds inspection limit")
        p = plistlib.loads(raw)
        if not isinstance(p, dict) or not isinstance(p.get("CFBundleIdentifier"), str):
            raise ValueError("Missing or invalid bundle identifier")
        app = candidates[0].rsplit("/", 1)[0]
        executable = p.get("CFBundleExecutable")
        return {
            "bundle_id": p["CFBundleIdentifier"],
            "version": p.get("CFBundleShortVersionString"),
            "build": p.get("CFBundleVersion"),
            "minimum_os": p.get("MinimumOSVersion"),
            "device_families": p.get("UIDeviceFamily"),
            "platforms": p.get("CFBundleSupportedPlatforms"),
            "executable_present": isinstance(executable, str) and "/" not in executable and app + "/" + executable in names,
            "signature_files_present": app + "/_CodeSignature/CodeResources" in names,
            "embedded_profile_present": app + "/embedded.mobileprovision" in names,
            "signature_validity": "not verified",
            "installability": "not verified"
        }

def command_count(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=8)
        return len([line for line in p.stdout.splitlines() if line.strip()]) if p.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None

def readiness():
    osname = platform.system()
    tools = {t: bool(shutil.which(t)) for t in ("lsusb", "usbmuxd", "idevice_id", "ideviceinfo", "ideviceinstaller", "xcodebuild", "xcrun")}
    apple_usb = None
    if osname == "Linux":
        bus = pathlib.Path("/sys/bus/usb/devices")
        if bus.is_dir():
            apple_usb = 0
            for f in bus.glob("*/idVendor"):
                try:
                    apple_usb += int(f.read_text().strip().lower() == "05ac")
                except OSError:
                    pass
    count = command_count(["idevice_id", "-l"]) if tools["idevice_id"] else None
    root = pathlib.Path(__file__).resolve().parent.parent
    projects = sorted(str(p.relative_to(root)) for p in root.rglob("*.xcodeproj") if ".git" not in p.parts)
    return {"host": osname, "architecture": platform.machine(), "tools": tools,
            "linux_usb_device_directory": pathlib.Path("/dev/bus/usb").is_dir() if osname == "Linux" else None,
            "apple_usb_vendor_count": apple_usb, "visible_apple_device_count": count,
            "xcode_projects": projects,
            "device_trust_signing_and_installation": "not tested; require authorized device and valid signing"}

def self_test():
    with tempfile.TemporaryDirectory() as td:
        path = pathlib.Path(td) / "fixture.ipa"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("Payload/Test.app/Info.plist", plistlib.dumps({"CFBundleIdentifier": "org.example.test", "CFBundleExecutable": "Test"}))
            z.writestr("Payload/Test.app/Test", b"fixture")
        result = inspect_ipa(path)
        assert result["bundle_id"] == "org.example.test"
        assert result["executable_present"] and result["signature_validity"] == "not verified"
        with zipfile.ZipFile(path, "a") as z:
            z.writestr("../unsafe", b"fixture")
        try:
            inspect_ipa(path)
        except ValueError:
            pass
        else:
            raise AssertionError("Unsafe path not rejected")
    print("IPA metadata fixture and unsafe-path checks PASS")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ipa", nargs="?", type=pathlib.Path)
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        self_test()
        return
    try:
        print(json.dumps(inspect_ipa(a.ipa) if a.ipa else readiness(), indent=2, default=str))
    except (OSError, ValueError, zipfile.BadZipFile, plistlib.InvalidFileException) as e:
        p.exit(2, f"Inspection failed: {e}\n")

if __name__ == "__main__":
    main()
