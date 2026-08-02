# mini-harness

A tiny demo for the ACM Dallas talk: **why a language model needs a harness.**

Same model, same task, two runs — the only difference is the loop around it.

```bash
python main.py single     # 1 - one LLM call. We run its code. It's wrong.
python main.py loop        # 2 - same start, plus a loop. It self-corrects.
python -m mini_harness loop # 3 - same as main.py, but via package module
harness loop               # 4 - installed CLI entry point
```

## The idea

A model *predicts* code. It can't *run* it, so it can't know whether the code
is actually right — especially on the cases it didn't think of.

- **Demo 1 (`single`)** — we ask the model to write `average(numbers)`. It
  writes something reasonable and stops. Then *we* run it against a hidden test
  suite and it fails: the spec wanted the result rounded to 2 decimals, a
  requirement the model never saw. The model already moved on. A subtly-wrong
  answer just shipped.

- **Demo 2 (`loop`)** — same first attempt, but now the harness wraps it in a
  loop:

  ```
  GATHER  -  run the code, capture the real error
  ACT     -  the model rewrites the function using that error
  VERIFY  -  run it again - pass or fail?
  repeat until the tests pass
  ```

  The model sees `expected 1.67, got 1.6666...`, adds `round(..., 2)`, and the
  tests pass. The model didn't get smarter — the **harness** gave it the
  feedback loop it was missing.

That loop — gather context, act with tools, verify the result — is the whole
point. The model is one replaceable piece inside it.

## Architecture

```
                  +-------------+
                  |  Model/API  |   (Ollama, local LLM, any OpenAI-compatible endpoint)
                  +------+------+
                         |
                   ask_model(messages)
                         |
                         v
   +-----------------------------------------------------+
   |                   mini-harness                      |
   |                                                     |
   |   +------------+    +--------------+   +----------+|
   |   | TASK (prose|    |  TESTS (hard- |   | extract_ |
   |   |  prompt)   |    |  coded suite) |   |  func()  ||
   |   +------+-----+    +------+--------+   +----+-----||
   |          |                  |                   |   |
   |          v                  v                   v   |
   |   +-------------------------------------------+   |
   |   |           first_attempt()                  |   |
   |   |  ask_model(TASK) -> extract_func -> write  |   |
   |   +--------------------+-----------------------+   |
   |                        |                            |
   |              +---------+---------+                  |
   |              |                   |                  |
   |   +----------v----+   +----------v----------+       |
   |   |   single mode |   |      loop mode       |       |
   |   |               |   |                       |       |
   |   | run_solution()|   | for each step:        |       |
   |   | print result  |   |   GATHER: run it      |       |
   |   | one shot      |   |   FAIL -> ACT: rewrite|       |
   |   | no retry      |   |   PASS -> stop        |       |
   |   +---------------+   +-----------------------+       |
   +-----------------------------------------------------+
              |                        |
              v                        v
   +----------+----------+   +---------+---------+
   | workspace/avg.py    |   | workspace/avg.py  |
   | (generated code +   |   | (rewritten until  |
   |  harness tests)     |   |  all pass)        |
   +---------------------+   +-------------------+
```

### Data flow

```
+---------------------------------------------------------+
|                   GATHER -> ACT -> VERIFY loop           |
|                                                          |
|  1. ask_model(TASK)           -> model writes first version|
|  2. write_solution(code)      -> saves to workspace/avg.py|
|  3. run_solution()            -> executes avg.py, captures|
|     PASS -> done                                         |
|     FAIL -> chat.append(error)                           |
|  4. ask_model(chat)           -> model rewrites based on |
|  5. goto 2                                               |
|                                                          |
|  The test suite is HARNESS-OWNED. The model never sees or|
|  edits it.                                               |
+---------------------------------------------------------+
```

## Installation

### Prerequisites

1. **Python 3.11+**
2. **[Ollama](https://ollama.com)** running locally (or any OpenAI-compatible endpoint)

### Quick start

```bash
# 1. Install and start Ollama, then pull a model
ollama pull qwen2.5-coder:1.5b   # small, fast, code-tuned - the demo default

# 2. Install the package (pulls requests dependency)
pip install -e .

# 3. Run a demo
python main.py single
python main.py loop
python -m mini_harness loop      # alternative: package module mode
harness loop                     # installed CLI entry point
```

### Development install

```bash
# Clone, then install with dev dependencies
git clone https://github.com/abhishek085/mini-harness.git
cd mini-harness
pip install -e ".[dev]"

# Run linting, type checking, and tests
ruff check .
mypy .
pytest -v
```

## Usage

### CLI modes

**Single call (no feedback loop):**

```bash
python main.py single
```

Demonstrates what happens when a model generates code without any verification.
The model writes a function, we run it, and it fails on an edge case the model
didn't anticipate — silently, because the model has already moved on.

**Harness loop (self-correcting):**

```bash
python main.py loop
python main.py loop --max-steps 10   # customize retry budget
```

Runs the same initial task but then loops: gather error, model fixes, verify, repeat.
The model sees real test failures and corrects itself until all tests pass.

**Package module mode:**

```bash
python -m mini_harness single
python -m mini_harness loop --max-steps 3
```

**Installed CLI entry point** (after `pip install -e .`):

```bash
harness single
harness loop --help     # see all options
```

### Programmatic API

All harness functions are importable from the package:

```python
from harness import (
    ask_model,        # send messages to the model
    demo_single,      # run demo 1 (single call)
    demo_loop,        # run demo 2 (harness loop)
    first_attempt,    # ask model, extract, write
    extract_func,     # pull function code from model reply
    current_func,     # read back the latest function
    write_solution,   # write code + harness tests to disk
    run_solution,     # execute avg.py and capture output
)
```

**Custom usage example:**

```python
import os
from harness import ask_model, extract_func, write_solution, run_solution

# Configure model (or set env vars MODEL and WORKDIR)
os.environ["MODEL"] = "qwen2.5-coder:1.5b"

# Run a custom task
TASK = "Write a function `is_palindrome(s)` that checks if a string is a palindrome."
reply = ask_model([{"role": "user", "content": TASK}])
func = extract_func(reply)
write_solution(func)
passed, output = run_solution()
print("Passed:", passed)
print(output)
```

**Building a custom harness loop:**

```python
from harness import (
    ask_model, extract_func, current_func,
    write_solution, run_solution, hr, show,
)

chat = [{"role": "system", "content": (
    "You are a coding agent. You are shown a function and the error "
    "from running it against a hidden test suite. Rewrite ONLY the "
    "function to fix the error. Reply with ONLY the function in a ```python``` block."
)}]

for step in range(5):
    passed, output = run_solution()
    if passed:
        print(f"Fixed in {step} step(s)!")
        break

    chat.append({"role": "user", "content": (
        f"Current function:\n```python\n{current_func()}\n```\n\n"
        f"Running it gives:\n```\n{output}\n```\n\n"
        f"Fix the function so it handles this case too."
    )})
    reply = ask_model(chat)
    chat.append({"role": "assistant", "content": reply})
    write_solution(extract_func(reply))
```

### Presentation demos

Two comparison scripts in the `presentation/` directory show the contrast visually:

```bash
# Shows code that runs without a harness
cat presentation/1_no_harness.py

# Shows code that runs inside a harness loop
cat presentation/2_with_harness.py
```

Real output from demo runs is captured in:
- `presentation/output_no_harness.txt` — demo 1 output
- `presentation/output_with_harness.txt` — demo 2 output (3 steps, 2 corrections)

## Configuration

| Environment Variable | Default Value        | Description                                        |
|---------------------|----------------------|----------------------------------------------------|
| `MODEL`             | `qwen2.5-coder:1.5b` | Model name in `ollama list` (or any ollama model)  |
| `WORKDIR`           | `workspace`          | Directory where the agent writes its generated code|

### Model recommendations

| Model                     | Steps to fix | Best for                         |
|---------------------------|--------------|----------------------------------|
| `qwen2.5-coder:1.5b`      | 2            | Demo default - shows 2 corrections|
| `gemma4:12b-mlx`          | 1            | Larger model - fixes in one step  |
| `qwen3.5:0.8b`            | None         | Too small to self-correct         |

The default `qwen2.5-coder:1.5b` (~1 GB) is the sweet spot for the demo: small
enough to run anywhere, code-tuned so it always writes valid Python, and weak
enough that the loop takes **two** visible correction steps — the audience
watches it guess wrong, re-read the error, and converge.

> The harness sends `think: false` to Ollama to disable hidden reasoning --
> ~25x faster for the demo, and a snap first answer is exactly what exposes the
> unhandled case in Demo 1.

## Project structure

```
mini-harness/
├── harness.py              # Core harness implementation (~256 lines)
│                           #   ask_model(), demo_single(), demo_loop()
│                           #   extract_func(), run_solution(), etc.
├── cli.py                  # CLI interface (argparse subcommands)
│                           #   single | loop [--max-steps N]
├── main.py                 # Clean entry point (delegates to cli)
├── pyproject.toml          # Project config: build, deps, ruff, mypy, pytest
├── README.md               # This file
├── LICENSE                 # MIT License
├── .github/workflows/ci.yml# CI: lint (ruff), type-check (mypy), test
├── mini_harness/           # Package namespace
│   ├── __init__.py         # Package metadata (__version__ = "0.1.0")
│   └── __main__.py         # python -m mini_harness support
├── workspace/
│   └── avg.py              # Generated output: model code + harness tests
└── presentation/
    ├── 1_no_harness.py     # Pseudocode: code without a harness
    ├── 2_with_harness.py   # Pseudocode: code with a harness loop
    ├── output_no_harness.txt   # Real output from demo 1
    └── output_with_harness.txt # Real output from demo 2
```

### Key functions in harness.py

| Function          | Description                                              |
|-------------------|----------------------------------------------------------|
| `ask_model()`     | Send messages to Ollama, return model response text      |
| `demo_single()`   | Demo 1: one call, no verification                       |
| `demo_loop()`     | Demo 2: GATHER->ACT->VERIFY loop (up to max_steps)       |
| `first_attempt()` | Ask model, extract, write first version                  |
| `extract_func()`  | Pull function code from model's reply (regex extraction) |
| `current_func()`  | Read back the model's current function from disk         |
| `write_solution()`| Write function + harness tests to workspace/avg.py       |
| `run_solution()`  | Run avg.py via subprocess, return (passed, output)       |
| `hr()`            | Print horizontal rule with optional title                |
| `show()`          | Print indented multiline output with label prefix        |

### Key functions in cli.py

| Function          | Description                                              |
|-------------------|----------------------------------------------------------|
| `_build_parser()` | Build argparse parser with subcommands (single, loop)    |
| `main()`          | Parse args, dispatch to demo_single or demo_loop         |

## Testing

```bash
# Run all tests
pytest -v

# Run with coverage
pytest -v --cov=harness --cov-report=term-missing

# Lint
ruff check .

# Type check
mypy .
```

## CI/CD

The project includes a GitHub Actions workflow (`.github/workflows/ci.yml`)
that runs on every push and pull request:

- **Lint** — ruff check on Python 3.12
- **Type check** — mypy on Python 3.12
- **Test** — pytest on Python 3.11, 3.12, 3.13 matrix

## License

MIT License — see [LICENSE](LICENSE) for details.
