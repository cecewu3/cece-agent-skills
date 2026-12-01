# Practical Word workflows

Adapted from Anthropic's DOCX skill. This edition adds the Python example and separates content verification from visual verification. [Source and changes](../UPSTREAM.md)

## A small report with a retained customer note

The three Python blocks below form one example. Run them in order in an empty task directory with an existing installation of `python-docx` (import name `docx`). They create two sample files with distinct names. For an actual task substitute its content, scope and template.

Create an editable report with a numbered room, an AP count and the owner's own text. Using real paragraph styles lets a Word user navigate by heading.

```python
from pathlib import Path
from docx import Document

source = Path("WLAN sample.docx")
output = Path("WLAN revised.docx")

report = Document()
report.add_heading("WLAN survey", level=1)
report.add_paragraph("Owner note: keep the Friday maintenance window.")
report.sections[0].header.paragraphs[0].text = "Site A | Internal review"
table = report.add_table(rows=2, cols=2)
table.style = "Table Grid"
for cell, label in zip(table.rows[0].cells, ("Room", "Planned APs")):
    cell.paragraphs[0].add_run(label).bold = True
table.cell(1, 0).text = "Lab 204"
quantity = table.cell(1, 1).paragraphs[0].add_run("2")
quantity.bold = True
with source.open("xb") as stream:
    report.save(stream)
```

Change only the quantity in the identified table. A Word run is a span of text with shared formatting. This example has one plain text run in the quantity cell. On a customer's document, first check for fields, drawings, linked text or revision wrappers. Replacing a whole paragraph or cell can discard those elements.

```python
edited = Document(source)
matches = [
    row.cells[1]
    for table in edited.tables
    if len(table.columns) == 2 and table.cell(0, 1).text == "Planned APs"
    for row in table.rows[1:]
    if row.cells[0].text == "Lab 204"
]
if len(matches) != 1:
    raise ValueError("Expected one row for Lab 204")
paragraph = matches[0].paragraphs[0]
if len(paragraph.runs) != 1 or paragraph.text != "2":
    raise ValueError("Quantity changed or uses a different run structure")
paragraph.runs[0].text = "3"
with output.open("xb") as stream:
    edited.save(stream)
```

Read both files independently. Check the preserved customer note, the heading and header, and the changed and original table cells.

```python
for path, expected in ((source, "2"), (output, "3")):
    saved = Document(path)
    assert saved.paragraphs[0].style.name == "Heading 1"
    assert saved.paragraphs[1].text == "Owner note: keep the Friday maintenance window."
    assert saved.sections[0].header.paragraphs[0].text == "Site A | Internal review"
    rows = saved.tables[0].rows
    assert [cell.text for cell in rows[0].cells] == ["Room", "Planned APs"]
    assert [cell.text for cell in rows[1].cells] == ["Lab 204", expected]
    assert rows[1].cells[1].paragraphs[0].runs[0].bold is True
```

The optional `scripts/compare_parts.py` accepts an original and a revised document. Run it using the installed skill directory as the base for the script path, and supply the actual paths to both documents. It lists changed, added and removed package parts. A changed XML part may have harmless serialization differences. Reopen the document to inspect the meaning of any change.

## Layout and fields

- Select the user's page size, margins and orientation. For a new document with docx-js, page measurements use 1,440 DXA per inch. US Letter portrait is 12,240 × 15,840 DXA. With its landscape orientation option, provide the portrait dimensions and let the library swap them.
- With docx-js, align the table grid and individual cell widths, with totals inside the available width. Use clear cell shading for a tint. Use a paragraph border for a dividing rule. Put page breaks inside paragraphs.
- Set built-in heading levels or the proper outline level for a table of contents. Use native numbering for bullets, fields for page numbers, and tab stops for leaders. Refresh and inspect dynamic fields in a compatible editor when the deliverable includes them.
- Keep images at their original aspect ratio and supply an image type to docx-js. Inspect captions and body text at the final page size. An exported PDF is useful for checking wrapping but the editable DOCX remains the requested deliverable.

## Revisions, comments and complex templates

Read an original, markup and accepted view when the change history matters. Normal paragraph APIs may omit inserted/deleted text. To redline in Word-compatible software, enable Track Changes, change only the requested text and reopen in All Markup. Reopen the existing comments pane and confirm the new comment selects the intended words. Leave other authors' comments and revision decisions intact.

For a targeted Open XML edit, work on a new package. Read only the required parts, retain relationships and content types, and copy unrelated parts intact. A phrase can span differently formatted `w:r` elements. Match its visible context and preserve run formatting and fields. Direct text substitution in serialized XML is unreliable.

An insertion wraps runs in `w:ins`. A deletion wraps the old runs in `w:del` and stores deleted text in `w:delText`. Use distinct revision IDs and the correct author and date. Deleting a paragraph may also need a deleted paragraph mark in its properties, which joins it to the following paragraph when accepted. Check both views for unexpected blank list items. A comment needs a comments part with a relationship and matching range start, range end and reference in the document. Preserve the additional ID and relationship parts of existing threaded comments.

For content controls, text boxes, embedded charts, digital signatures or macros, check that the chosen editor supports the features present. Prefer the original editor's native workflow when a library would flatten or drop them. Editing invalidates digital signatures; handle signed or macro-enabled sources according to the requested output and disclose consequential format changes.
