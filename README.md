# mini-harness

A tiny demo for the ACM Dallas talk: **why a language model needs a harness.**

Same model, same task, two runs — the only difference is the loop around it.

```bash
python harness.py single   # 1 — one LLM call. We run its code. It's wrong.
python harness.py loop      # 2 — same start, plus a loop. It self-corrects.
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
  GATHER  →  run the code, capture the real error
  ACT     →  the model rewrites the function using that error
  VERIFY  →  run it again — pass or fail?
  repeat until the tests pass
  ```

  The model sees `expected 1.67, got 1.6666…`, adds `round(…, 2)`, and the
  tests pass. The model didn't get smarter — the **harness** gave it the
  feedback loop it was missing.

That loop — gather context, act with tools, verify the result — is the whole
point. The model is one replaceable piece inside it.

## Backend: local LLM via Ollama

No API key, runs offline. The model talks to a local
[Ollama](https://ollama.com) server.

```bash
# 1. install + start ollama, then pull a model
ollama pull qwen2.5-coder:1.5b   # small, fast, code-tuned — the demo default

# 2. install the one dependency
pip install requests

# 3. run a demo
python harness.py single
python harness.py loop
```

### Config (env vars)

| var       | default              | meaning                          |
|-----------|----------------------|----------------------------------|
| `MODEL`   | `qwen2.5-coder:1.5b` | any model name in `ollama list`  |
| `WORKDIR` | `workspace`          | where the agent writes its code  |

```bash
# a bigger model fixes it in a single correction instead of two:
MODEL=gemma4:12b-mlx python harness.py loop
```

The default `qwen2.5-coder:1.5b` (~1 GB) is the sweet spot for the demo: small
enough to run anywhere, code-tuned so it always writes valid Python, and weak
enough that the loop takes **two** visible correction steps — the audience
watches it guess wrong, re-read the error, and converge. A larger model like
`gemma4:12b-mlx` fixes it in one step (less to watch), and a tiny non-coder
model (e.g. `qwen3.5:0.8b`) can't self-correct at all — a useful counterpoint
that the loop isn't magic; the model still has to be good enough to use it.

> The harness sends `think: false` to Ollama to disable hidden reasoning —
> ~25× faster for the demo, and a snap first answer is exactly what exposes the
> unhandled case in Demo 1.
