import os
import requests
import subprocess
import time

# Josie's internal scouting logic
BRIDGE_URL = "http://127.0.0.1:5000/handshake"

def scout_for_port():
    print("[+] JOSIE-CORE: Initiating Ghost Scan...")
    # Using local mDNS to find the random Wireless Debugging port
    try:
        result = subprocess.check_output(["adb", "mdns", "services"]).decode()
    except (subprocess.SubprocessError, OSError):
        return None
    for line in result.splitlines():
        if "adb-tls-connect" not in line:
            continue
        port = line.split()[-1].rsplit(":", 1)[-1]
        if port.isdigit():
            return port
    return None

def notify_bridge(port):
    token = os.environ.get("BRIDGE_TOKEN", "")
    if not token:
        print("[-] Bridge token missing; set BRIDGE_TOKEN in the environment.")
        return
    try:
        response = requests.get(
            BRIDGE_URL,
            params={"port": port},
            headers={"X-Bridge-Token": token},
            timeout=5,
        )
        response.raise_for_status()
        print(f"[!] Josie Response: {response.text}")
    except requests.RequestException as error:
        print(f"[-] Bridge Communication Error: {type(error).__name__}")

if __name__ == "__main__":
    if not os.environ.get("BRIDGE_TOKEN"):
        raise SystemExit("Set BRIDGE_TOKEN before starting the bridge scout.")
    while True:
        discovered_port = scout_for_port()
        if discovered_port:
            notify_bridge(discovered_port)
        time.sleep(60) # Scan every minute
