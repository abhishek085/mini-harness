# Build your own harness

This guide is intentionally practical and conceptual. It describes the patterns this repository demonstrates without promising a larger framework or a finished product. The goal is to help you understand the shape of a minimal, inspectable harness and how to evolve it from a single script into a clearer system.

## What an agent harness is

An agent harness is the part of the system that turns a model from a text generator into a participant in a feedback loop. The model can propose code, commands, or actions, but the harness decides whether those outputs are valid, observable, and safe to trust.

In this repo, the harness is the code around the model call:

- the model produces a function
- the harness runs it
- the harness captures the output
- the harness sends the result back to the model
- the harness verifies the result before accepting success

The important idea is that the model is only one component in a larger loop. The harness owns execution, error capture, verification, and iteration.

## The minimal agent loop

The smallest useful version of an agent loop is:

1. Ask the model for an action or artifact.
2. Capture the result.
3. Execute it in a constrained environment.
4. Observe the result.
5. Feed the result back to the model.
6. Repeat until the outcome is acceptable or the budget is exhausted.

This repo demonstrates that exact pattern in `harness.py`:

- `first_attempt()` asks the model for a function
- `write_solution()` saves the response
- `run_solution()` executes it
- `demo_loop()` sends the runtime output back to the model for correction

The loop is not magic; it is a disciplined pattern for grounding a model in reality.

## Model interface boundaries

A useful harness should keep the model boundary narrow and explicit. In `harness.py`, the model interaction is isolated in `ask_model(messages)`. That single function owns:

- the local Ollama endpoint
- the model selection
- the request payload
- timeout and output settings
- response parsing

This keeps the rest of the code from depending on the model API details. If you later expand the harness, this boundary is where you would swap model providers, change prompt structure, or add retries without rewriting the whole system.

The boundary should stay simple and stable. Do not let prompt construction and orchestration logic leak across the whole repo.

## Tool definitions and input validation

The repo uses a few simple tools to keep the system inspectable:

- `write_solution()` writes generated code to the workspace
- `run_solution()` runs the code and captures stdout/stderr
- `current_func()` reads back the current function
- `extract_func()` isolates the function from a model response

These are examples of narrow, explicit tools. They do not pretend to be generic execution frameworks. They are just enough to demonstrate the harness idea.

When building a harness, prefer small, typed, validated inputs over broad dynamic tool invocation. For example, if a tool executes shell commands, define the exact command and arguments permitted. If a tool operates on files, enforce a known directory and a known schema. The goal is to keep failures transparent and bounded.

## State and bounded context

The repo keeps state simple and visible:

- `TASK` defines the objective
- `TESTS` defines the verification criteria
- `chat` holds the evolving conversation history
- `WORKDIR` controls where generated code is saved

This is a good example of bounded context. The harness does not flood the model with every internal detail; it sends only the pieces relevant to the current correction. That keeps prompts readable and limits confusion.

A strong harness design is careful about context size, scope, and lifecycle:

- keep user task state explicit
- keep generated artifacts in a defined workspace
- retain trace information for debugging
- avoid hiding state in implicit globals

## Observability and traces

A harness is only as good as its trace. The repo already gives a simple version of this through direct runtime output and the generated file in `workspace/avg.py`.

If you expand the project later, the next useful trace dimensions are:

- prompt sent to the model
- model response received
- command executed
- exit code
- stdout/stderr
- whether the result passed evaluation
- number of iterations before success

This information is not optional. It is what makes the harness explainable and debuggable. If a model loop fails, the trace is the evidence.

## Evaluation before adding complexity

The strongest lesson in this repo is that evaluation must be harness-owned. The tests are not part of the model prompt; they are part of the execution environment. The harness runs the code and checks the outcome.

This is the correct order of operations:

1. Define a clear task and expected behavior.
2. Capture objective verification in the harness.
3. Let the model propose a solution.
4. Run the solution.
5. Use the result to decide the next action.

Do not add more complexity before your evaluation loop is stable. The repo demonstrates that a small, reliable verification boundary is more useful than a large orchestration stack.

## Safe extension points

When evolving this repository, the safest extensions are the ones that keep the current structure readable:

- add new tool wrappers around execution
- add a trace logger for prompt and output events
- add richer evaluation checks
- separate prompt construction from execution
- isolate model adapters behind a small interface

The key principle is to keep the system understandable and narrow. Avoid deep frameworks until the use case proves the need.

## How to evolve this repository after the documentation pass

The documentation pass deliberately avoids refactoring `harness.py`. That keeps the repo easy to understand and preserves the teaching value of the single-file example.

A later code-focused phase could evolve the repo step by step:

- move the model adapter into a clear module
- move the loop and tools into a dedicated package
- keep the original script as a thin demo entry point
- add small tests for evaluation and tool behavior
- add examples that introduce complexity gradually instead of at once

The aim is not to “improve” the project by hiding the mechanics. The aim is to preserve clarity while making it easier to extend.

## A good default mindset

If you want to build a harness, start with:

- one model interface
- one tool set
- one clear evaluation loop
- one visible trace
- one known workspace boundary

That is enough to learn the shape of the system without adding a large framework around it. After that, add complexity only when it is clearly justified by real needs.

