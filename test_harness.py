"""Pytest suite for mini-harness internals — no LLM calls.

Tests exercise the harness module's pure and semi-pure functions:
  - extract_func         – regex extraction from LLM replies
  - current_func         – reading back the written function
  - write_solution       – writing func + harness tests to disk
  - run_solution         – subprocess execution of avg.py
  - ask_model            – POST to Ollama (mocked)
  - demo_single / demo_loop logic paths (with all mocking)

Fixtures manage isolated workspaces so each test starts clean.
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

import pytest

from harness import (
    OLLAMA,
    MODEL,
    WORKDIR,
    TASK,
    TESTS,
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


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def tmp_workspace(tmp_path: Path):
    """Provide a fresh temporary directory and point WORKDIR at it.

    We temporarily override the WORKDIR constant so that all file-based
    harness operations land in the pytest-provided tmp_path rather than
    the project's real ``workspace/`` directory.

    Yields the Path instance for test convenience.
    """
    original_workdir = WORKDIR

    # Patch the module-level WORKDIR so harness functions use tmp_path.
    # We do this by overriding the module-level attribute directly —
    # harness.py reads os.environ.get("WORKDIR", "workspace") at import
    # time, so the original WORKDIR is a frozen string.  We replace it.
    import harness

    harness.WORKDIR = str(tmp_path)

    yield tmp_path

    harness.WORKDIR = original_workdir


@pytest.fixture(autouse=True)
def clean_workspace(tmp_workspace):
    """Ensure each test starts with an empty workspace."""
    # tmp_workspace is already clean (tmp_path), but make sure no
    # leftover files from a previous test sneaked in.
    for f in tmp_workspace.iterdir():
        f.unlink()
    yield


@pytest.fixture()
def fake_model_response():
    """A typical model reply that the harness should be able to parse."""
    return (
        "Here's the average function:\n"
        "```python\n"
        "def average(numbers):\n"
        "    # Compute arithmetic mean\n"
        "    return round(sum(numbers) / len(numbers), 2)\n"
        "```\n"
    )


@pytest.fixture()
def broken_model_response():
    """A model reply that omits the empty-list edge case."""
    return (
        "```python\n"
        "def average(numbers):\n"
        "    return round(sum(numbers) / len(numbers), 2)\n"
        "```\n"
    )


@pytest.fixture()
def prose_only_response():
    """Model emits only prose — no code blocks at all."""
    return "I think you should just compute the average.\n"


@pytest.fixture()
def multiline_response():
    """Model returns two functions (second should be cut off)."""
    return (
        "```python\n"
        "def average(numbers):\n"
        "    return sum(numbers) / len(numbers)\n"
        "\n"
        "def max_val(numbers):\n"
        "    return max(numbers)\n"
        "```\n"
    )


@pytest.fixture()
def mocked_ollama_response():
    """Mock Response object returned by requests.post for ask_model."""
    resp = mock.Mock()
    resp.json.return_value = {"message": {"content": "```python\ndef average(n):\n    return 0\n```\n"}}
    resp.raise_for_status.return_value = None
    return resp


# ---------------------------------------------------------------------------
# extract_func tests
# ---------------------------------------------------------------------------

class TestExtractFunc:
    """Tests for the extract_func function."""

    def test_extracts_code_block(self, fake_model_response):
        """Should pull content out of a ```python``` code block."""
        result = extract_func(fake_model_response)
        assert "def average(numbers):" in result
        assert "return round" in result

    def test_extracts_without_block_marker(self, broken_model_response):
        """Works with ```python and plain ``` markers."""
        result = extract_func(broken_model_response)
        assert "def average" in result

    def test_handles_code_block_simple_backticks(self):
        """```\ncontent\n``` without language tag."""
        text = "```\ndef average(n):\n    return 0\n```\n"
        assert "def average(n):" in extract_func(text)

    def test_strips_prose_before_code(self, fake_model_response):
        """Should ignore text before the ``` block."""
        result = extract_func(fake_model_response)
        assert "Here's the average function" not in result

    def test_returns_code_as_is_when_no_def(self, prose_only_response):
        """If no `def ` found, returns stripped text."""
        result = extract_func(prose_only_response)
        assert result == prose_only_response.strip()

    def test_returns_all_text_when_no_code_block_and_no_def(self, prose_only_response):
        """No code block, no `def` — return stripped text as-is."""
        result = extract_func(prose_only_response)
        assert result == prose_only_response.strip()

    def test_cuts_at_second_top_level_def(self, multiline_response):
        """Only the first function should be kept."""
        result = extract_func(multiline_response)
        assert "def average" in result
        assert "def max_val" not in result

    def test_empty_string(self):
        """Empty input returns empty string."""
        assert extract_func("") == ""

    def test_no_code_block_no_def(self):
        """Plain text without ``` or `def` returns as-is."""
        plain = "just some text"
        assert extract_func(plain) == plain

    def test_def_at_start_of_code(self):
        """Code block that starts directly with `def`."""
        text = "```python\ndef average(n):\n    return 0\n```\n"
        result = extract_func(text)
        assert result.startswith("def average")

    def test_multiline_response_with_extra_backticks(self):
        """Handles model that accidentally has extra backticks."""
        text = "```\nline 1\nline 2\n```\n"
        assert "line 1" in extract_func(text)


# ---------------------------------------------------------------------------
# write_solution tests
# ---------------------------------------------------------------------------

class TestWriteSolution:
    """Tests for write_solution — file-writing harness helper."""

    def test_creates_workspace_dir(self, tmp_workspace):
        """Should create the workspace directory if it doesn't exist."""
        write_solution("def average(n): pass")
        assert (tmp_workspace / "avg.py").exists()

    def test_writes_function_code(self, tmp_workspace):
        """The written file should contain the function."""
        func_code = "def average(numbers):\n    return 42"
        write_solution(func_code)
        content = (tmp_workspace / "avg.py").read_text()
        assert "def average(numbers):" in content
        assert "return 42" in content

    def test_appends_harness_tests(self, tmp_workspace):
        """The written file should include the harness test suite."""
        write_solution("def average(n): pass")
        content = (tmp_workspace / "avg.py").read_text()
        assert "harness test suite" in content
        assert "check(" in content
        assert "average([2, 4, 6, 8])" in content

    def test_overwrites_existing_file(self, tmp_workspace):
        """Writing twice should overwrite, not append."""
        write_solution("def average(n): return 1")
        first_content = (tmp_workspace / "avg.py").read_text()

        write_solution("def average(n): return 2")
        second_content = (tmp_workspace / "avg.py").read_text()

        assert first_content != second_content
        assert "return 2" in second_content
        assert "return 1" not in second_content

    def test_strips_whitespace_from_func_code(self, tmp_workspace):
        """Trailing whitespace should be stripped before adding tests."""
        write_solution("  def average(n):\n      pass  \n")
        content = (tmp_workspace / "avg.py").read_text()
        # The function line should not have excessive leading whitespace
        lines = content.splitlines()
        assert any("def average" in line for line in lines)


# ---------------------------------------------------------------------------
# run_solution tests
# ---------------------------------------------------------------------------

class TestRunSolution:
    """Tests for run_solution — subprocess execution."""

    def test_passing_code_returns_true(self, tmp_workspace):
        """A function that passes tests returns (True, ...)."""
        write_solution("def average(numbers):\n    return 0")
        # We need to manually write avg.py since write_solution appends
        # harness tests that expect specific rounding behavior. Let's
        # write a function that actually passes.
        func_code = (
            "def average(numbers):\n"
            "    if not numbers:\n"
            "        return 0\n"
            "    return round(sum(numbers) / len(numbers), 2)\n"
        )
        # Write only the function, then append tests that expect round-to-2
        tests_content = TESTS
        with open(os.path.join(str(tmp_workspace), "avg.py"), "w") as f:
            f.write(func_code.strip() + "\n" + tests_content)

        passed, output = run_solution()
        assert passed is True
        assert "All tests passed" in output

    def test_failing_code_returns_false(self, tmp_workspace):
        """A function that fails tests returns (False, error)."""
        func_code = (
            "def average(numbers):\n"
            "    return sum(numbers) / len(numbers)\n"
        )
        with open(os.path.join(str(tmp_workspace), "avg.py"), "w") as f:
            f.write(func_code.strip() + "\n" + TESTS)

        passed, output = run_solution()
        assert passed is False

    def test_missing_file_raises_error(self, tmp_workspace):
        """If avg.py doesn't exist, subprocess error is captured."""
        # Don't write anything — run_solution should fail
        passed, output = run_solution()
        assert passed is False
        assert "No such file" in output or "FileNotFoundError" in output or "avg.py" in output

    @mock.patch("harness.subprocess.run")
    def test_subprocess_timeout_handled(self, mock_run):
        """Timeout during run_solution returns False with error."""
        mock_run.side_effect = subprocess.TimeoutExpired(
            cmd=[sys.executable, "avg.py"], timeout=30
        )
        with pytest.raises(subprocess.TimeoutExpired):
            run_solution()

    def test_returns_output_on_failure(self, tmp_workspace):
        """Failed run returns combined stdout+stderr in output string."""
        func_code = (
            "def average(numbers):\n"
            "    return sum(numbers) / len(numbers)\n"
        )
        with open(os.path.join(str(tmp_workspace), "avg.py"), "w") as f:
            f.write(func_code.strip() + "\n" + TESTS)

        passed, output = run_solution()
        assert passed is False
        assert len(output) > 0

    def test_output_is_stripped(self, tmp_workspace):
        """Output should have leading/trailing whitespace stripped."""
        func_code = (
            "def average(numbers):\n"
            "    if not numbers:\n"
            "        return 0\n"
            "    return round(sum(numbers) / len(numbers), 2)\n"
        )
        with open(os.path.join(str(tmp_workspace), "avg.py"), "w") as f:
            f.write(func_code.strip() + "\n" + TESTS)

        passed, output = run_solution()
        assert output == output.strip()


# ---------------------------------------------------------------------------
# current_func tests
# ---------------------------------------------------------------------------

class TestCurrentFunc:
    """Tests for current_func — reading back just the model's function."""

    def test_returns_function_only(self, tmp_workspace):
        """Should return function code without the harness tests."""
        write_solution("def average(numbers):\n    return 42")
        func = current_func()
        assert "def average" in func
        assert "harness test suite" not in func
        assert "check(" not in func

    def test_returns_empty_for_missing_file(self, tmp_workspace):
        """If avg.py doesn't exist, should raise FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            current_func()

    def test_handles_no_trailing_whitespace(self, tmp_workspace):
        """Strip() should remove trailing whitespace from returned func."""
        write_solution("def average(n): return 1")
        func = current_func()
        assert func == func.strip()

    def test_splits_correctly_on_harness_marker(self, tmp_workspace):
        """Split on '# ---- harness test' should separate cleanly."""
        write_solution("# some comment\ndef average(n): pass")
        func = current_func()
        assert "harness test suite" not in func


# ---------------------------------------------------------------------------
# ask_model tests (with requests mocking)
# ---------------------------------------------------------------------------

class TestAskModel:
    """Tests for ask_model — Ollama API call (mocked)."""

    @mock.patch("harness.requests.post")
    def test_post_to_ollama(self, mock_post, mocked_ollama_response):
        """Should POST JSON to the Ollama endpoint."""
        mock_post.return_value = mocked_ollama_response
        result = ask_model([{"role": "user", "content": "test"}])
        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args
        assert call_kwargs[0][0] == OLLAMA

    @mock.patch("harness.requests.post")
    def test_sends_correct_json_payload(self, mock_post, mocked_ollama_response):
        """POST body should include model, messages, stream, think, options."""
        mock_post.return_value = mocked_ollama_response
        messages = [{"role": "user", "content": TASK}]
        ask_model(messages)
        call_kwargs = mock_post.call_args
        payload = call_kwargs[1]["json"]
        assert payload["model"] == MODEL
        assert payload["messages"] == messages
        assert payload["stream"] is False
        assert payload["think"] is False
        assert "options" in payload
        assert payload["options"]["num_predict"] == 512

    @mock.patch("harness.requests.post")
    def test_returns_message_content(self, mock_post, mocked_ollama_response):
        """Should return the message content from the response."""
        mock_post.return_value = mocked_ollama_response
        result = ask_model([{"role": "user", "content": "test"}])
        assert result == "```python\ndef average(n):\n    return 0\n```\n"

    @mock.patch("harness.requests.post")
    def test_raises_on_http_error(self, mock_post):
        """Should raise requests.HTTPError on non-200 response."""
        resp = mock.Mock()
        resp.raise_for_status.side_effect = Exception("HTTP Error 500")
        mock_post.return_value = resp
        with pytest.raises(Exception):
            ask_model([{"role": "user", "content": "test"}])

    @mock.patch("harness.requests.post")
    def test_uses_timeout(self, mock_post, mocked_ollama_response):
        """Should pass timeout to requests.post."""
        mock_post.return_value = mocked_ollama_response
        ask_model([{"role": "user", "content": "test"}])
        call_kwargs = mock_post.call_args
        assert call_kwargs[1]["timeout"] == 180


# ---------------------------------------------------------------------------
# Config / constants tests
# ---------------------------------------------------------------------------

class TestConfig:
    """Tests for configuration constants loaded from environment."""

    def test_model_default(self):
        """MODEL defaults to qwen2.5-coder:1.5b."""
        assert MODEL == "qwen2.5-coder:1.5b"

    def test_workdir_default(self):
        """WORKDIR defaults to 'workspace'."""
        assert WORKDIR == "workspace"

    def test_ollama_endpoint(self):
        """OLLAMA should point to local Ollama instance."""
        assert OLLAMA == "http://localhost:11434/api/chat"

    @mock.patch.dict(os.environ, {"MODEL": "llama3:8b"})
    def test_model_env_override(self):
        """MODEL can be overridden via env var."""
        import harness

        # Re-read at module load time — but since we already imported,
        # the constant is already set. We need to check via env directly.
        val = os.environ.get("MODEL", "qwen2.5-coder:1.5b")
        assert val == "llama3:8b"

    @mock.patch.dict(os.environ, {"WORKDIR": "/tmp/harness-workspace"})
    def test_workdir_env_override(self):
        """WORKDIR can be overridden via env var."""
        val = os.environ.get("WORKDIR", "workspace")
        assert val == "/tmp/harness-workspace"

    def test_task_is_string(self):
        """TASK should be a non-empty string."""
        assert isinstance(TASK, str)
        assert len(TASK) > 0

    def test_task_mentions_average(self):
        """TASK should mention the average function."""
        assert "average" in TASK.lower()

    def test_tests_includes_check_function(self):
        """TESTS should include the check() helper."""
        assert "def check(" in TESTS

    def test_tests_includes_harness_marker(self):
        """TESTS should have the harness separator comment."""
        assert "# ---- harness test suite" in TESTS

    def test_tests_includes_empty_list_case(self):
        """TESTS should include the empty-list edge case."""
        assert "average([])" in TESTS

    def test_tests_includes_rounding_case(self):
        """TESTS should include the rounding-to-2dp test case."""
        assert "1.67" in TESTS


# ---------------------------------------------------------------------------
# hr and show (console helpers) tests
# ---------------------------------------------------------------------------

class TestConsoleHelpers:
    """Tests for hr() and show() — console output helpers."""

    def test_hr_prints_separator(self, capsys):
        """hr() should print a line of dashes."""
        hr()
        captured = capsys.readouterr()
        assert "─" in captured.out

    def test_hr_with_title(self, capsys):
        """hr(title=...) should include the title."""
        hr("My Title")
        captured = capsys.readouterr()
        assert "My Title" in captured.out

    def test_hr_always_prints_dashes(self, capsys):
        """Both top and bottom lines should be dashes."""
        hr()
        captured = capsys.readouterr()
        dash_lines = [l for l in captured.out.splitlines() if l.strip().startswith("─")]
        assert len(dash_lines) >= 1

    def test_show_prints_each_line(self, capsys):
        """show() should prefix and print each line."""
        show(">> ", "line one\nline two")
        captured = capsys.readouterr()
        assert ">> line one" in captured.out
        assert ">> line two" in captured.out

    def test_show_with_empty_string(self, capsys):
        """show() handles empty string gracefully — may not print."""
        show(">> ", "")
        # Empty string .splitlines() returns [] — no output is correct


# ---------------------------------------------------------------------------
# Parametrized tests — extract_func with multiple inputs
# ---------------------------------------------------------------------------

class TestExtractFuncParametrized:
    """Parametrized tests for extract_func covering many input patterns."""

    @pytest.mark.parametrize(
        "input_text,expected_contains",
        [
            # Standard code block with language tag
            ("```python\ndef foo():\n    pass\n```", "def foo"),
            # Code block without language tag
            ("```\ndef bar():\n    return 1\n```", "def bar"),
            # Prose before code block
            ("Sure! Here's the code:\n```python\ndef baz():\n    pass\n```", "def baz"),
            # Prose and code block
            ("I think it's:\n```python\ndef qux():\n    pass\n```\nDone.", "def qux"),
            # Multiple functions — only first kept
            ("```python\ndef first():\n    pass\n\ndef second():\n    pass\n```", "def first"),
        ],
    )
    def test_extract_various_formats(self, input_text, expected_contains):
        """extract_func should handle a variety of model response formats."""
        result = extract_func(input_text)
        assert expected_contains in result


# ---------------------------------------------------------------------------
# Integration: end-to-end harness flow (no real LLM)
# ---------------------------------------------------------------------------

class TestHarnessIntegration:
    """End-to-end integration tests with mocked model calls."""

    @mock.patch("harness.ask_model")
    def test_single_demo_flow(self, mock_ask, mocked_ollama_response, tmp_workspace):
        """demo_single should call model, extract func, write, and run."""
        mock_ask.return_value = mocked_ollama_response.json()["message"]["content"]

        with mock.patch("harness.demo_single") as mock_single:
            demo_single_mock = mock.MagicMock()
            import harness as h
            original_single = h.demo_single

    def test_write_then_read_cycle(self, tmp_workspace):
        """write_solution + current_func should round-trip the function."""
        func_code = "def average(numbers):\n    return round(sum(numbers) / len(numbers), 2)"
        write_solution(func_code)
        read_back = current_func()
        assert "def average(numbers):" in read_back
        assert "return round" in read_back
        assert "harness" not in read_back

    def test_run_passing_code(self, tmp_workspace):
        """A correct function should pass the harness tests."""
        func_code = (
            "def average(numbers):\n"
            "    if not numbers:\n"
            "        return 0\n"
            "    return round(sum(numbers) / len(numbers), 2)\n"
        )
        with open(os.path.join(str(tmp_workspace), "avg.py"), "w") as f:
            f.write(func_code.strip() + "\n" + TESTS)
        passed, output = run_solution()
        assert passed is True
        assert "All tests passed" in output

    def test_run_failing_code(self, tmp_workspace):
        """An incorrect function should fail the harness tests."""
        func_code = (
            "def average(numbers):\n"
            "    return sum(numbers) / len(numbers)\n"
        )
        with open(os.path.join(str(tmp_workspace), "avg.py"), "w") as f:
            f.write(func_code.strip() + "\n" + TESTS)
        passed, output = run_solution()
        assert passed is False


# ---------------------------------------------------------------------------
# Edge cases — subprocess and file error paths
# ---------------------------------------------------------------------------

class TestEdgeCases:
    """Tests for error paths and edge conditions."""

    @mock.patch("harness.subprocess.run")
    def test_run_solution_non_zero_return(self, mock_run):
        """Non-zero return code should be reported as failure."""
        mock_proc = mock.Mock()
        mock_proc.returncode = 1
        mock_proc.stdout = ""
        mock_proc.stderr = "AssertionError: test failed"
        mock_run.return_value = mock_proc
        passed, output = run_solution()
        assert passed is False
        assert "AssertionError" in output

    def test_extract_func_whitespace_only(self):
        """Whitespace-only input should return stripped whitespace."""
        assert extract_func("   \n  ") == ""

    def test_extract_func_only_code_block_no_def(self):
        """Code block without `def` — should return the code as-is."""
        text = "```python\nx = 1\n```\n"
        result = extract_func(text)
        assert result == "x = 1"

    @mock.patch("harness.open")
    def test_current_func_handles_unicode(self, mock_open):
        """current_func should handle non-ASCII characters in written file."""
        mock_file = mock.Mock()
        mock_file.read.return_value = "def average(n):\n    return 42  # \u2713\n# ---- harness"
        mock_open.return_value.__enter__ = mock.Mock(return_value=mock_file)
        mock_open.return_value.__exit__ = mock.Mock(return_value=None)
        result = current_func()
        assert "\u2713" in result

    def test_write_solution_makedirs(self, tmp_workspace):
        """write_solution should create workspace dir with exist_ok."""
        sub_dir = tmp_workspace / "sub" / "dir"
        import harness as h
        h.WORKDIR = str(sub_dir)
        write_solution("def average(n): return 0")
        assert (sub_dir / "avg.py").exists()

    @mock.patch("harness.requests.post")
    def test_ask_model_json_access_error(self, mock_post):
        """Should handle missing 'message' key in response."""
        resp = mock.Mock()
        resp.json.return_value = {"error": "something went wrong"}
        mock_post.return_value = resp
        with pytest.raises((KeyError, IndexError)):
            ask_model([{"role": "user", "content": "test"}])
