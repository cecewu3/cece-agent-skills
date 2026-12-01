"""Exercise the same standalone ZIPs that users import."""

import importlib.util
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit
import venv
from zipfile import ZipFile

import yaml


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
FIRST_COLUMN_LINK = re.compile(r"^[ \t]*\|[ \t]*\[([^\]|\n]+)\]\(([^\s)]+)\)[ \t]*\|", re.MULTILINE)


def visible_markdown(text):
    # Examples and comments are not navigation links.
    return re.sub(r"^(`{3,}|~{3,})[^\n]*\n.*?^\1[ \t]*$|<!--.*?-->", "", text,
                  flags=re.MULTILINE | re.DOTALL)


def archived_markdown(archive, member):
    # Match Path.read_text() newline handling on Windows checkouts.
    with io.TextIOWrapper(archive.open(member), encoding="utf-8") as stream:
        return stream.read()


class SkillPackages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.work = Path(temp.name) / "安装 skills"
        cls.work.mkdir()
        cls.skills = sorted(path.parent.name for path in SKILLS.glob("*/SKILL.md"))
        subprocess.run(
            [sys.executable, str(ROOT / "scripts/package_skills.py"), "--output-dir", str(cls.work)],
            cwd=cls.work, check=True,
        )

    def test_readme_lists_each_skill_once_in_a_named_category(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        section = re.search(r"^##[ \t]+按用途查找技能[ \t]*\n(.*?)(?=^##[ \t]+|\Z)",
                            visible_markdown(readme), re.MULTILINE | re.DOTALL)
        self.assertIsNotNone(section, "README is missing the skill index: ## 按用途查找技能")
        categories = []
        for line in section[1].splitlines():
            heading = re.fullmatch(r"###(?:[ \t]+(.*))?", line.strip())
            if heading:
                title = (heading[1] or "").strip()
                self.assertTrue(title.strip("# "), "Skill index category heading is empty")
                categories.append((title, []))
                continue
            entry = FIRST_COLUMN_LINK.match(line)
            if entry:
                name, target = entry.groups()
                self.assertTrue(categories, f"{name} must appear under a ### category")
                self.assertEqual(target, f"skills/{name}/README.md", f"Wrong skill index link for {name}")
                categories[-1][1].append(name)
        self.assertTrue(categories, "Skill index has no named categories")
        listed = []
        for title, names in categories:
            self.assertTrue(names, f"Skill index category has no entries: {title}")
            listed.extend(names)
        self.assertCountEqual(listed, self.skills)

    def test_source_index_and_installed_skills_link_to_packaged_provenance(self):
        index = (ROOT / "SOURCES.md").read_text(encoding="utf-8")
        entries = FIRST_COLUMN_LINK.findall(visible_markdown(index))
        self.assertCountEqual([name for name, _ in entries], self.skills)
        for name, target in entries:
            with self.subTest(skill=name), ZipFile(self.work / f"{name}.zip") as archive:
                self.assertEqual(target, f"skills/{name}/UPSTREAM.md")
                notice = archived_markdown(archive, f"{name}/UPSTREAM.md")
                self.assertTrue(notice.strip(), f"Empty source notice: {target}")
                entry = archived_markdown(archive, f"{name}/SKILL.md")
                self.assertIn("[来源与改编说明](UPSTREAM.md)", visible_markdown(entry))

    def test_packaged_user_guides_have_instructions_examples_and_entry_links(self):
        for name in self.skills:
            with self.subTest(skill=name), ZipFile(self.work / f"{name}.zip") as archive:
                guide = archived_markdown(archive, f"{name}/README.md")
                navigation = visible_markdown(guide)
                self.assertIn("[技能指令](SKILL.md)", navigation)
                self.assertIn("[来源与改编说明](UPSTREAM.md)", navigation)
                entry = archived_markdown(archive, f"{name}/SKILL.md")
                self.assertRegex(visible_markdown(entry), r"\[[^\]\n]+\]\(README\.md\)")
                # Keep fenced prompts, but exclude comments and the common navigation links.
                body = re.sub(r"<!--.*?-->|\[[^\]\n]+\]\((?:SKILL|UPSTREAM)\.md\)", "", guide, flags=re.DOTALL)
                sections = dict(re.findall(r"^##[ \t]+([^\n]+?)[ \t]*\n(.*?)(?=^##[ \t]+|\Z)", body,
                                           re.MULTILINE | re.DOTALL))
                for heading in ("介绍", "如何使用", "使用案例"):
                    self.assertIn(heading, sections, f"{name}: missing {heading}")
                    self.assertRegex(sections[heading], r"\w", f"{name}: empty {heading}")
                prompts = re.findall(r"^```text[ \t]*\n(.*?)^```[ \t]*$", sections["使用案例"],
                                     re.MULTILINE | re.DOTALL)
                self.assertTrue(any(name in prompt for prompt in prompts), f"{name}: missing example prompt")

    def test_archive_matches_skill_and_references(self):
        self.assertTrue(self.skills)
        self.assertEqual(sorted(p.stem for p in self.work.glob("*.zip")), self.skills)
        for name in self.skills:
            with self.subTest(skill=name), ZipFile(self.work / f"{name}.zip") as archive:
                tracked = subprocess.check_output(["git", "ls-files", "-z", "--", name], cwd=SKILLS)
                members = [p.decode("utf-8") for p in tracked.split(b"\0") if p]
                self.assertCountEqual(archive.namelist(), members)
                for member in members:
                    self.assertEqual(archive.read(member), (SKILLS / member).read_bytes(), member)
                folder = self.work / "unpacked"
                archive.extractall(folder)
                skill = folder / name
                entry = (skill / "SKILL.md").read_text(encoding="utf-8")
                match = re.match(r"---\n(.*?)\n---(?:\n|$)", entry, re.DOTALL)
                self.assertIsNotNone(match, name)
                metadata = yaml.safe_load(match[1])
                self.assertEqual(metadata["name"], name)
                self.assertRegex(name, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                self.assertLessEqual(len(name), 64)
                self.assertIsInstance(metadata["description"], str)
                self.assertTrue(0 < len(metadata["description"].strip()) <= 1024)
                for sample in skill.rglob("*.json"):
                    json.loads(sample.read_text(encoding="utf-8"))
                ui = skill / "agents" / "openai.yaml"
                if ui.exists():
                    yaml.safe_load(ui.read_text(encoding="utf-8"))
                for doc in skill.rglob("*.md"):
                    for href in re.findall(r"\]\(([^\s)]+)\)", visible_markdown(doc.read_text(encoding="utf-8"))):
                        ref = urlsplit(href)
                        if ref.scheme or ref.netloc or not ref.path:
                            continue
                        target = (doc.parent / unquote(ref.path)).resolve()
                        self.assertTrue(target.is_relative_to(skill.resolve()), f"{doc.name} → {href}")
                        self.assertTrue(target.exists(), f"{doc.name} → {href}")

    def test_humanizer_zips_include_upstream_notices(self):
        notices = [
            ("humanizer", "LICENSE", "Copyright (c) 2025 Siqi Chen"),
            ("humanizer-zh", "LICENSE", "Copyright (c) 2026 歸藏"),
            ("humanizer-zh", "LICENSE.blader", "Copyright (c) 2025 Siqi Chen"),
        ]
        for name, filename, notice in notices:
            with self.subTest(skill=name, file=filename), ZipFile(self.work / f"{name}.zip") as archive:
                license_text = archive.read(f"{name}/{filename}").decode("utf-8")
                self.assertIn(notice, license_text)
                self.assertIn("Permission is hereby granted", license_text)
                self.assertIn("THE SOFTWARE IS PROVIDED", license_text)

    def test_installed_wlan_with_and_without_optional_tools(self):
        installed = self.work / "standalone"
        with ZipFile(self.work / "huawei-wlan-planner.zip") as archive:
            archive.extractall(installed)
        script = installed / "huawei-wlan-planner" / "scripts" / "check_tools.py"
        bare = self.work / "minimal python"
        venv.EnvBuilder(with_pip=False).create(bare)
        minimal = bare / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        for python in (sys.executable, str(minimal)):
            with self.subTest(python=python):
                output = subprocess.check_output(
                    [sys.executable, str(script), "--python", python, "--format", "json",
                     "--task", "cad", "--task", "issues", "--task", "export"],
                    cwd=self.work, env=env,
                )
                rows = {c["key"]: c for c in json.loads(output)["groups"][0]["checks"]}
                self.assertEqual(rows["export_helper"]["status"], "PASS", rows["export_helper"])
                for module, capability in (("ezdxf", "cad_helpers"), ("PIL", "issue_images"), ("xlrd", "xlrd")):
                    present = python == sys.executable and importlib.util.find_spec(module) is not None
                    expected = "PASS" if present else ("MISSING" if module == "xlrd" else "UNTESTED")
                    self.assertEqual(rows[capability]["status"], expected, rows[capability])
