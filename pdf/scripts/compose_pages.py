"""Merge ordinary page documents in order or extract an inclusive range from one PDF."""

import argparse
from contextlib import ExitStack
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="a new PDF path")
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--range", type=int, nargs=2, metavar=("FIRST", "LAST"), dest="selection")
    args = parser.parse_args()
    if args.selection and len(args.inputs) != 1:
        parser.error("--range applies to exactly one input")
    try:
        from pypdf import PdfReader, PdfWriter
        from pypdf.errors import PyPdfError
    except ImportError:
        parser.exit(2, "This command needs pypdf. Use the page organizer in your PDF editor instead.\n")
    try:
        with ExitStack() as stack:
            writer = PdfWriter()
            stack.callback(writer.close)
            for path in args.inputs:
                reader = PdfReader(stack.enter_context(path.open("rb")))
                first, last = args.selection or (1, len(reader.pages))
                if not 1 <= first <= last <= len(reader.pages):
                    parser.error(f"invalid page range for {path} ({len(reader.pages)} pages)")
                writer.append(reader, pages=(first - 1, last))
            target = args.output.open("xb")
            try:
                with target:
                    writer.write(target)
            except BaseException:
                args.output.unlink(missing_ok=True)
                raise
    except (OSError, PyPdfError, ValueError) as exc:
        parser.exit(2, f"Could not compose PDF: {exc}\n")


if __name__ == "__main__":
    main()
