"""Data models for mini-harness.

Defines structured types for LLM interaction, agent state, and tool handling.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable


@dataclass
class AgentResult:
    """Represents the result of an agent run (a single model call or loop step).

    Attributes:
        success: Whether the result passed verification.
        content: The raw text content returned by the model.
        output: Combined stdout/stderr from running the generated code.
        step: The loop step number this result belongs to (0 for single run).
        error: Human-readable error description, if any.
    """

    success: bool
    content: str
    output: str = ""
    step: int = 0
    error: str | None = None


@dataclass
class Agent:
    """Represents a coding agent that can interact with a local LLM.

    Attributes:
        name: A human-readable name for this agent.
        model: The model identifier used for generation.
        max_steps: Maximum number of correction steps allowed.
        chat_history: Conversation history (system + assistant turns).
        on_success: Optional callback invoked on successful verification.
        on_failure: Optional callback invoked when verification fails.
        on_step: Optional callback invoked at each loop step.
    """

    name: str = "mini-agent"
    model: str = "qwen2.5-coder:1.5b"
    max_steps: int = 5
    chat_history: list[dict[str, str]] = field(default_factory=list)
    on_success: Callable[[AgentResult], None] | None = None
    on_failure: Callable[[AgentResult], None] | None = None
    on_step: Callable[[AgentResult], None] | None = None


@dataclass
class ToolRegistry:
    """A simple registry for callable tools available to the agent.

    Tools are stored as a mapping from name to callable. Each callable
    receives a string argument and returns a string result.

    Attributes:
        _tools: Internal mapping of tool names to handler callables.
    """

    _tools: dict[str, Callable[[str], str]] = field(default_factory=dict)

    def register(self, name: str, handler: Callable[[str], str]) -> None:
        """Register a tool handler by name.

        Args:
            name: The tool name used to invoke it.
            handler: A callable that takes a string argument and returns a string.
        """
        self._tools[name] = handler

    def execute(self, name: str, argument: str) -> str | None:
        """Execute a registered tool by name with the given argument.

        Args:
            name: The name of the registered tool.
            argument: The string argument to pass to the tool handler.

        Returns:
            The tool's string result, or None if the tool is not found.
        """
        handler = self._tools.get(name)
        if handler is None:
            return None
        return handler(argument)

    def list_tools(self) -> list[str]:
        """Return a sorted list of registered tool names.

        Returns:
            A list of tool name strings.
        """
        return sorted(self._tools.keys())
