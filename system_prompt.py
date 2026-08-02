"""System prompt templates for the coding agent.

Centralizes prompt strings so they can be swapped or extended
without touching harness logic.
"""

from __future__ import annotations


def build_system_prompt() -> str:
    """Build the system prompt for the coding agent.

    Returns:
        The system prompt string.
    """
    return (
        "You are a coding agent. You are shown a function and the error "
        "from running it against a hidden test suite. Rewrite ONLY the "
        "function to fix the error. Keep the docstring and comments. "
        "Reply with ONLY the function in a ```python``` block."
    )


def build_user_prompt(current_code: str, error_output: str) -> str:
    """Build the user prompt for the current step.

    Args:
        current_code: The current function code to fix.
        error_output: The test output showing what went wrong.

    Returns:
        A formatted user prompt string.
    """
    return (
        f"Current function:\n```python\n{current_code}\n```\n\n"
        f"Running it gives:\n```{error_output}```\n\n"
        f"Fix the function so it handles this case too."
    )


def build_initial_task_prompt() -> str:
    """Build the initial task prompt that starts the loop.

    Returns:
        The initial task prompt string.
    """
    return (
        "Write a Python function `average(numbers)` that returns the arithmetic "
        "mean of a list of numbers. Add a docstring and a comment on each "
        "non-obvious line. Reply with ONLY the function in a ```python``` block."
    )


def build_first_attempt_messages(task_prompt: str | None = None) -> list[dict[str, str]]:
    """Build the initial messages list for the first model call.

    Args:
        task_prompt: Optional custom task prompt. Uses default if None.

    Returns:
        A list of message dicts suitable for the Ollama API.
    """
    prompt = task_prompt or build_initial_task_prompt()
    return [{"role": "user", "content": prompt}]


SYSTEM_PROMPT: str = build_system_prompt()
INITIAL_TASK_PROMPT: str = build_initial_task_prompt()
