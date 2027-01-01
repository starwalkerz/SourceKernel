
"""
Command-line interface for SourceKernel.

The CLI exposes deterministic, provider-independent
information about the SourceKernel core.

It does not discover providers, load external adapters,
establish connections, or acquire external data.
"""

from __future__ import annotations

import argparse
import sys

from collections.abc import Sequence

from .capabilities import Capability


def _build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""

    parser = argparse.ArgumentParser(
        prog="sourcekernel",
        description=(
            "A minimal, provider-neutral external data "
            "acquisition and observation utility."
        ),
    )

    subparsers = parser.add_subparsers(
        dest="command",
    )

    subparsers.add_parser(
        "capabilities",
        help="List supported source operation capabilities.",
        description=(
            "Display the capability vocabulary supported "
            "by SourceKernel."
        ),
    )

    return parser


def _list_capabilities() -> int:
    """Print capabilities in their declared enum order."""

    for capability in Capability:
        sys.stdout.write(capability.value + "\n")

    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """
    Execute the SourceKernel command-line interface.

    Args:
        argv: Optional command-line arguments.
              When omitted, process arguments are used.

    Returns:
        Process exit status.
    """

    parser = _build_parser()
    arguments = parser.parse_args(argv)

    if arguments.command is None:
        parser.print_help()
        return 0

    if arguments.command == "capabilities":
        return _list_capabilities()

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
