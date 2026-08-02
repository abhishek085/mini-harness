"""Allow running mini-harness via `python -m mini_harness`."""

from __future__ import annotations

import sys

from mini_harness.harness import demo_loop, demo_single


def _main() -> int:
    """Parse mode from CLI args and dispatch.

    Returns:
        Exit code: 0 on success, 1 on invalid mode.
    """
    mode: str = sys.argv[1] if len(sys.argv) > 1 else "loop"
    if mode == "single":
        demo_single()
    elif mode == "loop":
        demo_loop()
    else:
        print("Usage: python -m mini_harness [single|loop]")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
