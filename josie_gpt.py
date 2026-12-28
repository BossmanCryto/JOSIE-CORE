#!/usr/bin/env python3
"""Read tasks on stdin, one per line. Print proposals only. No web server."""
import fcntl
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def generate(model, prompt):
    instruction = "Propose Bash code for human review. Do not use tools. Task: " + prompt
    with tempfile.TemporaryDirectory() as directory:
        result = subprocess.run(
            ["codex", "exec", "--disable", "shell_tool", "--disable", "unified_exec", "--disable", "apps", "--ignore-user-config", "--skip-git-repo-check",
             "--ephemeral", "--sandbox", "read-only", "-m", model, "-"],
            input=instruction, text=True, capture_output=True, cwd=directory,
            timeout=90, check=True,
            env={k: os.environ[k] for k in ("HOME", "PATH", "CODEX_HOME", "LANG") if k in os.environ},
        )
        return result.stdout.strip()


def rotate(prompt, models, state):
    state.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with state.open("a+") as cursor:
        fcntl.flock(cursor, fcntl.LOCK_EX)
        cursor.seek(0)
        value = cursor.read().strip()
        start = int(value) % len(models) if len(value) <= 20 and value.isdecimal() else 0
        cursor.seek(0)
        cursor.truncate()
        cursor.write(str((start + 1) % len(models)))
    for model in models[start:] + models[:start]:
        try:
            result = generate(model, prompt)
            if result:
                return model, result
        except (subprocess.SubprocessError, OSError) as error:
            print(model, type(error).__name__, file=sys.stderr)
    raise RuntimeError("No configured model responded. Check codex login status and JOSIE_MODELS.")


def main():
    if sys.argv[1:] == ["--help"]:
        print("Read one task per line. Codex sends tasks to OpenAI over HTTPS. No local server. Set JOSIE_MODELS to comma-separated model IDs.")
        return
    if len(sys.argv) > 1:
        sys.exit("Use stdin or --help")
    raw = os.getenv("JOSIE_MODELS", "gpt-6.2-sol,gpt-6.1-sol")
    models = list(dict.fromkeys(x.strip() for x in raw.split(",") if x.strip()))
    if not models or any(x.startswith("-") for x in models):
        sys.exit("Invalid JOSIE_MODELS")
    state = Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "josie/gpt-turn"
    failed = False
    for task in sys.stdin:
        if task.strip():
            try:
                model, proposal = rotate(task.strip(), models, state)
            except (RuntimeError, OSError) as error:
                print(error, file=sys.stderr)
                failed = True
                continue
            print(model, file=sys.stderr)
            print(proposal, flush=True)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
