# Nokast Agent Harness

> Build your own local AI agent harness, step by step.

Nokast Agent Harness is a small, readable, local-first reference implementation for understanding how an AI agent harness works. It is designed to make the core pieces visible: model calls, agent loops, tool boundaries, state, traces, and evaluation.

This project is intentionally smaller than a full agent platform. It is meant to be easy to read, easy to modify, and useful as a starting point for building a custom local AI workflow without hiding the important mechanics.

## What this project is

- A learning-oriented, modifiable reference implementation.
- Local-first where the current code supports it.
- A minimal teaching example for model + tool + verification loops.
- A transparent starting point for custom agent harness design.

## What this project is not

- Not a drop-in replacement for large orchestration frameworks.
- Not a broad platform for every agent use case.
- Not a promise of support for every model runtime or deployment setup.

## Start here

The verified runnable entry points in this repository are:

```bash
python harness.py single
python harness.py loop
```

The default script behavior is:

```bash
python harness.py
```

This project currently uses a local Ollama endpoint and a default model value defined in `harness.py`:

```bash
MODEL=qwen2.5-coder:1.5b
WORKDIR=workspace
```

## Core concepts

### Model adapter

The `ask_model(messages)` function in `harness.py` is the model boundary. It sends the prompt to the local Ollama chat API and returns the model output.

### Agent loop

The `demo_loop()` function shows the loop in action: run code, capture the real error, send that result back to the model, and iterate until the harness passes validation.

### Tools

The harness uses explicit tools such as:

- `write_solution()` to save generated code into the workspace
- `run_solution()` to execute it
- `current_func()` to read the current function back
- `extract_func()` to isolate the function from the model output

### State and context

The repo keeps state visible and bounded:

- `TASK` defines the objective
- `TESTS` defines the harness-owned verification rules
- `chat` carries the conversational context in the loop
- `WORKDIR` sets the workspace location

### Trace

The repo demonstrates simple observability through generated files and runtime output. The output examples in `presentation/` capture the before/after trace of the no-harness and with-harness versions.

### Evaluation

Evaluation is intentionally harness-owned. The tests in `harness.py` are kept outside the model prompt so the harness can verify correctness instead of trusting a guess.

## Learning path

For a practical conceptual walkthrough, see:

- `docs/build-your-own-harness.md`

## Repository purpose

This project exists as a small, readable reference implementation for building your own local AI agent harness. It is meant to teach the pattern behind model loops, tool use, bounded context, and verification without pretending to be a complete framework.

## Community footer

Built in the Nokast open-source community for practical local AI. This repository is intended to be read, adapted, and improved by builders.

---

This project is a teaching artifact first: the goal is to make the moving parts of a local agent harness easy to understand and easy to change.
