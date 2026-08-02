"""mini-harness: why a model needs a harness.

A tiny demo for the ACM Dallas talk: same model, same task, two runs.
"""

from __future__ import annotations

__version__: str = "0.1.0"

# Public API exports
from mini_harness.harness import (  # noqa: F401
    demo_loop,
    demo_single,
    ask_model,
    extract_func,
    write_solution,
    run_solution,
    current_func,
    TASK,
    TESTS,
)
from mini_harness.models import Agent, AgentResult, ToolRegistry  # noqa: F401
from mini_harness.config import Config  # noqa: F401
from mini_harness.system_prompt import (  # noqa: F401
    build_system_prompt,
    build_user_prompt,
    build_initial_task_prompt,
    build_first_attempt_messages,
)
