"""Exercise portable Office skill entry points with small synthetic WLAN documents."""

from importlib.util import find_spec
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile


SKILLS = Path(__file__).resolve().parents[1] / "skills"


def installed_module(name):
    # The skill directories docx/ and pptx/ also resolve as namespace packages.
    spec = find_spec(name)
    return spec is not None and spec.origin is not None


def run_helper(directory, script, *args):
    return subprocess.run([sys.executable, "-B", str(SKILLS / script), *map(str, args)],
                          cwd=directory, capture_output=True, encoding="utf-8", timeout=60)


class OfficeSkills(unittest.TestCase):
    @unittest.skipUnless(installed_module("docx"), "the documented Word workflow requires python-docx")
    def test_documented_word_edit_changes_only_the_selected_cell(self):
        guide = (SKILLS / "docx/references/word-workflows.md").read_text(encoding="utf-8")
        examples = re.findall(r"^```python\n(.*?)^```$", guide, re.MULTILINE | re.DOTALL)
        self.assertEqual(len(examples), 3)
        with TemporaryDirectory() as temp:
            folder = Path(temp) / "验收 文档"
            folder.mkdir()
            source, revised = folder / "WLAN sample.docx", folder / "WLAN revised.docx"
            # Record the source after the documented creation step, before editing.
            demo = "\n".join([examples[0], "_test_before = source.read_bytes()", *examples[1:],
                              "assert source.read_bytes() == _test_before"])
            ran = subprocess.run([sys.executable, "-B", "-c", demo], cwd=folder,
                                 capture_output=True, encoding="utf-8", timeout=60)
            self.assertEqual(ran.returncode, 0, ran.stderr)
            compared = run_helper(folder, "docx/scripts/compare_parts.py", source, revised)
            self.assertEqual(compared.returncode, 0, compared.stderr)
            self.assertEqual(compared.stdout.splitlines(), ["changed: word/document.xml"])
            word = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            for path, planned in [(source, "2"), (revised, "3")]:
                with ZipFile(path) as package:
                    doc = ET.fromstring(package.read("word/document.xml"))
                    table = doc.find(".//w:tbl", word)
                    rows = table.findall("w:tr", word)
                    self.assertEqual([c.findtext(".//w:t", namespaces=word) for c in rows[1].findall("w:tc", word)],
                                     ["Lab 204", planned])
                    self.assertIsNotNone(rows[1].findall("w:tc", word)[1].find(".//w:rPr/w:b", word))
                    self.assertEqual(table.find("w:tblPr/w:tblStyle", word).get(f"{{{word['w']}}}val"), "TableGrid")

    @unittest.skipUnless(installed_module("openpyxl"), "workbook checks require openpyxl")
    def test_formula_readback_distinguishes_calculated_and_missing_values(self):
        from openpyxl import Workbook, load_workbook

        with TemporaryDirectory() as temp:
            folder = Path(temp) / "无线 预算"
            folder.mkdir()
            original, cached = folder / "原始.xlsx", folder / "已计算.xlsx"
            book = Workbook()
            sheet = book.active
            sheet.title = "PoE"
            sheet.append(["区域", "AP 台数", "每台功耗 W", "总功耗 W"])
            sheet.append(["会议室", 3, 18, "=B2*C2"])
            book.save(original)
            book.close()
            before = original.read_bytes()

            # openpyxl writes formulas without a cached result. Set the independently
            # calculated result in a separate fixture, as a spreadsheet engine would.
            ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
            with ZipFile(original) as source, ZipFile(cached, "w") as output:
                for member in source.infolist():
                    data = source.read(member)
                    if member.filename == "xl/worksheets/sheet1.xml":
                        xml = ET.fromstring(data)
                        cell = xml.find(f".//{ns}c[@r='D2']")
                        self.assertEqual(cell.findtext(ns + "f"), "B2*C2")
                        cell.find(ns + "v").text = str(3 * 18)
                        data = ET.tostring(xml, encoding="utf-8")
                    output.writestr(member, data)
            cached_before = cached.read_bytes()

            for path, code, expected, missing in [(original, 1, "REVIEW", 1), (cached, 0, "READBACK_OK", 0)]:
                with self.subTest(workbook=path.name):
                    checked = run_helper(folder, "xlsx/scripts/check_workbook.py", path)
                    self.assertEqual(checked.returncode, code, checked.stderr)
                    report = json.loads(checked.stdout)
                    self.assertEqual(report["status"], expected)
                    self.assertEqual(report["formula_count"], 1)
                    self.assertEqual(report["empty_or_missing_cache_count"], missing)
                    self.assertEqual(report["error_count"], 0)
            self.assertEqual(original.read_bytes(), before)
            self.assertEqual(cached.read_bytes(), cached_before)
            values = load_workbook(cached, read_only=True, data_only=True)
            try:
                room, quantity, watts, total = list(values["PoE"].values)[1]
                self.assertEqual((room, total), ("会议室", quantity * watts))
            finally:
                values.close()

    @unittest.skipUnless(installed_module("pptx"), "presentation checks require python-pptx")
    def test_targeted_slide_edit_preserves_template_layout_and_notes(self):
        from pptx import Presentation
        from pptx.util import Inches

        with TemporaryDirectory() as temp:
            folder = Path(temp) / "网络 评审"
            folder.mkdir()
            original, output = folder / "底稿.pptx", folder / "评审.pptx"
            deck = Presentation()
            slide = deck.slides.add_slide(deck.slide_layouts[6])
            shape = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(5), Inches(1))
            shape.name = "WLAN status"
            text = shape.text_frame.paragraphs[0]
            status = text.add_run()
            status.text = "5 GHz 待核验"
            status.font.bold = True
            text.add_run().text = "；一期两个 AP"
            slide.notes_slide.notes_text_frame.text = "仅限 Planner 仿真，未做现场测量。"
            second = deck.slides.add_slide(deck.slide_layouts[6])
            second.shapes.add_textbox(Inches(1), Inches(1), Inches(4), Inches(1)).text = "5 GHz 待核验"
            deck.save(original)
            before = original.read_bytes()
            args = [original, output, "--slide", "1", "--shape", shape.name,
                    "--old", status.text, "--new", "5 GHz 已仿真"]
            edited = run_helper(folder, "pptx/scripts/edit_text.py", *args)
            self.assertEqual(edited.returncode, 0, edited.stderr)
            result = Presentation(output)
            revised = result.slides[0].shapes[0]
            self.assertEqual(revised.text, "5 GHz 已仿真；一期两个 AP")
            self.assertTrue(revised.text_frame.paragraphs[0].runs[0].font.bold)
            self.assertEqual((revised.left, revised.width), (shape.left, shape.width))
            self.assertEqual(result.slides[0].notes_slide.notes_text_frame.text, slide.notes_slide.notes_text_frame.text)
            self.assertEqual(result.slides[1].shapes[0].text, "5 GHz 待核验")
            extracted = run_helper(folder, "pptx/scripts/slide_text.py", output)
            self.assertEqual(extracted.returncode, 0, extracted.stderr)
            self.assertIn("5 GHz 已仿真", extracted.stdout)
            self.assertIn("仅限 Planner 仿真，未做现场测量。", extracted.stdout)
            saved = output.read_bytes()
            self.assertNotEqual(run_helper(folder, "pptx/scripts/edit_text.py", *args).returncode, 0)
            self.assertEqual(output.read_bytes(), saved)
            self.assertEqual(original.read_bytes(), before)
