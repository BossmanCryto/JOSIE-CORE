import os
import subprocess
from flask import Flask, abort, request

from bridge_security import is_allowed_target, parse_port, token_matches

app = Flask(__name__)
BRIDGE_TOKEN = os.environ.get("BRIDGE_TOKEN", "")
TARGET_IP = os.environ.get("TARGET_IP", "100.66.159.200")

@app.route('/handshake')
def handshake():
    supplied_token = request.headers.get("X-Bridge-Token", "")
    if not token_matches(BRIDGE_TOKEN, supplied_token):
        abort(401)

    port = parse_port(request.args.get("port", ""))
    if port is None:
        abort(400, description="port must be an integer from 1 to 65535")
    if not is_allowed_target(TARGET_IP):
        abort(403, description="target must be a private or Tailscale IPv4 address")

    serial = f"{TARGET_IP}:{port}"
    try:
        connection = subprocess.run(
            ["adb", "connect", serial],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except FileNotFoundError:
        abort(503, description="adb is unavailable")
    except subprocess.TimeoutExpired:
        abort(504, description="adb connection timed out")
    except subprocess.CalledProcessError:
        abort(502, description="adb connection failed")

    connection_output = f"{connection.stdout}\n{connection.stderr}".lower()
    if "connected to" not in connection_output and "already connected to" not in connection_output:
        abort(502, description="adb did not confirm the connection")

    try:
        subprocess.run(
            ["adb", "-s", serial, "shell", "wm", "density", "411"],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except subprocess.TimeoutExpired:
        abort(504, description="device command timed out")
    except subprocess.CalledProcessError:
        abort(502, description="device command failed")

    return f"JOSIE-CORE linked to {TARGET_IP}:{port}", 200

if __name__ == '__main__':
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))
