"""main.py -- clean entry point for mini-harness.

Delegates all CLI logic to cli.main(). No argument spoofing,
no subprocesses, no hacky argument forwarding.
"""

from cli import main

if __name__ == "__main__":
    raise SystemExit(main())
