# -*- coding: utf-8 -*-
"""Minimal CLI stub (full surface arrives with module M2).

Kept so that ``pip install -e .`` exposes a working ``packforge``
entry point from day one; it answers ``--version`` and exits cleanly.
"""
from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="packforge",
        description="Build, validate, test, compile and package agent skill packs.",
    )
    parser.add_argument("--version", action="store_true",
                        help="print the packforge version and exit")
    args = parser.parse_args(argv)

    if args.version:
        from . import __version__
        print(f"packforge {__version__}")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
