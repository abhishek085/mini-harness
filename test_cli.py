"""Tests for the refactored mini-harness CLI."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

PROJECT_ROOT: Path = Path(__file__).parent


class TestCli(unittest.TestCase):
    """Tests for cli.py -- argparse subcommand dispatch."""

    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "cli.py"] + list(args),
            capture_output=True, text=True, timeout=10,
            cwd=PROJECT_ROOT,
        )

    def test_cli_main_no_args(self) -> None:
        """No args should print help and return 1."""
        result: subprocess.CompletedProcess[str] = self._run_cli()
        self.assertEqual(result.returncode, 1)
        self.assertIn("harness", result.stdout.lower())

    def test_cli_main_invalid_mode(self) -> None:
        """Invalid subcommand should print error with choices."""
        result: subprocess.CompletedProcess[str] = self._run_cli("invalid")
        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid choice", result.stderr)

    def test_cli_main_loop_help(self) -> None:
        """Loop subcommand --help should work."""
        result: subprocess.CompletedProcess[str] = self._run_cli("loop", "--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--max-steps", result.stdout)


class TestMain(unittest.TestCase):
    """Tests for main.py -- clean entry point."""

    def _run_main(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "main.py"] + list(args),
            capture_output=True, text=True, timeout=10,
            cwd=PROJECT_ROOT,
        )

    def test_main_no_args(self) -> None:
        """No args should print help and return 1."""
        result: subprocess.CompletedProcess[str] = self._run_main()
        self.assertEqual(result.returncode, 1)

    def test_main_invalid_mode(self) -> None:
        """Invalid subcommand should return 2 (argparse default)."""
        result: subprocess.CompletedProcess[str] = self._run_main("invalid")
        self.assertEqual(result.returncode, 2)

    def test_main_loop_help(self) -> None:
        """Loop subcommand --help should work."""
        result: subprocess.CompletedProcess[str] = self._run_main("loop", "--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--max-steps", result.stdout)


class TestHarness(unittest.TestCase):
    """Tests for harness.py -- old sys.argv hack removed."""

    def test_harness_no_args(self) -> None:
        """harness.py without args should import cleanly (no __main__)."""
        result: subprocess.CompletedProcess[str] = subprocess.run(
            [sys.executable, "harness.py"],
            capture_output=True, text=True, timeout=10,
            cwd=PROJECT_ROOT,
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")

    def test_harness_no_sys_argv_in_main(self) -> None:
        """harness.py should NOT have sys.argv[1] handling."""
        content: str = (PROJECT_ROOT / "harness.py").read_text()
        self.assertNotIn('if __name__ == "__main__":', content)
        self.assertNotIn('sys.argv[1]', content)


class TestIntegration(unittest.TestCase):
    """Integration: main.py correctly delegates to cli.py."""

    def test_main_imports_cli(self) -> None:
        """main.py should import and call cli.main()."""
        content: str = (PROJECT_ROOT / "main.py").read_text()
        self.assertIn("from cli import main", content)

    def test_cli_imports_harness(self) -> None:
        """cli.py should import from harness."""
        content: str = (PROJECT_ROOT / "cli.py").read_text()
        self.assertIn("from harness import", content)
        self.assertIn("demo_loop", content)
        self.assertIn("demo_single", content)

    def test_main_delegates_to_cli(self) -> None:
        """main.py should call cli.main(), not manipulate sys.argv."""
        content: str = (PROJECT_ROOT / "main.py").read_text()
        self.assertNotIn("sys.argv", content)


if __name__ == "__main__":
    unittest.main()
