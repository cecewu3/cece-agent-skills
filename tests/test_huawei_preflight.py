"""Offline checks for direct installs, cross-Stack handoffs and optional delivery tools."""

from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
from types import SimpleNamespace
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
BROWSER = ("datacom-advisor", "campus-network-planning", "dcn-network-planning",
           "ftto-network-planning", "sdwan-network-planning", "config-translation", "network-inspection")


def load(name):
    path = SKILLS / name / "scripts/check_env.py"
    spec = importlib.util.spec_from_file_location("checker", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stack = load("huawei-network-stack")


def run(*args):
    out = io.StringIO()
    with redirect_stdout(out):
        code = stack.main(["--format", "json", *args])
    result = json.loads(out.getvalue())
    assert result["status"] == ("BLOCKED" if code else "READY")
    return code, {item["item"]: item["status"] for item in result["checks"]}


class PreflightTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        offline = patch.object(socket.socket, "connect", side_effect=AssertionError("network access"))
        offline.start()
        self.addCleanup(offline.stop)

    def test_both_entry_zips_have_the_same_contract_as_manifests(self):
        for rel in ("scripts/check_env.py", "references/preflight.md"):
            self.assertEqual((SKILLS / stack.NETWORK / rel).read_bytes(),
                             (SKILLS / stack.SECURITY / rel).read_bytes())
        names = []
        for plugin in ("huawei", "huawei-security"):
            names += json.loads((ROOT / "plugins" / plugin / "stack.json").read_text())
        self.assertCountEqual(names, stack.TOOLS)
        code, rows = run("--inventory", "--skills-dir", str(self.root))
        self.assertEqual(code, 0)
        for name in names:
            self.assertEqual(rows[name], "DETECTED")
            checker = "check_tools.py" if name == stack.WLAN else "check_env.py"
            self.assertIn(checker, (SKILLS / name / "SKILL.md").read_text(encoding="utf-8"))

    def test_offline_reports_are_utf8_even_with_legacy_console_defaults(self):
        for name in ("huawei-boq-review", "huawei-cloudfabric-dcn-planning", "huawei-nce-api-ops",
                     stack.NETWORK, stack.SECURITY, "huawei-security-advisor"):
            with self.subTest(name=name):
                script = SKILLS / name / "scripts/check_env.py"
                result = subprocess.run([sys.executable, "-B", str(script)], cwd=self.root,
                                        env=dict(os.environ, PYTHONIOENCODING="ascii"),
                                        capture_output=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("READY", result.stdout.decode("utf-8"))

    def test_optional_skills_do_not_block_and_selected_skill_needs_real_files(self):
        name = "huawei-nac-zerotrust-security"
        other = self.root / "other"
        skill = other / name
        (skill / "scripts").mkdir(parents=True)
        args = ["--skills-dir", str(other)]
        with patch.object(stack, "HERE", self.root / "current" / stack.NETWORK):
            code, rows = run("--inventory", *args)
            self.assertEqual((code, rows[name]), (0, "INFO"))
            self.assertEqual(run("--expert", name, *args)[0], 1)
            (skill / "SKILL.md").write_text("---\nname: wrong\n---\n")
            self.assertEqual(run("--expert", name, *args)[0], 1)
            (skill / "SKILL.md").write_text("---\nname: " + name + "\n---\n")
            self.assertEqual(run("--expert", name, *args)[0], 1)
            for tool in ("check_env.py", stack.TOOLS[name]):
                (skill / "scripts" / tool).write_text('raise AssertionError("must not run")')
            self.assertEqual(run("--expert", name, *args)[0], 0)
            self.assertEqual(run("--task", "word", *args)[1][stack.NETWORK], "FAIL")

    def test_sibling_plugins_in_both_directions(self):
        for plugin, name, tool in (("huawei", stack.NETWORK, "huawei-nac-zerotrust-security"),
                                   ("huawei-security", stack.SECURITY, stack.WLAN)):
            here = self.root / plugin / "skills" / name
            opposite = "huawei-security" if plugin == "huawei" else "huawei"
            with patch.object(stack, "HERE", here):
                self.assertIn(self.root / opposite / "skills", list(stack.skill_roots([])))
                self.assertNotIn(self.root / opposite / "skills", list(stack.skill_roots([self.root])))
                self.assertIn(tool, stack.TOOLS)

    def test_python_minimum_selected_per_task(self):
        with patch.object(stack.sys, "version_info", (3, 8)):
            self.assertEqual(run("--expert", "huawei-boq-review")[0], 0)
            for args in (("--expert", stack.WLAN), ("--expert", "huawei-security-advisor"), ("--task", "pdf")):
                self.assertEqual(run(*args)[1]["Python"], "FAIL")
        with patch.object(stack.sys, "version_info", (3, 9)):
            self.assertEqual(run("--expert", stack.WLAN)[0], 0)

    def test_basic_and_manual_modes_never_start_programs_or_import_office(self):
        with patch.object(subprocess, "run", side_effect=AssertionError("unexpected process")), \
                patch.object(stack, "check_documents", side_effect=AssertionError("document tools")), \
                patch.object(stack.shutil, "which", return_value=None) as lookup:
            for mode in ("offline", "manual", "agent"):
                self.assertEqual(run("--mode", mode)[0], 0)
            lookup.assert_not_called()
            self.assertEqual(run("--mode", "detect")[1]["ego-browser"], "INFO")
            self.assertEqual(run("--mode", "ego")[0], 1)

    def test_ego_command_must_work_and_its_raw_output_stays_private(self):
        with patch.object(stack.shutil, "which", return_value="/test/ego-browser"):
            for rc, out, expected in ((1, b"1.2", 1), (0, b"", 1), (0, b"error", 1), (0, b"v1.2", 0)):
                with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], rc, out)):
                    code, rows = run("--mode", "ego")
                    self.assertEqual((code, rows["在线权限"]), (expected, "UNTESTED"))
            with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("ego", 8)):
                self.assertEqual(run("--mode", "ego")[0], 1)

    def test_all_seven_legacy_checkers_reject_bad_cli_and_support_offline(self):
        for short in BROWSER:
            checker = load("huawei-" + short)
            def lookup(name, *args, **kwargs):
                return "/test/ego-browser" if name == "ego-browser" else None

            for ok, version, expected in ((False, "failed", 1), (True, "", 1),
                                          (True, "not a version", 1), (True, "ego-browser 1.0", 0)):
                with self.subTest(short=short, version=version), \
                        patch.object(checker, "check_url", side_effect=AssertionError("URL probe")), \
                        patch.object(checker.shutil, "which", side_effect=lookup), \
                        patch.object(checker, "run_cmd", return_value=(ok, version)) as command, \
                        patch.object(sys, "argv", ["check_env.py", "--skip-network"]), redirect_stdout(io.StringIO()):
                    self.assertEqual(checker.main(), expected)
                    command.assert_any_call(["/test/ego-browser", "--version"])
                    command.reset_mock()
                    sys.argv[1] = "--offline"
                    self.assertEqual(checker.main(), 0)
                    self.assertFalse(any("ego-browser" in str(c) for c in command.call_args_list))

    def test_eight_security_experts_are_standalone_and_check_the_correct_tool(self):
        for name, tool in stack.SECURITY_TOOLS.items():
            with self.subTest(name=name):
                directory = self.root / name
                directory.mkdir()
                script = directory / "check_env.py"
                source_path = SKILLS / name / "scripts/check_env.py"
                template = SKILLS / "huawei-security-advisor/scripts/check_env.py"
                self.assertEqual(source_path.read_text(encoding="utf-8"),
                                 template.read_text(encoding="utf-8").replace("format_sec_dossier.py", tool))
                script.write_bytes(source_path.read_bytes())
                args = [sys.executable, "-I", "-B", str(script), "--format", "json"]
                for source, expected in ((None, 1), ("bad syntax!", 1), ("raise AssertionError()", 0)):
                    if source:
                        (directory / tool).write_text(source)
                    result = subprocess.run(args, cwd=directory, capture_output=True, timeout=15)
                    self.assertEqual(result.returncode, expected, result.stderr)
                    rows = json.loads(result.stdout)["checks"]
                    self.assertEqual(rows[-1]["item"], tool)

    def test_document_failures_and_cache_scope(self):
        office = self.root / "writer"
        office.write_bytes(b"test")
        args = ["--task", "pdf", "--cache-dir", str(self.root)]
        with patch.object(stack, "office_binary", return_value=office), \
                patch.object(stack.importlib, "import_module", return_value=SimpleNamespace(open=None, __file__=stack.__file__)), \
                patch.object(stack, "writer_probe", return_value=True) as probe:
            self.assertEqual(run(*args)[1]["Word / PDF"], "PASS")
            self.assertEqual(run(*args)[1]["Word / PDF"], "CACHED")
            self.assertEqual(probe.call_count, 1)
            cache = self.root / "huawei-writer-v1.json"
            self.assertEqual(set(json.loads(cache.read_text())), {"time", "key"})
            self.assertNotIn(str(self.root), cache.read_text())
            office.write_bytes(b"replacement")
            self.assertEqual(run(*args)[1]["Word / PDF"], "PASS")
            with patch.object(stack.time, "time", return_value=1):
                self.assertEqual(run(*args)[1]["Word / PDF"], "PASS")
            self.assertEqual(run(*args)[1]["Word / PDF"], "PASS")
            cache.write_text("bad cache")
            self.assertEqual(run(*args)[1]["Word / PDF"], "PASS")
            probe.return_value = False
            self.assertEqual(run(*args, "--refresh")[0], 1)
            self.assertEqual(run(*args)[0], 1)
            probe.side_effect = subprocess.TimeoutExpired("writer", 45)
            self.assertEqual(run(*args)[0], 1)

    def test_missing_doc_modules_and_writer(self):
        with patch.object(stack.importlib, "import_module", side_effect=ImportError):
            code, rows = run("--task", "excel")
            self.assertEqual(code, 1)
            self.assertTrue(all(rows[m] == "FAIL" for m in stack.DOC_MODULES))
        with patch.object(stack.importlib, "import_module", return_value=SimpleNamespace(open=None, __file__=stack.__file__)), \
                patch.object(stack, "office_binary", return_value=None):
            self.assertEqual(run("--task", "word")[1]["LibreOffice Writer"], "FAIL")

    @unittest.skipUnless(all(importlib.util.find_spec(m) for m in ("fitz", "docx", "openpyxl", "xlsxwriter")),
                         "optional document dependencies")
    def test_excel_round_trip_without_office(self):
        with patch.object(stack, "office_binary", side_effect=AssertionError("unrelated Writer")):
            self.assertEqual(run("--task", "excel")[1]["Excel"], "PASS")


if __name__ == "__main__":
    unittest.main()
