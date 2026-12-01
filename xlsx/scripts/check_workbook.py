"""Read saved Excel formulas, error cells and cached results without editing the file."""

import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import sys
from zipfile import BadZipFile


def inspect_workbook(path, load_workbook):
    formula_count = error_count = empty_count = 0
    errors = []
    empty = []
    with ExitStack() as stack:
        formulas = load_workbook(path, read_only=True, data_only=False, keep_links=False)
        stack.callback(formulas.close)
        values = load_workbook(path, read_only=True, data_only=True, keep_links=False)
        stack.callback(values.close)
        for sheet in formulas.worksheets:
            cached = values[sheet.title]
            # Some producers store a placeholder dimension; stream the actual rows.
            sheet.reset_dimensions()
            cached.reset_dimensions()
            for original_row, cached_row in zip(sheet.rows, cached.rows):
                for cell, saved in zip(original_row, cached_row):
                    if saved.data_type == "e":
                        error_count += 1
                        if len(errors) < 25:
                            errors.append([sheet.title, cell.coordinate, saved.value])
                    if cell.data_type == "f":
                        formula_count += 1
                        if saved.value is None or saved.value == "":
                            empty_count += 1
                            if len(empty) < 25:
                                empty.append([sheet.title, cell.coordinate])
    return {
        "status": "REVIEW" if error_count or empty_count else "READBACK_OK",
        "formula_count": formula_count,
        "error_count": error_count,
        "empty_or_missing_cache_count": empty_count,
        "error_examples": errors,
        "empty_cache_examples": empty,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    path = parser.parse_args().workbook
    if path.suffix.lower() not in {".xlsx", ".xlsm", ".xltx", ".xltm"}:
        parser.exit(2, "Use an OOXML workbook. For legacy .xls, use Excel, Calc or a BIFF reader.\n")
    try:
        from openpyxl import load_workbook
        from openpyxl.utils.exceptions import InvalidFileException
    except ImportError:
        parser.exit(2, "This readback requires openpyxl. You can also inspect the workbook in Excel or Calc.\n")
    try:
        report = inspect_workbook(path, load_workbook)
    except (OSError, BadZipFile, InvalidFileException, SyntaxError, KeyError, ValueError, TypeError) as exc:
        parser.exit(2, f"Could not read workbook: {exc}\n")
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "READBACK_OK" else 1


if __name__ == "__main__":
    sys.exit(main())
