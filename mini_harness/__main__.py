"""Allow running mini-harness via `python -m mini_harness`."""

from __future__ import annotations

import sys

from mini_harness.cli import main as _main


if __name__ == "__main__":
    raise SystemExit(_main())
