"""Exercise the diagram skill's offline entry points on synthetic input."""

import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills" / "arch-diagram"
EXAMPLE = SKILL / "examples" / "branch-review.json"
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "Node.js is needed for the diagram renderer")
class ArchDiagram(unittest.TestCase):
    def run_node(self, script, *args):
        return subprocess.run([NODE, str(SKILL / "scripts" / script), *map(str, args)],
                              check=False, capture_output=True, encoding="utf-8", timeout=30)

    def test_build_and_mermaid_use_the_same_local_spec(self):
        with TemporaryDirectory() as folder:
            directory = Path(folder)
            html = directory / "变更审查.html"
            mermaid = directory / "变更审查.mmd"

            build = self.run_node("build.mjs", EXAMPLE, html, "--theme", "blueprint")
            self.assertEqual(build.returncode, 0, build.stderr)
            page = html.read_text(encoding="utf-8")
            self.assertIn('data-theme="blueprint"', page)
            self.assertIn("Content-Security-Policy", page)
            match = re.search(r'<script id="spec" type="application/json">(.*?)</script>', page, re.S)
            embedded = json.loads(match.group(1))
            self.assertEqual([n["id"] for n in embedded["nodes"]], ["request", "docs", "tests", "summary"])

            export = self.run_node("export.mjs", EXAMPLE, mermaid)
            self.assertEqual(export.returncode, 0, export.stderr)
            source = mermaid.read_text(encoding="utf-8")
            self.assertIn("flowchart LR", source)
            self.assertIn("待审变更", source)
            self.assertIn("复核意见", source)

            original = html.read_bytes()
            repeat = self.run_node("build.mjs", EXAMPLE, html)
            self.assertNotEqual(repeat.returncode, 0)
            self.assertEqual(html.read_bytes(), original)

    def test_rejects_duplicate_node_ids_and_unrecognized_direction(self):
        with TemporaryDirectory() as folder:
            directory = Path(folder)
            spec_path, output = directory / "review.json", directory / "result.html"
            example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
            invalid = {
                "unrecognized direction": dict(example, direction="left to right"),
                "duplicate node ID": dict(example, nodes=[*example["nodes"], example["nodes"][0]]),
            }
            for case, spec in invalid.items():
                with self.subTest(case=case):
                    spec_path.write_text(json.dumps(spec), encoding="utf-8")
                    result = self.run_node("build.mjs", spec_path, output)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(output.exists())
