"""Use UTF-8 for CLI reports and diagnostics, including redirected output."""

import sys


def configure_output():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
