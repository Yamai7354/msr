"""The `msr` command. Bootstrap smoke entry only."""

import argparse
import sys
from collections.abc import Sequence

from msr import __version__


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="msr",
        description=(
            "MSR contracts, compiler, coverage, and the canonical store are available. "
            "The staged action gateway is available; atomic action commits are not implemented."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"msr {__version__}",
    )
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("version", help="print the package version")
    commands.add_parser(
        "status",
        help="report bootstrap status without starting a simulation",
    )
    args = parser.parse_args(argv)

    if args.command == "version":
        print(__version__)
        return 0
    if args.command == "status":
        print(
            f"msr {__version__}: contracts, compiler, coverage, and canonical store available; "
            "staged action gateway available; atomic action commits not implemented"
        )
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
