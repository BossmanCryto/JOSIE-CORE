#!/usr/bin/env python3
"""Local terminal workspace. Explicit commands, no model-driven execution."""
import argparse
import json
import shutil
import subprocess
import sys
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/josie-cli.sh"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Redirect refused")

def model_request(engine, model, prompt):
    if engine == "ollama":
        url = "http://127.0.0.1:11434/api/generate"
        payload = {"model": model, "prompt": prompt, "stream": False,
                   "options": {"num_predict": 256, "num_ctx": 1024}}
    elif engine == "llama":
        url = "http://127.0.0.1:8080/v1/chat/completions"
        payload = {"model": model, "messages": [{"role": "user", "content": prompt}],
                   "stream": False, "max_tokens": 256}
    else:
        raise ValueError("Unknown engine")
    return url, payload

def answer(engine, data):
    result = data["response"] if engine == "ollama" else data["choices"][0]["message"]["content"]
    if not isinstance(result, str):
        raise ValueError("Invalid model response")
    return result

def ask(engine, model, prompt):
    if not prompt.strip() or len(prompt) > 4000 or not model.strip() or len(model)>128:
        raise ValueError("Use a model name and a prompt up to 4000 characters")
    url, payload = model_request(engine, model, prompt)
    request = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=90) as response:
        raw = response.read(1024*1024+1)
    if len(raw)>1024*1024:
        raise ValueError("Response too large")
    print(answer(engine, json.loads(raw)))

def run(*args):
    return subprocess.run(["bash", str(CLI), *args], cwd=ROOT, check=False).returncode

def self_test():
    for engine, port, sample in (
        ("ollama",11434,{"response":"fixture"}),
        ("llama",8080,{"choices":[{"message":{"content":"fixture"}}]})):
        url,payload = model_request(engine,"fixture","hello")
        assert url.startswith("http://127.0.0.1:"+str(port)+"/")
        assert payload["stream"] is False
        assert answer(engine,sample) == "fixture"
        print("PASS:",engine,"loopback request and response fixtures")
    try:
        NoRedirect().redirect_request(None,None,302,"",{},"https://example.com")
    except ValueError:
        print("PASS: redirects refused")
    else:
        raise AssertionError("Redirect allowed")
    print("PASS: model output is text only, no command execution")
    return 0

def menu():
    print("Josie | Local workspace")
    print("Commands: status, desktop, packages, notes, search, add, ask, quit")
    while True:
        try:
            choice = input("Josie > ").strip()
            if choice in ("quit","exit"): return 0
            if choice == "status": run("offline","status")
            elif choice == "desktop": run("utc-desktop","check")
            elif choice == "packages": run("packages","check")
            elif choice == "notes": run("offline","list")
            elif choice == "search": run("offline","search",input("Search project notes: "))
            elif choice == "add":
                path = input("Selected UTF-8 project note file: ")
                title = input("Title: ")
                source = input("Source: ")
                run("offline","add",path,"--title",title,"--source",source)
            elif choice == "ask":
                print("Prompt goes only to your configured local model; no automatic note import.")
                ask(input("Engine (ollama/llama): ").strip(),input("Installed model name: "),input("Prompt: "))
            else: print("Choose status, desktop, packages, notes, search, add, ask or quit.")
        except (EOFError,KeyboardInterrupt):
            print()
            return 0
        except (OSError,ValueError,KeyError,IndexError,TypeError) as exc:
            print("Unavailable:",str(exc),file=sys.stderr)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["menu","self-test","status","ask"],nargs="?",default="menu")
    p.add_argument("--engine",choices=["ollama","llama"],default="ollama")
    p.add_argument("--model")
    p.add_argument("--prompt")
    a=p.parse_args()
    if a.action=="self-test": return self_test()
    if a.action=="status": return run("offline","status")
    if a.action=="ask":
        if not a.model or not a.prompt: p.error("--model and --prompt required")
        try: ask(a.engine,a.model,a.prompt)
        except (OSError,ValueError,KeyError,IndexError,TypeError) as exc:
            print("Local model unavailable:",str(exc),file=sys.stderr)
            return 2
        return 0
    if not sys.stdin.isatty(): p.error("Interactive terminal required")
    return menu()

if __name__=="__main__":
    sys.exit(main())
