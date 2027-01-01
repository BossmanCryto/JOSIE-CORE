#!/usr/bin/env python3
"""Bounded native system interface. No privileged operations or arbitrary RPC."""
import argparse
import platform
import shutil
import subprocess
import sys

SERVICE = "org.freedesktop.Notifications"
OBJECT = "/org/freedesktop/Notifications"

def notification_args(action):
    base = ["busctl", "--user", "--timeout=5s", "call", SERVICE, OBJECT, SERVICE]
    if action == "info":
        return base + ["GetServerInformation"]
    if action == "notify":
        return base + ["Notify", "susssasa{sv}i", "Josie", "0", "", "Josie system test",
                       "Native D-Bus connection verified.", "0", "0", "5000"]
    raise ValueError("Unknown action")

def native(action):
    if platform.system() != "Linux" or not shutil.which("busctl"):
        print("Linux user D-Bus unavailable; no action taken.")
        return 2
    try:
        result = subprocess.run(notification_args(action), capture_output=True, text=True, timeout=8)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print("D-Bus unavailable:", exc, file=sys.stderr)
        return 2
    if result.returncode:
        print("D-Bus request failed:", result.stderr.strip(), file=sys.stderr)
        return 2
    print(result.stdout.strip())
    print("PASS: native D-Bus", action)
    return 0

def inventory():
    print("Host:", platform.system(), platform.machine())
    for family, names in (("Linux", ("busctl", "gdbus", "xprop")),
                          ("Android", ("adb",)),
                          ("Apple", ("idevice_id", "xcodebuild", "swift"))):
        for name in names:
            print(f"{family} / {name}: {'available' if shutil.which(name) else 'missing'}")
    print("Mobile authorization and device connection: not verified")
    print("No pairing, elevation, network listener or device changes.")

def self_test():
    assert notification_args("info")[-1] == "GetServerInformation"
    assert notification_args("notify")[7:9] == ["Notify","susssasa{sv}i"]
    try:
        notification_args("arbitrary")
    except ValueError:
        pass
    else:
        raise AssertionError("Unexpected RPC permitted")
    print("PASS: fixed native RPC methods and restricted action selection")
    return 0

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["status", "info", "notify", "self-test"], default="status", nargs="?")
    a=p.parse_args()
    if a.action=="self-test": return self_test()
    if a.action=="status":
        inventory()
        return 0
    return native(a.action)

if __name__=="__main__":
    sys.exit(main())
