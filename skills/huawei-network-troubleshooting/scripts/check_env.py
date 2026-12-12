#!/usr/bin/env python3
"""Check the bundled CLI and optional input using only local file metadata."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

from local_inputs import select_files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diag", dest="input", help="Optional local input file or directory.")
    args = parser.parse_args()
    if sys.version_info < (3, 8) or not Path(__file__).with_name("parse_diag.py").is_file():
        print("BLOCKED: requires Python 3.8+ and the bundled CLI.")
        return 1
    if args.input:
        try:
            files = select_files(Path(args.input).expanduser(), {".txt", ".log", ".cfg", ".diag", ".gz", ".zip"})
            if not files:
                raise ValueError("No files")
        except (OSError, ValueError):
            print("BLOCKED: no supported input, a link, or an unreadable directory.")
            return 1
        print(f"Supported local input files: {len(files)}")
    print("READY: local checks passed.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
