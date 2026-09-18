# Nokast Agent Harness

> Build your own local AI agent harness—one transparent component at a time.

This repository is a small, readable reference implementation for understanding how a local AI agent harness works: model calls, agent loops, tool boundaries, state, traces, and evaluation. The goal is clarity over hype: keep the moving parts visible so a developer can read the code, modify it, and adapt it to a custom local AI workflow.

This project is intentionally smaller than a full agent platform. It is built to teach the core pattern behind harness-based systems rather than to replace large orchestration frameworks.

## What this project is and is not

This project is:

- A learning-oriented, modifiable reference implementation.
- Local-first where the current code supports it, notably through a direct local Ollama endpoint.
- Intentionally smaller and easier to inspect than full agent platforms.
- A practical starting point for understanding model/tool feedback loops.

This project is not:

- A drop-in replacement for all-purpose orchestration frameworks.
- A broad platform for every agent use case.
- A package with a large ecosystem or a production abstraction layer.
- A claim of support for every model or runtime environment.

## Start here

### Current status

This repository does not currently define a packaged installation path, project metadata, or separate CLI entry point. The verified runnable entry point in the repo today is the single Python script:

```bash
python harness.py single
python harness.py loop
```

The existing code connects to a local Ollama server and uses a default model of `qwen2.5-coder:1.5b` unless `MODEL` is overridden.

### Verified entry points

```bash
# default behavior: run the iterative harness loop
python harness.py

# one-shot model call without the feedback loop
python harness.py single

# same first draft, then repeat: run code -> read error -> rewrite -> verify
python harness.py loop
```

Environment variables verified by the code:

```bash
MODEL=qwen2.5-coder:1.5b
WORKDIR=workspace
```

If you are running this repository as a local learning demo, the current expectation is:

1. Start Ollama locally.
2. Make sure your model is available in your local Ollama instance.
3. Run one of the commands above.

This repo does not currently ship a packaged installation command, Docker workflow, or broader platform scaffolding.

## Core concepts

The repository is intentionally simple and exposes the core ideas directly in `harness.py`.

### Model adapter

The `ask_model(messages)` function in `harness.py` is the model boundary. It makes the HTTP request to the local Ollama chat endpoint and returns the model response. This is the place to inspect how prompts, model names, and output settings are handled.

### Agent loop

The `demo_loop()` function is the clearest example of the agent loop in this repo. It follows the pattern:

- run the current code
- capture the error output
- send the output back to the model
- rewrite the function
- verify again

This is the core teaching example of the repository: the loop is where the system gains feedback, rather than the model being expected to get everything right on the first guess.

### Tools

The harness uses simple, explicit tools rather than a large framework abstraction:

- `write_solution()` writes the generated function plus the harness-owned tests to `workspace/avg.py`
- `run_solution()` executes the generated code in the workspace
- `current_func()` reads the last function body back from disk
- `extract_func()` isolates the Python function from the model reply

These boundaries are intentionally small enough to read and change without a large abstraction layer.

### State and context

The repo keeps state deliberately visible:

- `TASK` defines the task prompt
- `TESTS` defines the harness-owned verification suite
- `chat` in `demo_loop()` is the accumulating conversation history
- `WORKDIR` controls the workspace directory where generated code is written

This keeps the context bounded and inspectable rather than hiding it inside a framework.

### Trace

The repo demonstrates traceability through direct outputs and workspace files rather than a formal tracing system. The real signal is the code path from model reply to generated Python file to runtime error output to corrected function. The presentation folder contains example outputs (`presentation/output_no_harness.txt` and `presentation/output_with_harness.txt`) that help illustrate this trace.

### Evaluation

Evaluation is done in the harness-owned `TESTS` block at the bottom of `harness.py`. The model never sees these tests. The harness verifies correctness by executing the generated function and checking the result. This is the key difference between guessing and evaluating.

## Learning path

Start with the code in this order:

1. Read `harness.py` from top to bottom.
2. Compare `demo_single()` and `demo_loop()` to see the difference between one-shot generation and a harnessed feedback loop.
3. Review the `presentation/` examples to understand the before/after behavior.
4. Read `docs/build-your-own-harness.md` for a practical guide to extending this pattern.

For a deeper conceptual walkthrough, see:

- `docs/build-your-own-harness.md`

## Next technical milestones

This documentation pass is intentionally limited to documentation and structure. It does not create a package layout or refactor `harness.py`.

A future code-focused phase could optionally evolve the repo in incremental stages:

- `src/nokast_harness/` for model interfaces, tool definitions, state, and loop orchestration
- `examples/` for a few simple progressive examples, not a large framework surface
- `tests/` for deterministic, repository-owned checks of harness behavior
- `docs/` for deeper guides and design notes
- `pyproject.toml` for explicit project metadata and local dev tooling

This kind of refactor would be about making the repo easier to extend without hiding the learning value. It should remain small, inspectable, and local-first.

## Second phase plan

A concise second-phase plan could be:

1. Extract the model adapter, loop orchestration, tool wrappers, and test execution into `src/nokast_harness/`.
2. Keep a single, readable orchestrator and avoid layered abstractions until the benefit is clear.
3. Add a small `tests/` directory for deterministic harness behavior checks.
4. Add progressive examples in `examples/` that build on the core loop without overcomplicating the base design.
5. Add `pyproject.toml` and minimal project metadata only when the codebase is ready for a more formal structure.
6. Use `docs/` to keep the conceptual guidance aligned with the code as it evolves.

## Community footer

Built in the Nokast open-source community for practical local AI. This repository is intended to be read, adapted, and improved by builders.

---

This repository is a teaching artifact first. It is meant to make the moving parts of a local AI agent harness easy to understand and easy to change.

