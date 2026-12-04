from io import BytesIO
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile


SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "huawei-wlan-planner" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import audit_export


def package(files):
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    stream.seek(0)
    return stream


def report_docx(headers, title=""):
    root = ET.Element(audit_export.W + "document")
    body = ET.SubElement(root, audit_export.W + "body")
    p = ET.SubElement(body, audit_export.W + "p")
    ET.SubElement(p, audit_export.W + "t").text = title
    table = ET.SubElement(body, audit_export.W + "tbl")
    for values in [headers, ("AP-01", "AP", "2")]:
        row = ET.SubElement(table, audit_export.W + "tr")
        for value in values:
            cell = ET.SubElement(row, audit_export.W + "tc")
            ET.SubElement(cell, audit_export.W + "t").text = value
    return package({"word/document.xml": ET.tostring(root, encoding="utf-8")}).getvalue()


STAMP = "20260101000000000"
PNG = b"\x89PNG\r\n\x1a\n"


class ExportAuditTests(unittest.TestCase):
    def test_known_template_still_reads_materials_with_unrelated_attachment(self):
        doc = f"A_{STAMP}_网规报告.docx"
        image = "images/A_5GHz场强.png"
        data = package({"./" + doc: report_docx(("材料名称", "材料类型", "材料数量")),
                        image: PNG, "appendices/manual.docx": b"", "__MACOSX/._" + doc: b""})
        result = audit_export.audit(data)
        self.assertEqual(result["工程名（来自导出文件名）"], "A")
        self.assertEqual(result["DOCX物料表"], [{"材料名称": "AP-01", "材料类型": "AP", "材料数量": "2"}])
        self.assertEqual(result["ZIP内图像"][0]["文件名标注指标"], "场强")
        self.assertEqual(result["读取状态"], "PARTIAL")  # XLS is absent.
        batch = result["导出批次核对"]
        self.assertEqual(batch["状态"], "未知")
        self.assertEqual(batch["网规报告"], {"成员": "./" + doc, "文件名时间戳": STAMP})
        self.assertEqual(batch["物料清单"], {"成员": None, "文件名时间戳": None})

    def test_same_project_reports_matching_or_different_export_timestamps(self):
        doc = f"项目/A_{STAMP}_网规报告.docx"
        for stamp, expected in [(STAMP, "文件名时间戳一致"), ("20260202000000000", "待复核")]:
            with self.subTest(stamp=stamp):
                xls = f"项目/A_{stamp}_物料清单.xls"
                result = audit_export.audit(package({
                    doc: report_docx(("材料名称", "材料类型", "材料数量")),
                    xls: (SCRIPTS / "fixtures" / "toolcheck.xls").read_bytes(),
                    "项目/images/A_5GHz场强.png": PNG,
                }))
                self.assertEqual(result["导出批次核对"], {
                    "状态": expected,
                    "网规报告": {"成员": doc, "文件名时间戳": STAMP},
                    "物料清单": {"成员": xls, "文件名时间戳": stamp},
                })
                self.assertEqual(result["DOCX物料表"][0]["材料数量"], "2")
                self.assertEqual(result["来源"]["物料清单.xls"], xls)
                self.assertEqual(result["读取状态"], "PARTIAL")  # Probe XLS lacks Planner rows.
                self.assertEqual(result["工程验收状态"], "待核验")

    def test_unknown_labels_and_localized_image_directory(self):
        doc = f"Projekt/A_{STAMP}_Planungsbericht.docx"
        image = "Projekt/Abbildungen/Karte.png"
        data = package({doc: report_docx(("Model", "Type", "Count"), "Huawei WLAN Planner"),
                        image: PNG, "Projekt/notes.txt": b"annotation"})
        result = audit_export.audit(data)
        self.assertEqual(result["读取状态"], "PARTIAL")
        self.assertEqual(result["ZIP成员"], [doc, image, "Projekt/notes.txt"])
        self.assertEqual(result["ZIP内图像"], [{"成员": image, "文件头": "PNG",
                                               "文件名标注频段GHz": [], "文件名标注指标": None}])
        self.assertNotIn("DOCX物料表", result)
        self.assertNotIn("XLS", result)
        self.assertEqual(result["待核对表头"][doc][0]["原始单元格"], ["Model", "Type", "Count"])

    def test_timestamped_english_report_and_unknown_workbook(self):
        doc = f"demo_{STAMP}_Planning Report.docx"
        xls = f"demo_{STAMP}_Materials.xls"
        result = audit_export.audit(package({doc: report_docx(("Model", " Count ", "Unit")),
                                              xls: (SCRIPTS / "fixtures" / "toolcheck.xls").read_bytes()}))
        self.assertEqual(result["读取状态"], "PARTIAL")
        self.assertEqual(result["待核对表头"][doc][0]["原始单元格"], ["Model", " Count ", "Unit"])
        self.assertEqual(result["待核对表头"][doc][0]["依据"], "首个非空行（候选）")
        if xls in result["待核对表头"]:
            self.assertEqual(result["待核对表头"][xls][0]["工作表"], "Probe")
            self.assertEqual(result["待核对表头"][xls][0]["原始单元格"], ["channel"])
        self.assertNotIn("XLS", result)

    def test_unknown_headers_in_known_filenames_are_partial(self):
        doc = f"A_{STAMP}_网规报告.docx"
        xls = f"A_{STAMP}_物料清单.xls"
        result = audit_export.audit(package({doc: report_docx(("Model", "Type", "Count")),
                                             xls: (SCRIPTS / "fixtures" / "toolcheck.xls").read_bytes(),
                                             "images/AP.png": PNG}))
        self.assertEqual(result["DOCX物料表"], [])
        self.assertEqual(result["读取状态"], "PARTIAL")
        self.assertTrue(any("未识别到中文物料表" in note for note in result["限制"]))
        if "XLS" in result:
            self.assertEqual(result["XLS"]["射频记录"], [])
            self.assertEqual(result["待核对表头"][xls][0]["原始单元格"], ["channel"])
            self.assertTrue(any("未识别到射频设置行" in note for note in result["限制"]))

    def test_explicit_inventory_does_not_infer_sources_or_read_tables(self):
        names = {"Planeacion.docx": b"not opened", "Mapas/Uno.png": PNG}
        with self.assertRaises(ValueError):
            audit_export.audit(package(names))
        result = audit_export.audit(package(names), inventory_only=True)
        self.assertEqual(result["读取状态"], "PARTIAL")
        self.assertEqual(result["ZIP成员"], list(names))
        self.assertEqual(result["来源"], {})
        self.assertEqual(result["导出批次核对"]["状态"], "未知")
        self.assertEqual(result["导出批次核对"]["网规报告"], {"成员": "Planeacion.docx", "文件名时间戳": None})
        self.assertEqual(result["工程验收状态"], "待核验")
        self.assertNotIn("待核对表头", result)
        with self.assertRaises(ValueError):
            audit_export.audit(package({"A/Uno.docx": b"", "B/Dos.xls": b""}), inventory_only=True)

    @unittest.skipUnless(find_spec("openpyxl"), "XLSX headers require openpyxl")
    def test_known_report_with_unknown_xlsx_sibling(self):
        from openpyxl import Workbook

        book = Workbook()
        sheet = book.active
        sheet.title = "Matériel"
        sheet.append(["Modèle", "Quantité"])
        sheet.append(["AP-01", 2])
        data = BytesIO()
        book.save(data)
        book.close()
        doc = f"A_{STAMP}_网规报告.docx"
        result = audit_export.audit(package({doc: report_docx(("材料名称", "材料类型", "材料数量")),
                                             "Materials.xlsx": data.getvalue(), "images/map.png": PNG}))
        self.assertEqual(result["读取状态"], "PARTIAL")
        self.assertEqual(result["DOCX物料表"][0]["材料数量"], "2")
        self.assertNotIn("XLS", result)
        self.assertEqual(result["导出批次核对"]["状态"], "未知")
        self.assertEqual(result["导出批次核对"]["物料清单"], {"成员": "Materials.xlsx", "文件名时间戳": None})
        row = result["待核对表头"]["Materials.xlsx"][0]
        self.assertEqual((row["工作表"], row["行"], row["原始单元格"]), ("Matériel", 1, ["Modèle", "Quantité"]))

    def test_candidate_output_is_bounded_and_does_not_scan_data_rows(self):
        first_data = [["AP-01", 5], ["Model", "Count"]]
        wide_header = [["Label " * 24] * 30, ["do not repeat"]]
        headers = []
        audit_export.summarize_xls([("Data", first_data)] + [(str(i), wide_header) for i in range(20)], headers)
        self.assertEqual(len(headers), 16)
        self.assertEqual(headers[0]["工作表"], "0")
        self.assertEqual(len(headers[0]["原始单元格"]), 24)
        self.assertEqual(len(headers[0]["原始单元格"][0]), 120)
        self.assertTrue(headers[0]["已截断"])

    def test_unrelated_zip_and_multiple_projects_are_rejected(self):
        doc = f"A_{STAMP}_网规报告.docx"
        for files in [
            {"report.docx": report_docx(("Model", "Type", "Count")), "images/chart.png": PNG},
            {f"A_{STAMP}_Notes.docx": b"", "images/chart.png": PNG},
            {doc: b"", f"B_{STAMP}_Materials.xls": b""},
            {doc: b"", f"other/A_{STAMP}_物料清单.xls": b""},
            {"A/WLAN Planning Report.docx": b"", "B/WLAN Planning Report.docx": b""},
        ]:
            with self.subTest(names=list(files)), self.assertRaises(ValueError):
                audit_export.audit(package(files))
