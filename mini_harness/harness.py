"""
mini-harness: ACM Dallas demo  —  why a model needs a harness

Same model, same task, two runs:

  python harness.py single   # 1 — one LLM call. We run its code. It crashes.
  python harness.py loop     # 2 — same start, but a loop lets it self-correct.

The point:  a raw model call writes code but can't VERIFY it, so it ships bugs
            on the cases it didn't think of. The HARNESS — run the code, feed
            the real error back, let the model fix it, repeat — is what turns
            "a model that guesses once" into "an agent that gets it right".

Backend: a local LLM via Ollama (no API key, runs offline).
"""

import os
import re
import subprocess
import sys

import requests

MODEL   = os.environ.get("MODEL",   "qwen2.5-coder:1.5b")
WORKDIR = os.environ.get("WORKDIR", "workspace")
OLLAMA  = "http://localhost:11434/api/chat"


def ask_model(messages):
    resp = requests.post(
        OLLAMA,
        json={
            "model": MODEL,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {"num_predict": 512},
        },
        timeout=180,
    )
    resp.raise_for_status()
    return resp.json()["message"]["content"]


TASK = (
    "Write a Python function `average(numbers)` that returns the arithmetic "
    "mean of a list of numbers. Add a docstring and a comment on each "
    "non-obvious line. Reply with ONLY the function in a ```python``` block."
)

TESTS = '''
# ---- harness test suite (model never sees or edits this) ----
def check(call, got, want):
    assert got == want, f"{call} -> {got!r}, expected {want!r}"

check("average([2, 4, 6, 8])", average([2, 4, 6, 8]), 5.0)   # whole-number mean
check("average([1, 2, 2])",    average([1, 2, 2]),    1.67)  # spec: round to 2 dp
check("average([])",           average([]),           0)     # edge: empty list
print("All tests passed!")
'''


def write_solution(func_code):
    """Write the model's function + the harness tests into workspace/avg.py."""
    os.makedirs(WORKDIR, exist_ok=True)
    with open(os.path.join(WORKDIR, "avg.py"), "w") as f:
        f.write(func_code.strip() + "\n" + TESTS)


def run_solution():
    """Run avg.py. Returns (passed: bool, combined_output: str)."""
    proc = subprocess.run(
        [sys.executable, "avg.py"],
        cwd=WORKDIR, capture_output=True, text=True, timeout=30,
    )
    out = (proc.stdout + proc.stderr).strip()
    return proc.returncode == 0, out


def current_func():
    """Read back just the model's function (without the harness tests)."""
    with open(os.path.join(WORKDIR, "avg.py")) as f:
        return f.read().split("# ---- harness test")[0].strip()


def extract_func(text):
    """Pull the function out of the model's reply."""
    m = re.search(r"```(?:python)?\s*\n(.*?)```", text, re.DOTALL)
    code = m.group(1).strip() if m else text.strip()

    start = code.find("def ")
    if start == -1:
        return code
    code = code[start:]

    second = re.search(r"\n(def )", code)
    if second:
        code = code[: second.start()]
    return code.strip()


def hr(title=""):
    print(f"\n{'─' * 58}")
    if title:
        print(f"  {title}")
        print("─" * 58)


def show(label, lines):
    for line in lines.splitlines():
        print(f"  {label}{line}")


def first_attempt():
    print("\n  → asking the model once ...")
    reply = ask_model([{"role": "user", "content": TASK}])
    func  = extract_func(reply)
    write_solution(func)
    print("  ← model wrote a function:\n")
    show("    ", func)
    return func


def demo_single():
    hr("DEMO 1 · one model call, no feedback loop")
    print(f"  model : {MODEL}")
    print(f"  task  : write average(numbers)")
    first_attempt()
    hr("now WE run it against the test suite")
    passed, output = run_solution()
    print("  $ python avg.py")
    show("    ", output)
    if passed:
        print("\n  It happened to handle everything — but the model never checked.")
    else:
        print("\n  ✗ Running it reveals the bug above — a case the model didn't")
        print("    handle and never saw.")
    print("\n  → A model alone guesses once. Next: give it a harness.\n")


def demo_loop(max_steps=5):
    hr("DEMO 2 · same start, but with a GATHER→ACT→VERIFY loop")
    print(f"  model : {MODEL}")
    print(f"  task  : write average(numbers)")
    print(f"  tools : run code · read error · rewrite  (in a loop)")
    first_attempt()
    chat = [{
        "role": "system",
        "content": (
            "You are a coding agent. You are shown a function and the error "
            "from running it against a hidden test suite. Rewrite ONLY the "
            "function to fix the error. Keep the docstring and comments. "
            "Reply with ONLY the function in a ```python``` block."
        ),
    }]
    for step in range(1, max_steps + 1):
        hr(f"step {step}")
        print("  🔍 GATHER   run the code, capture the result")
        passed, output = run_solution()
        print(f"     → {'PASS ✓' if passed else 'FAIL ✗'}")
        show("        ", output)
        if passed:
            hr("✅ VERIFY passed — agent done")
            print(f"\n  Fixed and verified in {step - 1} correction(s).")
            return
        print("\n  ✍️  ACT      model rewrites the function from the error")
        chat.append({
            "role": "user",
            "content": (
                f"Current function:\n```python\n{current_func()}\n```\n\n"
                f"Running it gives:\n```\n{output}\n```\n\n"
                f"Fix the function so it handles this case too."
            ),
        })
        try:
            reply = ask_model(chat)
        except requests.RequestException as e:
            print(f"     ⚠️  model call failed ({type(e).__name__}) — stopping.")
            return
        chat.append({"role": "assistant", "content": reply})
        func = extract_func(reply)
        write_solution(func)
        print("     → model returned a new version:")
        show("        ", func)
        print("\n  🧪 VERIFY    (re-run on next step)")
    print(f"\n  ⏹  hit max_steps ({max_steps}) — out of budget.\n")
