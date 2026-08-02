"""CLI interface for mini-harness.

Uses argparse subcommands to dispatch between demo modes.
Imported by main.py; the cli module owns all argument parsing.
"""

from __future__ import annotations

import argparse
import sys

from typing import Callable

from harness import demo_loop, demo_single


def _build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser with subcommands.

    Returns:
        Configured ArgumentParser with 'single' and 'loop' subcommands.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="harness",
        description=(
            "mini-harness: why a model needs a harness.\n"
            "Same model, same task, two runs.\n\n"
            "Examples:\n"
            "  python main.py single   # one model call, no verification\n"
            "  python main.py loop     # harness loop with self-correction\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser] = parser.add_subparsers(
        dest="mode", help="demo mode"
    )
    if subparsers is None:
        return parser

    subparsers.add_parser(
        "single",
        help="one model call, no verification",
    )

    loop_parser: argparse.ArgumentParser | None = subparsers.add_parser(
        "loop",
        help="harness loop: gather, act, verify, repeat",
    )
    if loop_parser is not None:
        loop_parser.add_argument(
            "--max-steps",
            type=int,
            default=5,
            help="max number of correction steps (default: 5)",
        )

    return parser


def main() -> int:
    """Parse arguments and dispatch to the appropriate demo.

    Returns:
        Exit code: 0 on success, 1 if no mode specified, 2 on bad args.
    """
    parser: argparse.ArgumentParser = _build_parser()
    args: argparse.Namespace = parser.parse_args()

    if args.mode is None:
        parser.print_help()
        return 1

    if args.mode == "single":
        demo_single()
    elif args.mode == "loop":
        max_steps: int = getattr(args, "max_steps", 5)
        demo_loop(max_steps=max_steps)
    else:
        parser.print_help()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
