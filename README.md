# Contributing to Nokast Agent Harness

Thank you for helping improve this repository.

This project is intentionally small and teaching-focused. The main goal is to keep the harness easy to read, easy to modify, and clearly grounded in the actual code that exists now.

## Getting started

### Current status

This repository does not currently include a package manager configuration, a formal test runner, or CI workflow files. The verified entry points in the project today are still the Python script commands in `harness.py`.

Before making changes, confirm the project still behaves as expected with the current entry points:

```bash
python harness.py single
python harness.py loop
```

These commands depend on a local Ollama instance and a model available in that environment.

### Local validation guidance

Because there is no dedicated repo test suite or lint configuration in this repository, the most useful verification is to keep changes small and ensure the script still parses cleanly:

```bash
python -m py_compile harness.py
```

If you are working on a documentation-only change, verify the Markdown is consistent and the repository still reads clearly. If you are making a behavior change, validate it against the actual runnable harness commands and keep the change narrowly scoped.

## Contribution guidance

### Documentation

This repo is documentation-first and learning-oriented. Documentation should be:

- clear and concise
- grounded in what the code actually does today
- careful about distinguishing verified behavior from future ideas
- explicit about local-first or demo-only assumptions

Do not claim support for frameworks, APIs, or deployment setups that are not present in the code.

### Code changes

Keep changes small and readable. Prefer explicit, local changes over broad refactors. Do not:

- add package layouts that are not already present
- refactor the harness into a broader framework without a clear plan
- add examples or claims that are not supported by the repository
- add credentials, personal data, or local environment details to repository files

### Large design changes

If you want to propose a significant design change, open an issue before starting the work. This helps keep the project direction grounded in the actual learning goals of the repository.

## Test expectations

At the moment, there is no formal automated test suite or CI setup committed in this repo. Contributors should therefore be conservative and explicit about validation:

- keep the code path simple and understandable
- check the script still compiles
- run the existing harness commands when a local Ollama environment is available
- document any validation that could not be completed in the current environment

## Privacy and safety

Contributors should not add credentials, secrets, personal data, local config, or machine-specific paths to the repository. Keep changes portable and reviewable.

## Summary

The project values clarity over abstraction. A small, readable, transparent harness is more important here than shipping a large platform-like system. If you are contributing, aim for simplicity, observability, and correctness.

