"""main.py -- clean entry point for mini-harness.

Delegates all CLI logic to cli.main(). No argument spoofing,
no subprocesses, no hacky argument forwarding.
"""

from __future__ import annotations

from cli import main as _main


if __name__ == "__main__":
    raise SystemExit(_main())
