"""Verify the embedded plugin as a collection without loading any agent or skill."""

import json
from pathlib import Path
import re
import unittest

import yaml


PLUGIN = Path(__file__).resolve().parents[1] / "plugins" / "pstack"
MAIN = PLUGIN / "skills"
BENNY = PLUGIN / "automations" / "benny" / "skills"


class PstackTests(unittest.TestCase):
    def test_plugin_boundaries(self):
        self.assertEqual(len(list(MAIN.glob("*/SKILL.md"))), 60)
        self.assertEqual(len(list(BENNY.glob("*/SKILL.md"))), 3)
        self.assertEqual(len(list(PLUGIN.rglob("SKILL.md"))), 63)
        self.assertEqual(len(list((MAIN / "poteto-mode/playbooks").glob("*.md"))), 22)
        self.assertEqual(len(list((PLUGIN / "agents").glob("*.md"))), 2)
        self.assertIn("Lauren Tan", (PLUGIN / "LICENSE").read_text(encoding="utf-8"))
        for manifest in ("plugin.json", ".cursor-plugin/plugin.json", ".claude-plugin/plugin.json"):
            data = json.loads((PLUGIN / manifest).read_text(encoding="utf-8"))
            self.assertEqual(data["name"], "pstack")
            self.assertEqual(data["version"], "0.15.51")
            if manifest.startswith(".cursor"):
                self.assertEqual((PLUGIN / data["skills"]).resolve(), MAIN.resolve())
                self.assertTrue((PLUGIN / data["logo"]).is_file())

    def test_bilingual_entries_and_chinese_guides(self):
        catalog = (PLUGIN / "README.md").read_text(encoding="utf-8")
        prompts = set()
        for entry in PLUGIN.rglob("SKILL.md"):
            name = entry.parent.name
            with self.subTest(name=name):
                header = entry.read_text(encoding="utf-8").split("---\n", 2)[1]
                meta = yaml.safe_load(header)
                self.assertEqual(meta["name"], name)
                self.assertEqual(meta["license"], "MIT")
                self.assertIs(meta["disable-model-invocation"], True)
                self.assertRegex(meta["description"], r"[\u4e00-\u9fff]")
                self.assertLessEqual(len(meta["description"]), 1024)
                guide = entry.with_name("README.md")
                target = guide.relative_to(PLUGIN).as_posix()
                self.assertEqual(catalog.count(f"| [{name}]({target}) |"), 1)
                text = guide.read_text(encoding="utf-8")
                for marker in ("## 介绍", "## 如何使用", "## 使用案例", "**预期结果**", "(SKILL.md)", "UPSTREAM.md)"):
                    self.assertIn(marker, text)
                self.assertIn(entry.relative_to(PLUGIN).as_posix(), text)
                prompt = re.search(r"```text\n(.+?)\n```", text, re.DOTALL)[1]
                self.assertIn(name, prompt)
                self.assertNotIn(prompt, prompts)
                prompts.add(prompt)
                if entry.parent.parent == MAIN:
                    self.assertIn(f"/pstack:{name}`", text)
                else:
                    self.assertNotIn("/pstack:", text)

    def test_references_stay_in_plugin(self):
        for path in PLUGIN.rglob("*.md"):
            for link in re.findall(r"\]\(([^\s)]+)\)", path.read_text(encoding="utf-8")):
                target = link.partition("#")[0]
                if not target or target.startswith(("https://", "http://")):
                    continue
                actual = (path.parent / target).resolve()
                self.assertIn(PLUGIN.resolve(), actual.parents, (path, target))
                self.assertTrue(actual.exists(), (path, target))

    def test_no_implicit_installer_or_listener(self):
        self.assertFalse((MAIN / "statechart/scripts").exists())
        self.assertFalse((MAIN / "poteto-mode/scripts").exists())
        ui = (MAIN / "make-bot-ui/SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("sudo sh", ui)
        self.assertNotIn("0.0.0.0", ui)
        self.assertIn("localhost", ui)
