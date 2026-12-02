"""Check both distribution formats against the Huawei Stack's advertised members."""

import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = {
    "antigravity": "plugin.json",
    "claude": ".claude-plugin/plugin.json",
    "codex": ".codex-plugin/plugin.json",
    "cursor": ".cursor-plugin/plugin.json",
    "gemini": "gemini-extension.json",
    "opencode": "opencode.json",
    "pi": "package.json",
}
SHORTCUTS = {
    "claude": "commands/skills.md",
    "cursor": "commands/huawei.md",
    "gemini": "commands/huawei/skills.toml",
    "opencode": "commands/huawei.md",
}


class HuaweiStackPackages(unittest.TestCase):
    def test_plugin_assets_contain_the_same_skills_as_the_individual_zips(self):
        stack = ROOT / "skills" / "huawei-network-stack"
        guide = (stack / "README.md").read_text(encoding="utf-8")
        matches = re.findall(r"^npx skills add cecewu3/cece-agent-skills --skill (.+)$", guide, re.M)
        self.assertEqual(len(matches), 1)
        names = set(matches[0].split())
        self.assertIn("huawei-network-stack", names)
        instructions = (stack / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"^\| .+ \| `([a-z][a-z0-9-]+)` \|$", instructions, re.M)),
                         names - {"huawei-network-stack"})

        with TemporaryDirectory() as folder:
            skills_dir = Path(folder) / "独立技能"
            plugins_dir = Path(folder) / "插件"
            self.run_builder("package_skills.py", "--output-dir", skills_dir)
            self.run_builder("package_huawei_stack.py", "--output-dir", plugins_dir, "--version", "1.4.2")
            filenames = {client: f"huawei-network-stack-{client}-plugin.zip" for client in MANIFESTS}
            filenames["opencode"] = "huawei-network-stack-opencode-bundle.zip"
            self.assertEqual({p.name for p in plugins_dir.iterdir()}, set(filenames.values()))

            canonical = {}
            for name in names:
                with ZipFile(skills_dir / f"{name}.zip") as skill:
                    for path in skill.namelist():
                        canonical[f"huawei/skills/{path}"] = (skill.read(path), skill.getinfo(path).external_attr)

            for client, manifest in MANIFESTS.items():
                with self.subTest(client=client), ZipFile(plugins_dir / filenames[client]) as plugin:
                    paths = plugin.namelist()
                    self.assertIsNone(plugin.testzip())
                    self.assertEqual(len(paths), len(set(paths)))
                    self.assertTrue(all(path.startswith("huawei/") for path in paths))
                    self.assertEqual({p for p in paths if p.startswith("huawei/skills/")}, set(canonical))
                    metadata = json.loads(plugin.read(f"huawei/{manifest}"))
                    if client != "opencode":
                        self.assertEqual(metadata["version"], "1.4.2")
                    if client in SHORTCUTS:
                        prompt = plugin.read(f"huawei/{SHORTCUTS[client]}").decode("utf-8")
                        self.assertIn("huawei-network-stack", prompt)
                    for path, (data, attributes) in canonical.items():
                        self.assertEqual(plugin.read(path), data, path)
                        self.assertEqual(plugin.getinfo(path).external_attr, attributes, path)

    def run_builder(self, script, *args):
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *map(str, args)],
                                cwd=ROOT, capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
