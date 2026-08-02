"""Allow running mini-harness via `python -m mini_harness`."""

import sys

from cli import main

if __name__ == "__main__":
    raise SystemExit(main())
