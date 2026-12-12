#!/usr/bin/env python3
"""Offline check for the packaged tool and sample. Never executes the candidate."""
import argparse
import ast
import importlib.util
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if sys.version_info < (3, 8):
        parser.error("Python 3.8+ required")
    try:
        ast.parse((root / "scripts/topology.py").read_text(encoding="utf-8"))
        if not (root / "assets/links.csv").is_file():
            parser.error("Missing bundled sample")
    except (OSError, SyntaxError, UnicodeError):
        parser.error("Incomplete tool, review the package before reinstalling")
    print("READY: local interpreter and bundled files checked.")


if __name__ == "__main__":
    main()
