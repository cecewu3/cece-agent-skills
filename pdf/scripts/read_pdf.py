"""Read PDF text and optional tables with 1-based page provenance."""

import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--first", type=int, default=1, help="first page (inclusive)")
    parser.add_argument("--last", type=int, help="last page (inclusive)")
    parser.add_argument("--tables", action="store_true", help="also extract tables with pdfplumber")
    args = parser.parse_args()
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
        if args.tables:
            import pdfplumber
    except ImportError as exc:
        parser.exit(2, f"Missing PDF reader dependency: {exc}. Use an available PDF viewer or Poppler.\n")

    try:
        with ExitStack() as stack:
            source = stack.enter_context(args.input.open("rb"))
            reader = PdfReader(source)
            page_count = len(reader.pages)
            last = page_count if args.last is None else args.last
            if not 1 <= args.first <= last <= page_count:
                parser.error(f"page range must be within 1..{page_count}")
            table_reader = stack.enter_context(pdfplumber.open(args.input)) if args.tables else None
            pages = []
            for number in range(args.first, last + 1):
                page = {"number": number, "text": reader.pages[number - 1].extract_text() or ""}
                if table_reader is not None:
                    page["tables"] = table_reader.pages[number - 1].extract_tables()
                pages.append(page)
        json.dump({"page_count": page_count, "pages": pages}, sys.stdout, ensure_ascii=False)
        print()
    except (OSError, PyPdfError, ValueError) as exc:
        parser.exit(2, f"Could not read PDF: {exc}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
