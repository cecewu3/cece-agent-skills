# Workbook creation, editing and analysis

This offline guide adapts the model-authoring guidance in Anthropic's Excel skill to the spreadsheet engines available on the user's system. [Original English guide](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/xlsx/SKILL.md)

## Inputs, formulas and presentation

- Match the user's requested workbook, sheet names, headers, types, units and calculations. Preserve conventions in an existing template. Keep an original copy and work in a new file. For a new fill-in workbook, provide a short input legend and clearly labeled sample row when useful.
- Record sourced numbers and model assumptions beside the inputs or in cell comments. Keep formulas editable. A price change in an input cell should flow through line items and totals. Test a small section with known inputs before filling down or across. Set the numeric format explicitly on derived cells.
- For financial models, label every amount with its actual currency and scale. Store percentages as fractions, use consistent formats for negatives and zeros, and guard undefined denominators according to the model's rules. Use accessible labels for inputs even when an existing professional model also uses colors. Common conventions use blue for inputs, black for calculations, green for cross-sheet links, red for external links, and a yellow fill for scenario assumptions.
- Prefer functions supported by the recipient's calculation engine. Functions such as SUMIFS, INDEX and MATCH travel widely. Newer dynamic-array functions may need targeted Excel versions, correct OOXML prefixes and spill metadata. Verify the actual file in the target application if the request requires such functions.
- For data analysis on plain tables, pandas can read data and write fresh workbooks. For targeted edits, openpyxl retains formulas when loaded with its default `data_only=False`. A values-only load is a read-only source for comparing caches. A new save by openpyxl may clear formula caches throughout the workbook.
- Write merged cells through the top-left anchor. Preserve formatted rich text using a compatible openpyxl version and its `rich_text=True` option when necessary. For a simple macro-enabled file, `keep_vba=True` is necessary to retain the VBA content on an openpyxl round trip, but gives no assurance about digital signatures, shapes, slicers or complex features. Use a suitable native editor and compare those elements before delivery.
- Use unique table headers and valid names, quoting and number formats. Follow the original font and chart conventions. For charts created with openpyxl, set title/legend overlays, axis visibility and rounded corners explicitly when the target renderer needs them. With a date axis, ensure its cross-axis ID matches the actual axis. Render the chart in the delivery application at a readable size.

## WLAN equipment budget

For a new `Budget` sheet, enter these sample inputs. State the currency and that the prices are illustrative. On an actual project, replace these with approved quantities and unit quotes.

| Row | A · Item | B · Quantity | C · Unit price (CNY) | D · Amount (CNY) |
| --- | --- | ---: | ---: | --- |
| 1 | Item | Quantity | Unit price (CNY) | Amount (CNY) |
| 2 | Indoor AP | 8 | 1200 | `=B2*C2` |
| 3 | PoE switch | 2 | 2600 | `=B3*C3` |
| 4 | Equipment total | | | `=SUM(D2:D3)` |

Reopen a calculated copy and compare D2, D3 and D4 against 9,600, 5,200 and 14,800 CNY. Check the named currency, item units, range and exclusions (for example tax and installation). Change the AP quantity to 9 in a test copy, recalculate, and verify the total changes to 16,000 CNY. Leave the approved inputs in the delivered file.

## Formula and cached-value verification

1. Inspect an immutable working copy. One read with `load_workbook(..., data_only=False)` exposes the formulas. A second read with `data_only=True` exposes previously saved results. A read-only report can be generated using `python scripts/check_workbook.py workbook.xlsx` from the skill folder. The report scans worksheet cells, counts errors including literal Excel errors, and lists up to 25 examples per issue. The exit status reflects that scan.
2. A cached number can be stale or be a writer's placeholder, including zero. A missing cached value can also mean the formula deliberately returned an empty string. Recalculate changed models in the user's compatible spreadsheet application, save a new copy, then repeat the scan. Separately verify numeric expectations and intended dependencies. Check whether an error was already present in the original before classifying it.
3. When the available engine cannot evaluate a required function, external reference, or dependent formula, identify its cell and explain the missing verification. Keep formulas intact. If source data is a legacy BIFF workbook, use a format-compatible reader or the native application, check the original sheet names and totals, and verify the same totals after any conversion.

For the simple budget above, an agent with an existing LibreOffice CLI can save a recalculated copy without macros. From the directory containing the newly created `budget.xlsx`, create a fresh, empty `calculated` directory, then run:

```sh
soffice --headless --convert-to xlsx --outdir calculated budget.xlsx
```

Use the installed executable's full path if necessary. Open `calculated/budget.xlsx`, confirm the formulas survived, and compare the three cached amounts against the expectations above. Use the recipient's native editor for existing workbooks with features that the converter may rewrite.
