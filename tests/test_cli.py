"""Tests for the refactored mini-harness CLI."""

import subprocess
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent


class TestCli(unittest.TestCase):
    """Tests for cli.py -- argparse subcommand dispatch."""

    def _run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "mini_harness.cli"] + list(args),
            capture_output=True, text=True, timeout=10,
            cwd=PROJECT_ROOT,
        )

    def test_cli_main_no_args(self):
        """No args should print help and return 1."""
        result = self._run_cli()
        self.assertEqual(result.returncode, 1)
        self.assertIn("harness", result.stdout.lower())

    def test_cli_main_invalid_mode(self):
        """Invalid subcommand should print error with choices."""
        result = self._run_cli("invalid")
        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid choice", result.stderr)

    def test_cli_main_loop_help(self):
        """Loop subcommand --help should work."""
        result = self._run_cli("loop", "--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--max-steps", result.stdout)

    def test_cli_main_single_help(self):
        """Single subcommand --help should work."""
        result = self._run_cli("single", "--help")
        self.assertEqual(result.returncode, 0)


class TestPackageMain(unittest.TestCase):
    """Tests for mini_harness.__main__ -- package module entry point."""

    def _run_package(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "mini_harness"] + list(args),
            capture_output=True, text=True, timeout=10,
            cwd=PROJECT_ROOT,
        )

    def test_package_no_args(self):
        """No args should print help and return 1."""
        result = self._run_package()
        self.assertEqual(result.returncode, 1)
        self.assertIn("harness", result.stdout.lower())

    def test_package_loop_help(self):
        """Loop subcommand --help should work."""
        result = self._run_package("loop", "--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--max-steps", result.stdout)

    def test_package_single_help(self):
        """Single subcommand --help should work."""
        result = self._run_package("single", "--help")
        self.assertEqual(result.returncode, 0)


class TestHarnessLibrary(unittest.TestCase):
    """Tests for harness.py -- pure library module."""

    def test_harness_no_args(self):
        """harness.py should import cleanly (no __main__)."""
        result = subprocess.run(
            [sys.executable, "mini_harness/harness.py"],
            capture_output=True, text=True, timeout=10,
            cwd=PROJECT_ROOT,
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")

    def test_harness_no_sys_argv_in_main(self):
        """harness.py should NOT have sys.argv[1] handling."""
        content = (PROJECT_ROOT / "mini_harness" / "harness.py").read_text()
        self.assertNotIn('if __name__ == "__main__":', content)
        self.assertNotIn('sys.argv[1]', content)


class TestIntegration(unittest.TestCase):
    """Integration: package CLI correctly delegates to harness functions."""

    def test_cli_imports_harness(self):
        """cli.py should import from mini_harness.harness."""
        content = (PROJECT_ROOT / "mini_harness" / "cli.py").read_text()
        self.assertIn("from mini_harness.harness import", content)
        self.assertIn("demo_loop", content)
        self.assertIn("demo_single", content)

    def test_package_imports_cli(self):
        """__main__.py should import from mini_harness.cli."""
        content = (PROJECT_ROOT / "mini_harness" / "__main__.py").read_text()
        self.assertIn("from mini_harness.cli import", content)

    def test_no_sys_argv_manipulation(self):
        """No file should manipulate sys.argv for argument spoofing."""
        for f in ["mini_harness/cli.py", "mini_harness/__main__.py"]:
            content = (PROJECT_ROOT / f).read_text()
            self.assertNotIn("sys.argv[1:]", content)
            self.assertNotIn("sys.argv = ", content)


if __name__ == "__main__":
    unittest.main()
