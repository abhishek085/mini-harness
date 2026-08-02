"""Root cli.py -- backward-compat shim.

Delegates to mini_harness.cli.main().
Old code that does ``from cli import main`` still works.
"""

from __future__ import annotations

from mini_harness.cli import main as _main  # noqa: F401
