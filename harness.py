"""
mini-harness: ACM Dallas demo  --  why a model needs a harness

Same model, same task, two runs:

  python harness.py single   # 1 -- one LLM call. We run its code. It crashes.
  python harness.py loop     # 2 -- same start, but a loop lets it self-correct.

The point:  a raw model call writes code but can't VERIFY it, so it ships bugs
            on the cases it didn't think of. The HARNESS -- run the code, feed
            the real error back, let the model fix it, repeat -- is what turns
            "a model that guesses once" into "an agent that gets it right".

Backend: a local LLM via Ollama (no API key, runs offline).
"""

from __future__ import annotations

import logging
import os
import re
import subprocess
import sys

import requests
from typing import Any, cast

MODEL: str = os.environ.get("MODEL", "qwen2.5-coder:1.5b")
WORKDIR: str = os.environ.get("WORKDIR", "workspace")
OLLAMA: str = "http://localhost:11434/api/chat"

TASK: str = (
    "Write a Python function `average(numbers)` that returns the arithmetic "
    "mean of a list of numbers. Add a docstring and a comment on each "
    "non-obvious line. Reply with ONLY the function in a ```python``` block."
)

TESTS: str = """
# ---- harness test suite (model never sees or edits this) ----
def check(call, got, want):
    assert got == want, f"{call} -> {got!r}, expected {want!r}"

check("average([2, 4, 6, 8])", average([2, 4, 6, 8]), 5.0)   # whole-number mean
check("average([1, 2, 2])",    average([1, 2, 2]),    1.67)  # spec: round to 2 dp
check("average([])",           average([]),           0)     # edge: empty list
print("All tests passed!")
"""

logger: logging.Logger = logging.getLogger(__name__)


def ask_model(messages: list[dict[str, Any]]) -> str:
    """Send a chat request to Ollama and return the model's response text.

    Args:
        messages: List of message dicts with 'role' and 'content' keys.

    Returns:
        The model's response content string.

    Raises:
        requests.RequestException: On HTTP or network errors.
    """
    payload: dict[str, Any] = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "think": False,
        "options": {"num_predict": 512},
    }
    resp: requests.Response = requests.post(
        OLLAMA,
        json=payload,
        timeout=180,
    )
    resp.raise_for_status()
    _json: dict[str, Any] = cast("dict[str, Any]", resp.json())
    return _json["message"]["content"]  # type: ignore[no-any-return]


def write_solution(func_code: str) -> None:
    """Write the model's function + the harness tests into workspace/avg.py.

    Args:
        func_code: The generated function code string.
    """
    os.makedirs(WORKDIR, exist_ok=True)
    with open(os.path.join(WORKDIR, "avg.py"), "w") as f:
        f.write(func_code.strip() + "\n" + TESTS)


def run_solution() -> tuple[bool, str]:
    """Run avg.py. Returns (passed: bool, combined_output: str)."""
    proc: subprocess.CompletedProcess[str] = subprocess.run(
        [sys.executable, "avg.py"],
        cwd=WORKDIR, capture_output=True, text=True, timeout=30,
    )
    out: str = (proc.stdout + proc.stderr).strip()
    return proc.returncode == 0, out


def current_func() -> str:
    """Read back just the model's function (without the harness tests)."""
    with open(os.path.join(WORKDIR, "avg.py")) as f:
        return f.read().split("# ---- harness test")[0].strip()


def extract_func(text: str) -> str:
    """Pull the function out of the model's reply.

    Small models sometimes emit prose, or two `def` lines, or trailing junk.
    We grab from the first `def ` and cut at any *second* top-level `def` so
    we write one function. We do NOT try to repair broken code -- if the model
    wrote something that won't run, that's the point: the harness will catch it.

    Args:
        text: Raw text output from the model.

    Returns:
        The extracted function code string.
    """
    m: re.Match[str] | None = re.search(r"```(?:python)?\s*\n(.*?)```", text, re.DOTALL)
    code: str = m.group(1).strip() if m else text.strip()

    start: int = code.find("def ")
    if start == -1:
        return code                    # no function at all -- let it fail loudly
    code = code[start:]

    # Cut at a second top-level `def` (column 0), if any.
    second: re.Match[str] | None = re.search(r"\n(def )", code)
    if second:
        code = code[: second.start()]
    return code.strip()


def hr(title: str = "") -> None:
    sep: str = "─" * 58
    print(f"\n{sep}")
    if title:
        print(f"  {title}")
        print(sep)


def show(label: str, lines: str) -> None:
    for line in lines.splitlines():
        print(f"  {label}{line}")


def first_attempt() -> str:
    print("\n  \u2192 asking the model once ...")
    reply: str = ask_model([{"role": "user", "content": TASK}])
    func: str = extract_func(reply)
    write_solution(func)
    print("  \u2190 model wrote a function:\n")
    show("    ", func)
    return func


def demo_single() -> None:
    hr("DEMO 1 \u00b7 one model call, no feedback loop")
    print(f"  model : {MODEL}")
    print("  task  : write average(numbers)")

    first_attempt()

    hr("now WE run it against the test suite")
    passed: bool
    output: str
    passed, output = run_solution()
    print("  $ python avg.py")
    show("    ", output)

    if passed:
        print("\n  It happened to handle everything \u2014 but the model never checked.")
    else:
        print("\n  \u2717 Running it reveals the bug above \u2014 a case the model didn't")
        print("    handle and never saw. The model already 'finished' and moved on.")
        print("    Nothing runs its code, nothing catches this. A bug just shipped.")
    print("\n  \u2192 A model alone guesses once. Next: give it a harness.\n")


def demo_loop(max_steps: int = 5) -> None:
    hr("DEMO 2 \u00b7 same start, but with a GATHER\u2192ACT\u2192VERIFY loop")
    print(f"  model : {MODEL}")
    print("  task  : write average(numbers)")
    print("  tools : run code \u00b7 read error \u00b7 rewrite  (in a loop)")

    first_attempt()        # identical first crack to demo 1

    # Conversation grows each step so the model sees its own history.
    chat: list[dict[str, str]] = [{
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

        # ---- GATHER: run the current code, see what really happens ----
        print("  \U0001f50d GATHER   run the code, capture the result")
        passed: bool
        output: str
        passed, output = run_solution()
        status: str = "PASS ✓" if passed else "FAIL ✗"
        print(f"     → {status}")
        show("        ", output)

        if passed:
            hr("\u2705 VERIFY passed \u2014 agent done")
            print(f"\n  Fixed and verified in {step - 1} correction(s).")
            print("  The loop is the whole difference: run \u2192 see the real error \u2192")
            print("  fix \u2192 run again. The model could never do that on its own.\n")
            return

        # ---- ACT: hand the model the code + error, get a corrected function ----
        print("\n  \u270d\ufe0f  ACT      model rewrites the function from the error")
        chat.append({
            "role": "user",
            "content": (
                f"Current function:\n```python\n{current_func()}\n```\n\n"
                f"Running it gives:\n```\n{output}\n```\n\n"
                f"Fix the function so it handles this case too."
            ),
        })
        try:
            reply: str = ask_model(chat)
        except requests.RequestException as e:
            print(f"     \u26a0\ufe0f  model call failed ({type(e).__name__}) \u2014 stopping.")
            print("        (a tiny model may stall or ramble; try a larger one.)")
            return
        chat.append({"role": "assistant", "content": reply})
        func: str = extract_func(reply)
        write_solution(func)
        print("     \u2192 model returned a new version:")
        show("        ", func)

        # ---- VERIFY happens at the top of the next loop (GATHER re-runs it) ----
        print("\n  \U0001f9ea VERIFY    (re-run on next step)")

    print(f"\n  \u23f9  hit max_steps ({max_steps}) \u2014 out of budget.\n")


# CLI dispatch moved to cli.py (argparse subcommands).
# Run via:  python main.py single | loop
