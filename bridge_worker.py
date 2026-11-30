import os
import hmac
from flask import Flask, request, abort
import google.generativeai as genai

app = Flask(__name__)
MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-pro")
AUTH_TOKEN = os.environ.get("BRIDGE_TOKEN", "")


def get_secret(secret_id):
    from google.cloud import secretmanager
    client = secretmanager.SecretManagerServiceClient()
    project_id = os.environ["PROJECT_ID"]
    name = f"projects/{project_id}/secrets/{secret_id}/versions/latest"
    return client.access_secret_version(request={"name": name}).payload.data.decode("UTF-8")


def api_key():
    return os.environ.get("GEMINI_API_KEY") or get_secret("josie-engine-key")


@app.route("/generate", methods=["POST"])
def generate_worker():
    supplied = request.headers.get("X-Bridge-Token", "")
    if not AUTH_TOKEN or not hmac.compare_digest(supplied, AUTH_TOKEN):
        abort(401)
    prompt = (request.get_json(silent=True) or {}).get("prompt")
    if not prompt:
        abort(400)
    genai.configure(api_key=api_key())
    response = genai.GenerativeModel(MODEL).generate_content(
        f"Output ONLY bash code for: {prompt}")
    # Returned for human review only. Never auto-execute this output.
    return {"status": "ready", "action": response.text}


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 8080)))
