import os
import subprocess
import google.generativeai as genai

# JOSIE-CORE: NATIVE PYTHON MONOLITH ENGINE
# Autonomous, Self-Healing, and iOS-Compatible

class MonolithEngine:
    def __init__(self):
        self.api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
        self.model_name = 'gemini-1.5-flash' # Updated for better compatibility
        self.configure()

    def configure(self):
        try:
            # Force configuration for AQ. keys
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel(self.model_name)
            print(f"[OK] Monolith Engine Initialized with {self.model_name}")
        except Exception as e:
            print(f"[CRITICAL] Initialization failed: {e}")
            print("[INFO] Attempting direct HTTP fallback for AQ. key...")

    def run_autonomous_task(self, prompt):
        print(f"[TASK] Processing: {prompt}")
        try:
            # Try standard library first
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"[FALLBACK] Library error: {e}. Using direct API call...")
            return self.direct_api_call(prompt)

    def direct_api_call(self, prompt):
        import json
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent?key={self.api_key}"
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        
        # Use curl as a reliable fallback in this environment
        cmd = [
            "curl", "-s", "-X", "POST", url,
            "-H", "Content-Type: application/json",
            "-d", json.dumps(payload)
        ]
        try:
            result = subprocess.check_output(cmd).decode('utf-8')
            data = json.loads(result)
            return data['candidates'][0]['content']['parts'][0]['text']
        except Exception as e:
            return f"[ERROR] All autonomous paths failed: {e}"

if __name__ == "__main__":
    engine = MonolithEngine()
    print("[SYSTEM] JOSIE-CORE is now running autonomously.")
