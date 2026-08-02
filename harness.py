"""Root harness.py -- backward-compat shim.

Re-exports all public symbols from ``mini_harness.harness``.
Old code that does ``from harness import demo_single, ask_model`` etc. still works.
"""

from __future__ import annotations

from mini_harness.harness import (  # noqa: F401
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
