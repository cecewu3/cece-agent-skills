"""Check deployment boundaries without downloading packages or changing the host."""

from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILLS = Path(__file__).resolve().parents[1] / "skills"
NETWORK = SKILLS / "huawei-network-stack"
SECURITY = SKILLS / "huawei-security-stack"
spec = importlib.util.spec_from_file_location("deploy", NETWORK / "scripts/setup_env.py")
setup = importlib.util.module_from_spec(spec)
with patch.object(sys, "dont_write_bytecode", True):
    spec.loader.exec_module(setup)


def result(*failed):
    rows = [dict(status="FAIL", item=item, detail="missing") for item in failed]
    return dict(status="BLOCKED" if failed else "READY",
                checks=rows or [dict(status="PASS", item="Python", detail="ok")])


def cli(*flags):
    output = io.StringIO()
    with redirect_stdout(output):
        code = setup.main(["--format", "json", *map(str, flags)])
    report = json.loads(output.getvalue())
    assert code == int(report["status"] != "READY")
    return report


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.target = self.root / "new env"
        self.flags = ["--task", "cad", "--venv", self.target]
        for name in ("preflight", "run_step", "system_commands"):
            stub = patch.object(setup, name)
            setattr(self, name, stub.start())
            self.addCleanup(stub.stop)
        self.system_commands.return_value = {}
        self.preflight.return_value = result("ezdxf")

    def test_parity_and_delivery_pins(self):
        for name in ("scripts/setup_env.py", "references/deployment.md"):
            self.assertEqual((NETWORK / name).read_bytes(), (SECURITY / name).read_bytes())
        for name in setup.check.TOOLS:
            self.assertIn("scripts/setup_env.py", (SKILLS / name / "SKILL.md").read_text(encoding="utf-8"))
        pins = (NETWORK / "scripts/proposal/requirements.txt").read_text().splitlines()
        self.assertEqual({x for x in pins if "==" in x},
                         {k + "==" + setup.PINS[k] for k in setup.python_packages(["excel"])})
        self.assertCountEqual(setup.PINS, setup.python_packages(setup.check.TASKS))

    def test_preview_does_not_install_or_create_folders(self):
        report = cli(*self.flags)
        self.assertEqual(report["status"], "PLANNED")
        item = report["plan"]["python_install"]
        self.assertEqual(item["requirements"], ["ezdxf==1.4.5"])
        self.assertEqual(item["source"], "https://pypi.org/simple")
        self.assertEqual(len(report["plan_id"]), 64)
        self.system_commands.assert_not_called()
        self.run_step.assert_not_called()
        self.assertFalse(self.target.exists())

    def test_changed_plan_cannot_execute(self):
        approval = cli(*self.flags)["plan_id"]
        for extra in (["--task", "collect"], ["--system"], ["--mode", "ego"],
                      ["--venv", self.root / "other"]):
            self.assertEqual(cli(*self.flags, *extra, "--apply", approval)["status"], "REFUSED")
        self.preflight.return_value = result()
        self.assertEqual(cli(*self.flags, "--apply", approval)["status"], "REFUSED")
        self.assertEqual(cli(*self.flags)["status"], "READY")
        self.run_step.assert_not_called()
        self.assertFalse(self.target.exists())

    def test_existing_environment_or_skill_directory_is_never_modified(self):
        approval = cli(*self.flags)["plan_id"]
        self.target.mkdir()
        marker = self.target / "keep"
        marker.write_bytes(b"keep")
        self.assertEqual(cli(*self.flags, "--apply", approval)["status"], "REFUSED")
        self.assertEqual(marker.read_bytes(), b"keep")
        self.assertEqual(cli(*self.flags, "--venv", SECURITY / "new")["status"], "BLOCKED")
        self.run_step.assert_not_called()

    def test_approved_install_and_recheck_use_the_new_python_and_same_tasks(self):
        flags = self.flags + ["--task", "excel", "--expert", "huawei-boq-review"]
        approval = cli(*flags)["plan_id"]
        self.preflight.side_effect = [result("ezdxf"), result()]
        report = cli(*flags, "--apply", approval)
        self.assertEqual(report["status"], "READY")
        new_python = setup.venv_python(self.target)
        self.assertEqual(report["python"], new_python)
        calls = self.preflight.call_args_list
        self.assertEqual(calls[-1].args, (new_python, calls[0].args[1]))
        create, install, verify = (step.args[0] for step in self.run_step.call_args_list)
        self.assertEqual(create, [sys.executable, "-I", "-m", "venv", str(self.target)])
        self.assertEqual((install[0], verify[0], verify[-1]), (new_python, new_python, "check"))
        self.assertIn("openpyxl==3.1.5", install)
        self.assertIn("--only-binary=:all:", install)
        self.assertNotIn("netmiko==4.6.0", install)

    def test_offline_wheel_changes_invalidate_approval(self):
        source = self.root / "local packages"
        source.mkdir()
        wheel = source / "sample.whl"
        wheel.write_bytes(b"first")
        args = [*self.flags, "--wheels", source]
        approval = cli(*args)["plan_id"]
        wheel.write_bytes(b"second")
        self.assertEqual(cli(*args, "--apply", approval)["status"], "REFUSED")
        self.run_step.assert_not_called()
        new = cli(*args)["plan_id"]
        self.preflight.side_effect = [result("ezdxf"), result()]
        self.assertEqual(cli(*args, "--apply", new)["status"], "READY")
        command = self.run_step.call_args_list[1].args[0]
        self.assertIn("--no-index", command)
        self.assertIn(source.as_uri(), command)
        self.assertNotIn(setup.INDEX, command)

    def test_install_failure_and_failed_recheck_cannot_be_success(self):
        approval = cli(*self.flags)["plan_id"]
        self.run_step.side_effect = subprocess.TimeoutExpired(["sensitive-output"], 1)
        self.preflight.side_effect = [result("ezdxf"), result()]
        report = cli(*self.flags, "--apply", approval)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(report["python"], sys.executable)
        self.assertIn("venv", report["failures"])
        self.assertNotIn("sensitive-output", str(report))
        self.assertIn("after", report)

    def test_successful_installer_does_not_replace_a_failed_probe(self):
        approval = cli(*self.flags)["plan_id"]
        report = cli(*self.flags, "--apply", approval)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(report["after"], result("ezdxf"))

    def test_browser_and_missing_skills_are_manual(self):
        self.preflight.return_value = result("ego-browser", "huawei-network-stack")
        report = cli("--mode", "ego", "--task", "word", "--system")
        self.assertEqual(report["status"], "BLOCKED")
        self.assertNotIn("plan_id", report)
        self.assertEqual(set(report["plan"]["manual"]), {"ego-browser", "huawei-network-stack"})
        self.run_step.assert_not_called()

    def test_system_requires_own_preview_and_respects_partial_failure(self):
        self.preflight.return_value = result(setup.WRITER, "ego-browser")
        flags = ["--mode", "ego", "--task", "word"]
        self.assertNotIn("plan_id", cli(*flags))
        self.system_commands.assert_not_called()
        self.system_commands.return_value = {setup.WRITER: ["trusted", "writer"]}
        approval = cli(*flags, "--system")["plan_id"]
        self.run_step.side_effect = PermissionError()
        report = cli(*flags, "--system", "--apply", approval)
        self.run_step.assert_called_once_with(["trusted", "writer"])
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn(setup.WRITER, report["failures"])
        self.assertIn("ego-browser", report["plan"]["manual"])
        self.assertIn("after", report)


class ToolTests(unittest.TestCase):
    def test_manager_allowlist_and_no_elevation(self):
        with patch.object(Path, "is_file", return_value=True), patch.object(setup.platform, "system") as system:
            for name, executable in [("Darwin", "brew"), ("Windows", "winget.exe"), ("Linux", "apt-get")]:
                system.return_value = name
                with patch.object(os, "geteuid", create=True, return_value=0):
                    commands = setup.system_commands(setup.SYSTEM | {"ego-browser", "unrelated"})
                self.assertIn(setup.WRITER, commands)
                self.assertLessEqual(commands.keys(), setup.SYSTEM)
                for cmd in commands.values():
                    self.assertTrue(cmd[0].endswith(executable))
                    self.assertNotIn("sudo", cmd)
                    if name == "Windows":
                        self.assertIn("user", cmd)
                        self.assertNotIn("--accept-package-agreements", cmd)
            with patch.object(os, "geteuid", create=True, return_value=1000):
                self.assertFalse(setup.system_commands(setup.SYSTEM))
            with patch.object(os, "geteuid", create=True, return_value=0), \
                    patch.object(Path, "is_file", side_effect=[False, True]):
                self.assertEqual(setup.system_commands({"Poppler"})["Poppler"][0], "/usr/bin/dnf")

    def test_clean_pip_settings_and_force_fresh_probe(self):
        with patch.dict(os.environ, PIP_EXTRA_INDEX_URL="ignored", PYTHONPATH="ignored"), \
                patch.object(subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, json.dumps(result()).encode())
            self.assertEqual(setup.preflight("chosen", ["--task", "excel"]), result())
            opts = run.call_args
            self.assertIn("--refresh", opts.args[0])
            self.assertNotIn("--cache-dir", opts.args[0])
            self.assertNotIn("PIP_EXTRA_INDEX_URL", opts.kwargs["env"])
            self.assertNotIn("PYTHONPATH", opts.kwargs["env"])
            self.assertEqual(opts.kwargs["env"]["PIP_CONFIG_FILE"], os.devnull)

    def test_both_standalone_entries_can_preview_offline(self):
        for folder in (NETWORK, SECURITY):
            proc = subprocess.run([sys.executable, "-IB", str(folder / "scripts/setup_env.py"),
                                   "--format", "json"], capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["status"], "READY")
