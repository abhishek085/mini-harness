"""mini-harness: why a model needs a harness."""

__version__ = "0.1.0"

from mini_harness.harness import (
    OLLAMA,
    MODEL,
    TASK,
    TESTS,
    WORKDIR,
    ask_model,
    current_func,
    demo_loop,
    demo_single,
    extract_func,
    first_attempt,
    hr,
    run_solution,
    show,
    write_solution,
)

__all__ = [
    "OLLAMA",
    "MODEL",
    "TASK",
    "TESTS",
    "WORKDIR",
    "ask_model",
    "current_func",
    "demo_loop",
    "demo_single",
    "extract_func",
    "first_attempt",
    "hr",
    "run_solution",
    "show",
    "write_solution",
]
