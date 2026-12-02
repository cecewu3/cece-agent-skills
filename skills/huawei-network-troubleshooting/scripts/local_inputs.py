"""Read a bounded, user-selected set of local text inputs for offline review."""
from __future__ import annotations

import os
from pathlib import Path
from typing import BinaryIO, Iterator


MAX_BYTES = 64 * 1024 * 1024
MAX_FILES = 128
MAX_ENTRIES = 4096
MAX_LINES = 200_000
MAX_LINE_BYTES = 32_768


def select_files(target: Path, suffixes: set[str]) -> list[Path]:
    if target.is_symlink():
        raise ValueError("Input is a link")
    if target.is_file() and target.suffix.lower() in suffixes:
        return [target]
    if not target.is_dir():
        raise ValueError("Unsupported input")

    results = []
    entries = 0

    def on_error(error: OSError) -> None:
        raise error

    for directory, subdirs, files in os.walk(target, onerror=on_error):
        entries += len(subdirs) + len(files)
        if entries > MAX_ENTRIES:
            raise ValueError("Directory is too large")
        for name in sorted(subdirs + files):
            path = Path(directory) / name
            if path.is_symlink():
                raise ValueError("Directory contains a link")
        for name in files:
            path = Path(directory) / name
            if path.suffix.lower() in suffixes and path.is_file():
                results.append(path)
                if len(results) > MAX_FILES:
                    raise ValueError("Too many files")
    return sorted(results)


class ReadBudget:
    def __init__(self) -> None:
        self.remaining = MAX_BYTES
        self.lines = 0
        self.sources = 0

    def read_lines(self, stream: BinaryIO) -> Iterator[str]:
        self.sources += 1
        if self.sources > MAX_FILES:
            raise ValueError("Too many sources")
        first_line = True
        while True:
            data = stream.readline(min(self.remaining + 1, MAX_LINE_BYTES + 1))
            if not data:
                return
            self.remaining -= len(data)
            self.lines += 1
            if self.remaining < 0 or len(data) > MAX_LINE_BYTES or self.lines > MAX_LINES:
                raise ValueError("Input exceeds read limits")
            if b"\x00" in data:
                raise ValueError("Binary text input")
            yield data.decode("utf-8-sig" if first_line else "utf-8")
            first_line = False


def write_new(path: str, contents: str) -> None:
    target = Path(path).expanduser()
    output = target.open("x", encoding="utf-8")
    try:
        with output:
            output.write(contents)
    except OSError:
        target.unlink()
        raise
