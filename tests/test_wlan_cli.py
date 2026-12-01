import importlib.util
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree
from zipfile import ZipFile


SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "huawei-wlan-planner" / "scripts"


def run_cli(directory, script, *arguments):
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPTS / script), *arguments],
        cwd=directory, env=dict(os.environ, PYTHONIOENCODING="cp1252", XDG_CACHE_HOME=str(directory)),
        capture_output=True, encoding="utf-8", timeout=60,
    )


class WlanCliTests(unittest.TestCase):
    def test_font_remap_preserves_input_and_existing_destination(self):
        source = (
            b"0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1024\n0\nENDSEC\n"
            b"0\nSECTION\n2\nTABLES\n0\nTABLE\n2\nSTYLE\n"
            b"0\nSTYLE\n2\nHZ\n70\n0\n3\nold.shx\n0\nENDTAB\n0\nENDSEC\n0\nEOF\n"
        )
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            original, output = directory / "原图.dxf", directory / "副本.dxf"
            original.write_bytes(source)
            (directory / "new.shx").write_bytes(b"AutoCAD-86 unifont 1.0\r\n\x1aX")
            args = [original.name, output.name, "--style", "HZ", "--slot", "primary",
                    "--from-shx", "old.shx", "--to-shx", "new.shx"]
            result = run_cli(directory, "remap_dxf_font.py", *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["目标字体"], "new.shx")
            self.assertEqual(original.read_bytes(), source)
            self.assertEqual(output.read_bytes(), source.replace(b"old.shx", b"new.shx"))
            output.write_bytes(b"existing")
            retry = run_cli(directory, "remap_dxf_font.py", *args)
            self.assertEqual(retry.returncode, 2)
            self.assertIn("输出已存在", retry.stderr)
            self.assertEqual(output.read_bytes(), b"existing")

    @unittest.skipUnless(importlib.util.find_spec("ezdxf"), "floorplan requires ezdxf")
    def test_floorplan_writes_both_outputs_and_reports_success(self):
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            source = directory / "平面.json"
            source.write_text(json.dumps({
                "units": "m", "exterior_material": "brick", "outline": [[0, 0], [2, 0], [2, 1], [0, 1]],
            }), encoding="utf-8")
            result = run_cli(directory, "make_floorplan.py", source.name, "输出")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("4 条墙线", result.stdout)
            output = directory / "输出"
            preview = ElementTree.parse(output / "preview.svg")
            self.assertEqual(len(preview.findall(".//{http://www.w3.org/2000/svg}line")), 4)
            inventory = run_cli(directory, "inspect_dxf.py", output / "walls.dxf")
            self.assertEqual(inventory.returncode, 0, inventory.stderr)
            self.assertEqual(json.loads(inventory.stdout)["insunits"], 4)

    def test_export_partial_status_is_readable_json(self):
        doc = BytesIO()
        with ZipFile(doc, "w") as archive:
            archive.writestr("word/document.xml", "<document/>")
        with TemporaryDirectory() as temp:
            path = Path(temp) / "核对.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("工程_20261201120000000_网规报告.docx", doc.getvalue())
            result = run_cli(temp, "audit_export.py", path.name)
            self.assertEqual(result.returncode, 1, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["工程名（来自导出文件名）"], "工程")
            self.assertEqual(report["读取状态"], "PARTIAL")


if __name__ == "__main__":
    unittest.main()
