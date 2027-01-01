"""P2 decision and publication tests. All remote writes are simulated."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import publish_release as publish
import release_assets as assets
import release_plan as planner


class ReleasePlanTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Release Test")
        self.git("config", "user.email", "release@example.invalid")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "commit.gpgsign", "false")
        self.write("skills/sample/SKILL.md", "original")
        self.write("plugins/site/stack.json", '["sample"]')
        self.write("plugins/site/codex/.codex-plugin/plugin.json", "{}")
        self.write("upstreams.json", '{"sources":[{"targets":{"writer":["."]}}]}')
        self.base = self.commit()
        self.git("tag", "v2.4.9")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, stderr=subprocess.PIPE).decode().strip()

    def write(self, path, content="test"):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "fixture")
        return self.git("rev-parse", "HEAD")

    def decide(self, before=None):
        return planner.plan("v2.4.9", self.commit(), before, self.root)

    def test_documentation_and_infrastructure(self):
        for path in ("README.md", "INSTALL.md", "AGENTS.md", "docs/upstream-review.md",
                     "docs/images/diagram.svg", "skills/sample/README.md", "skills/sample/UPSTREAM.md",
                     "plugins/site/codex/README.md", ".github/workflows/check-skills.yml",
                     "scripts/release_plan.py", "scripts/auto_merge.py", "tests/test_release.py"):
            self.write(path)
        self.assertEqual(self.decide(self.base).kind, "skip")

    def test_runtime_markdown_and_tooling(self):
        for path in ("skills/sample/SKILL.md", "skills/sample/references/usage.md",
                     "skills/sample/assets/template.md", "plugins/site/codex/commands/start.md",
                     "scripts/prepare_upstream.py", "scripts/review_install.py", "scripts/isolated/Dockerfile",
                     "scripts/package_huawei_stack.py", "scripts/run_isolated.py"):
            self.assertTrue(planner.deliverable(path), path)
        self.write("skills/sample/SKILL.md", "updated")
        self.write("docs/notes.md")
        self.assertEqual(self.decide().tag, "v2.4.10")

    def test_no_catchup_on_doc_only_push_and_no_release_after_revert(self):
        self.write("skills/sample/SKILL.md", "pending")
        previous = self.commit()
        self.write("README.md")
        self.assertEqual(self.decide(previous).kind, "skip")
        self.write("skills/sample/SKILL.md", "original")
        self.assertEqual(self.decide(previous).kind, "skip")

    def test_new_skill_and_prior_unreleased_change_use_minor(self):
        self.write("skills/extra/SKILL.md")
        previous = self.commit()
        self.write("skills/sample/scripts/help.py")
        self.assertEqual(self.decide(previous).tag, "v2.5.0")

    def test_stack_and_upstream_targets(self):
        self.write("upstreams.json", '{"sources":[{"targets":{"writer":["."]},"base":"changed"}]}')
        self.assertEqual(self.decide().kind, "patch")
        self.write("upstreams.json", '{"sources":[{"targets":{"writer":["."],"new":["."]}}]}')
        self.assertEqual(self.decide().kind, "minor")
        self.write("plugins/site/stack.json", "[]")
        self.assertEqual(self.decide().kind, "hold")

    def test_removed_or_renamed_entry_wins_over_additions(self):
        self.write("skills/replacement/SKILL.md")
        (self.root / "skills/sample/SKILL.md").unlink()
        self.assertEqual(self.decide().kind, "hold")

    def test_same_tag_and_invalid_history(self):
        self.assertEqual(planner.plan("v2.4.9", self.base, root=self.root).kind, "skip")
        for bad in ("v02.4.9", "2.4.9", "v2.4.9-rc1", "v2.4.9\ntag=v9.0.0"):
            with self.assertRaises(ValueError):
                planner.plan(bad, self.base, root=self.root)
        with self.assertRaises(ValueError):
            planner.plan("v9.9.9", self.base, root=self.root)


class AssetTests(unittest.TestCase):
    def test_rejects_wrong_version_missing_or_extra_zip(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(assets, "STACKS", {"s": ("site", "site")}), \
                patch.object(assets, "BUNDLES", {"client": ("plugin", "manifest.json")}), \
                patch.object(assets, "tracked_packages", return_value={"sample": []}):
            skills = Path(tmp) / "skills"
            plugins = Path(tmp) / "plugins"
            skills.mkdir()
            plugins.mkdir()
            with ZipFile(skills / "sample.zip", "w") as archive:
                archive.writestr("sample/SKILL.md", "one")
            with self.assertRaises(ValueError):
                assets.inventory(skills, plugins, "2.1.0")
            with ZipFile(plugins / "site-client-plugin.zip", "w") as archive:
                archive.writestr("site/manifest.json", '{"version":"2.1.0"}')
            self.assertEqual(len(assets.inventory(skills, plugins, "2.1.0")), 2)
            with self.assertRaises(ValueError):
                assets.inventory(skills, plugins, "0.0.0")
            (plugins / "extra.zip").touch()
            with self.assertRaises(ValueError):
                assets.inventory(skills, plugins, "2.1.0")


class PublicationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.file = self.directory / "sample.zip"
        self.file.write_bytes(b"test")
        self.sha = "a" * 40
        self.tag = "v2.0.1"
        self.digest = "sha256:" + hashlib.sha256(self.file.read_bytes()).hexdigest()
        self.old = {"tag_name": "v2.0.0", "assets": [{"name": "sample.zip"}]}
        self.live = {"id": 9, "tag_name": self.tag, "draft": True, "prerelease": False,
                     "assets": [{"name": "sample.zip", "state": "uploaded", "digest": self.digest}]}
        self.main = self.sha
        self.calls = []
        self.upload = self.mock(publish.subprocess, "run")
        self.mock(publish, "plan", return_value=planner.Plan("patch", self.tag, "test"))
        self.mock(publish, "api", side_effect=self.api)
        self.mock(publish, "print", create=True)

    def mock(self, module, name, **kwargs):
        mock = patch.object(module, name, **kwargs)
        self.addCleanup(mock.stop)
        return mock.start()

    def api(self, path, method="GET", body=None):
        self.calls.append((path, method))
        if path == "releases/latest":
            return self.old if self.live["draft"] else self.live
        if path == "branches/main":
            return {"commit": {"sha": self.main}}
        if path == "git/refs":
            self.assertEqual(body, {"ref": "refs/tags/v2.0.1", "sha": self.sha})
            return {}
        if path == "releases":
            self.assertTrue(body["draft"] and body["generate_release_notes"])
            return self.live
        if path == "git/ref/tags/v2.0.1":
            return {"object": {"sha": self.sha}}
        if path == "releases/9":
            if method == "PATCH":
                self.live["draft"] = body["draft"]
            return self.live
        self.fail(path)

    def run_release(self):
        publish.publish("v2.0.0", self.tag, self.sha, "b" * 40, {"sample.zip": self.digest}, self.directory)

    def test_draft_upload_verify_publish_readback(self):
        self.run_release()
        self.assertEqual(self.calls.count(("git/refs", "POST")), 1)
        self.assertEqual(self.calls.count(("releases/9", "PATCH")), 1)
        self.assertEqual(self.calls[-2:], [("releases/9", "GET"), ("releases/latest", "GET")])
        self.upload.assert_called_once()
        self.run_release()
        self.upload.assert_called_once()

    def test_bad_download_or_missing_old_asset_no_writes(self):
        self.old["assets"].append({"name": "lost.zip"})
        with self.assertRaises(RuntimeError):
            self.run_release()
        self.file.write_bytes(b"different")
        with self.assertRaises(ValueError):
            self.run_release()
        self.assertFalse(any(m != "GET" for _, m in self.calls))

    def test_stale_main_no_writes(self):
        self.main = "c" * 40
        self.run_release()
        self.assertFalse(any(m != "GET" for _, m in self.calls))

    def test_moved_main_during_upload_leaves_draft(self):
        self.upload.side_effect = lambda *a, **kw: setattr(self, "main", "c" * 40)
        with self.assertRaises(RuntimeError):
            self.run_release()
        self.assertTrue(self.live["draft"])

    def test_wrong_digest_and_failed_upload_leave_draft(self):
        self.live["assets"][0]["digest"] = "incorrect"
        with self.assertRaises(RuntimeError):
            self.run_release()
        self.upload.side_effect = subprocess.TimeoutExpired("gh", 1)
        with self.assertRaises(subprocess.TimeoutExpired):
            self.run_release()
        self.assertNotIn(("releases/9", "PATCH"), self.calls)

    def test_tag_collision_stops(self):
        def reject(path, method="GET", body=None):
            if path == "git/refs":
                raise RuntimeError("duplicate tag")
            return self.api(path, method, body)
        publish.api.side_effect = reject
        with self.assertRaises(RuntimeError):
            self.run_release()
        self.upload.assert_not_called()
