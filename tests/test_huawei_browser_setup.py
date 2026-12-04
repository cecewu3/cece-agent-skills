import importlib.util
import io
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from contextlib import ExitStack, redirect_stdout
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/huawei-network-stack/scripts/setup_browser.py"
spec = importlib.util.spec_from_file_location("huawei_browser_setup", SCRIPT)
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


class BrowserSetupTests(unittest.TestCase):
    def run_setup(self, args=(), found=None, tty=False, answers=()):
        out = io.StringIO()
        with ExitStack() as stack:
            stack.enter_context(redirect_stdout(out))
            lookup = stack.enter_context(patch.object(setup.shutil, "which", return_value=found))
            stack.enter_context(patch.object(setup, "terminal_available", return_value=tty))
            stack.enter_context(patch("builtins.input", side_effect=answers))
            stack.enter_context(patch.object(subprocess, "Popen", side_effect=AssertionError("unexpected process")))
            stack.enter_context(patch.object(socket.socket, "connect", side_effect=AssertionError("unexpected network")))
            self.assertEqual(setup.main(args), 0)
        lookup.assert_called_once_with("ego-browser")
        return out.getvalue()

    def test_explicit_modes_copyable_with_ego_missing(self):
        for mode, evidence in [("ego", "ego-browser"), ("agent", "连接器"), ("manual", "网页由我操作"), ("offline", "全程离线")]:
            with self.subTest(mode=mode):
                output = self.run_setup(["--mode", mode], tty=True)
                self.assertIn("[MISSING]", output)
                self.assertIn("安装说明", output)
                self.assertIn("[UNTESTED]", output)
                phrase = output.splitlines()[-1]
                self.assertTrue(phrase.startswith("用 huawei-network-stack "))
                self.assertIn(evidence, phrase)

    def test_found_program_only_reports_detection(self):
        output = self.run_setup(["--mode", "ego"], found="/test/path/ego-browser")
        self.assertIn("[DETECTED]", output)
        self.assertIn("[UNTESTED]", output)
        self.assertNotIn("PASS", output)

    def test_check_lists_availability_without_interactive_input(self):
        output = self.run_setup(["--check"], found="/test/path/ego-browser", tty=True)
        self.assertIn("[DETECTED]", output)
        self.assertIn("4. offline", output)
        self.assertNotIn("复制下面", output)

    def test_interactive_menu_accepts_numbers_and_names_after_retry(self):
        for answer, mode in [("1", "ego"), ("2", "agent"), ("3", "manual"), ("4", "offline"), (" AGENT ", "agent")]:
            with self.subTest(answer=answer):
                output = self.run_setup(tty=True, answers=["unknown", answer])
                self.assertIn("可输入 1–4", output)
                self.assertIn(f"（{mode}）", output)

    def test_interactive_cancellation_keeps_choice_unset(self):
        for reason in ["", EOFError(), OSError(), KeyboardInterrupt()]:
            with self.subTest(reason=reason):
                output = self.run_setup(tty=True, answers=[reason])
                self.assertIn("尚未选择", output)
                self.assertNotIn("复制下面", output)

    def test_closed_or_missing_stdin(self):
        closed = io.StringIO()
        closed.close()
        for stream in [None, closed]:
            with self.subTest(stream=stream), patch.object(setup.sys, "stdin", stream):
                self.assertFalse(setup.terminal_available())

    def test_redirected_stdin_is_not_consumed_and_output_is_utf8(self):
        with tempfile.TemporaryDirectory() as temporary:
            env = dict(os.environ, PATH=temporary, PYTHONIOENCODING="ascii")
            run = subprocess.run([sys.executable, "-B", str(SCRIPT)], input=b"ego\n", capture_output=True,
                                 cwd=temporary, env=env, timeout=10)
            self.assertEqual(run.returncode, 0, run.stderr)
            output = run.stdout.decode("utf-8")
            self.assertIn("[MISSING]", output)
            self.assertIn("加 --mode", output)
            for name in ("ego", "agent", "manual", "offline"):
                self.assertIn(name, output)
            self.assertNotIn("复制下面", output)
            self.assertEqual(list(Path(temporary).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
