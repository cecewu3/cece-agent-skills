import importlib.util
import io
import tempfile
import unittest
import zipfile
from contextlib import ExitStack, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError


SCRIPT = Path(__file__).resolve().parents[1] / "skills/huawei-network-inspection/scripts/check_env.py"
spec = importlib.util.spec_from_file_location("inspection_check_env", SCRIPT)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def run_check(*args):
    output = io.StringIO()
    with redirect_stdout(output):
        code = checker.main(list(args))
    return code, output.getvalue()


class InspectionPreflightTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def archive(self, filename, entries):
        path = self.root / filename
        with zipfile.ZipFile(path, "w") as archive:
            for name, data in entries:
                archive.writestr(name, data)
        return str(path)

    def offline(self, filename):
        # Any attempt to discover tools, launch a browser, or make a request fails the test.
        with ExitStack() as stack:
            for obj, method in [(checker.shutil, "which"), (checker, "run_cmd"),
                                (checker, "check_url"), (checker, "find_skill"),
                                (checker, "detect_office_apps"), (checker.urllib.request, "urlopen")]:
                stack.enter_context(patch.object(obj, method, side_effect=AssertionError(method)))
            return run_check("--skip-network", "--package", filename)

    def test_offline_valid_files_need_no_browser(self):
        normal_zip = self.archive("capture.zip", [("device.LOG", "sample"), ("notes.txt", "sample"),
                                                  ("__MACOSX/metadata", "metadata")])
        normal_nic = self.archive("capture.nic", [("resultList.csv", "status\nSUCCESS\n")])
        for filename in (normal_zip, normal_nic):
            with self.subTest(filename=filename):
                code, output = self.offline(filename)
                self.assertEqual(code, 0)
                self.assertIn("LOCAL PACKAGE PASS", output)
                self.assertIn("[UNTESTED] O3 session and project permissions", output)
                self.assertNotIn("RESULT: READY", output)

    def test_offline_invalid_packages_block(self):
        broken = self.root / "broken.zip"
        broken.write_text("incomplete archive", encoding="utf-8")
        filenames = [str(broken), str(self.root / "missing.zip"),
                     self.archive("empty.zip", []),
                     self.archive("failed.nic", [("resultList.csv", "status\nFAILED\n")])]
        for filename in filenames:
            with self.subTest(filename=filename):
                code, output = self.offline(filename)
                self.assertEqual(code, 1)
                self.assertIn("LOCAL PACKAGE FAIL", output)

    def test_partial_collection_warns(self):
        filename = self.archive("partial.nic", [("resultList.csv", "status\nSUCCESS\nFAILED\n")])
        code, output = self.offline(filename)
        self.assertEqual(code, 0)
        self.assertIn("LOCAL PACKAGE WARN", output)
        self.assertIn("1 SUCCESS, 1 non-SUCCESS", output)

    def test_nested_layout_and_unknown_package_extension_are_advisory(self):
        unrecognized = self.root / "capture.vendor"
        unrecognized.write_text("sample", encoding="utf-8")
        nested = self.archive("nested.zip", [("inner/vendor.data", "sample")])
        for filename in (str(unrecognized), nested):
            with self.subTest(filename=filename):
                code, output = self.offline(filename)
                self.assertEqual(code, 0)
                self.assertIn("LOCAL PACKAGE WARN", output)

    def cloud_preflight(self, args=(), version=(True, "ego-browser 1.0"), error=None):
        if error is None:
            error = HTTPError("https://example.invalid/", 403, "Forbidden", {}, None)
        with ExitStack() as stack:
            stack.enter_context(patch.object(checker.shutil, "which",
                                            side_effect=lambda name: "ego-browser" if name == "ego-browser" else None))
            stack.enter_context(patch.object(checker, "run_cmd", return_value=version))
            stack.enter_context(patch.object(checker, "find_skill", return_value=None))
            stack.enter_context(patch.object(checker, "detect_office_apps", return_value=["LibreOffice"]))
            request = stack.enter_context(patch.object(checker.urllib.request, "urlopen", side_effect=error))
            code, output = run_check(*args)
        return code, output, request.call_count

    def test_combined_checks_distinguish_reachability_and_permission(self):
        filename = self.archive("capture.zip", [("device.log", "sample")])
        code, output, count = self.cloud_preflight(args=("--package", filename))
        self.assertEqual((code, count), (0, 3))
        self.assertIn("[PASS] (REQ) ego-browser CLI version", output)
        self.assertIn("[DETECTED] (OPT) Local Office apps", output)
        self.assertIn("[REACHABLE]", output)
        self.assertIn("HTTP 403", output)
        self.assertIn("[UNTESTED] O3 session and project permissions", output)
        self.assertIn("LOCAL PACKAGE: PASS", output)

    def test_failed_or_empty_version_blocks_even_when_network_skipped(self):
        for version in ((False, "unavailable"), (True, "")):
            with self.subTest(version=version):
                code, output, count = self.cloud_preflight(args=("--skip-network",), version=version)
                self.assertEqual((code, count), (1, 0))
                self.assertIn("[FAIL] (REQ) ego-browser CLI version", output)
                self.assertIn("RESULT: BLOCKED", output)

    def test_unreachable_endpoint_blocks_cloud_preflight(self):
        code, output, count = self.cloud_preflight(error=URLError("no route to host"))
        self.assertEqual((code, count), (1, 3))
        self.assertIn("[FAIL] (REQ) O3 Community HTTPS", output)
        self.assertIn("[UNTESTED] O3 session and project permissions", output)


if __name__ == "__main__":
    unittest.main()
