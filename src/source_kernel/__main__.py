
"""
Module entry point for SourceKernel.

Allows SourceKernel to be invoked with:

    python -m source_kernel

The command-line implementation resides in cli.py.
This module only delegates execution.
"""

from .cli import main


if __name__ == "__main__":
    raise SystemExit(main())
