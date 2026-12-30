"""Offline contracts for upstream pinning, isolation, and metadata-only PRs."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_upstreams as sync
import prepare_upstream as stage

BASE, OLD, NEW, COMMIT = (char * 40 for char in "abcd")


class UpstreamTests(unittest.TestCase):
    def setUp(self):
        # Mocked PR numbers and scanner results must not appear as real events in CI.
        for module in (sync, stage):
            quiet = patch.object(module, "print", create=True)
            quiet.start()
            self.addCleanup(quiet.stop)

    def test_pins_guides_and_distribution(self):
        manifest = sync.read_manifest()
        sources = manifest["sources"]
        self.assertEqual(len({s["id"] for s in sources}), len(sources))
        index = (ROOT / "SOURCES.md").read_text(encoding="utf-8")
        guides = ROOT / "docs/upstream"
        names = {n for s in sources for n in s["targets"]}
        self.assertEqual(names, {p.stem for p in guides.glob("*.md")})
        self.assertFalse(names & {p.name for p in (ROOT / "skills").iterdir()})
        self.assertFalse((ROOT / "plugins/pstack").exists())
        for source in sources:
            self.assertIn(f'https://github.com/{source["repo"]}/tree/{source["base"]}', index)
        pstack = next(s for s in sources if "pstack" in s["targets"])
        pages = list((ROOT / "docs/pstack").glob("*.md"))
        catalog = (guides / "pstack.md").read_text(encoding="utf-8")
        self.assertEqual(len(pages), 63)
        for page in pages:
            self.assertIn(pstack["base"], page.read_text(encoding="utf-8"))
            self.assertIn("../pstack/" + page.name, catalog)
        for file in [*pages, *guides.glob("*.md"), ROOT / "docs/upstreams.md",
                     ROOT / "README.md", ROOT / "SOURCES.md", ROOT / "INSTALL.md"]:
            for link in re.findall(r"\]\(([^)]+)\)", file.read_text(encoding="utf-8")):
                if not link.startswith(("https://", "http://", "#")):
                    self.assertTrue((file.parent / link.split("#")[0]).exists(), (file, link))

    def test_incomplete_metadata_or_changed_repository_stops_check(self):
        with patch.object(sync, "api", return_value={"truncated": True, "tree": [{}]}):
            with self.assertRaises(ValueError):
                sync.snapshot("example/repo", BASE)
        with patch.object(sync, "api", return_value={"id": -1}):
            with self.assertRaises(ValueError):
                sync.check(sync.read_manifest()["sources"][0])

    def test_paths_modes_license_and_untrusted_names(self):
        source = {"targets": {"one": ["a", "shared"], "two": ["shared"]}}
        old = {"a/doc": ("100644", OLD), "shared/file": ("100644", OLD)}
        new = {"ab/doc": ("100644", OLD), "shared/file": ("100755", OLD),
               "a/@user|<tag>": ("100644", NEW), "LICENSE": ("100644", NEW)}
        changes = sync.compare(source, old, new)
        self.assertEqual(len(changes), 4)
        self.assertEqual(changes[-1][2], ["one", "two"])
        item = dict(repo="owner/repo", base=OLD, head=NEW, version="", changes=changes)
        report = sync.render([item], [])
        self.assertNotIn("@user", report)
        self.assertIn("%40user%7C%3Ctag%3E", report)
        self.assertEqual(sync.review_id([item]), sync.review_id([dict(item, head=COMMIT)]))
        with self.assertRaises(ValueError):
            sync.compare(source, {}, new)

    def test_pr_writes_only_report_and_is_draft(self):
        responses = [[], [], {"commit": {"sha": BASE, "commit": {"tree": {"sha": OLD}}}},
                     {"sha": NEW}, [], {"sha": COMMIT}, {}, {"number": 1}]
        with patch.object(sync, "api", side_effect=responses) as api:
            sync.open_review([{}], "report", BASE)
        writes = [args for args, kw in api.call_args_list if len(args) > 1]
        self.assertEqual(len(writes), 4)
        self.assertEqual(writes[0][1], {"base_tree": OLD, "tree": [
            {"path": "docs/upstream-review.md", "mode": "100644", "type": "blob", "content": "report"}]})
        self.assertTrue(writes[-1][1]["draft"])
        self.assertEqual(writes[-1][1]["base"], "main")

    def test_duplicate_or_stale_run_does_not_write(self):
        with patch.object(sync, "api", return_value=[{"state": "closed"}]) as api:
            sync.open_review([{}], "report", BASE)
            self.assertEqual(api.call_count, 1)
        with patch.object(sync, "api", side_effect=[[], [], {"commit": {"sha": NEW}}]) as api:
            with self.assertRaises(ValueError):
                sync.open_review([{}], "report", BASE)
            self.assertTrue(all(len(c.args) == 1 for c in api.call_args_list))

    def test_blob_bytes_and_executable_preserved(self):
        data = b"example\r\n\x00"
        length = str(len(data)).encode()
        sha = hashlib.sha1(b"blob " + length + b"\0" + data).hexdigest().encode()
        listing = b"100755 blob " + sha + b" " + length + b"\ttools/example\0"
        payload = sha + b" blob " + length + b"\n" + data + b"\n"
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "candidate"
            with patch.object(stage, "git", side_effect=[listing, payload]):
                self.assertEqual(stage.materialize(tmp, BASE, dest), 1)
            file = dest / "tools/example"
            self.assertEqual(file.read_bytes(), data)
            if os.name != "nt":
                self.assertTrue(os.access(file, os.X_OK))
            with patch.object(stage, "git", side_effect=[listing, payload.replace(b"example", b"EXAMPLE")]):
                with self.assertRaises(ValueError):
                    stage.materialize(tmp, BASE, Path(tmp) / "other")

    def test_unsafe_trees_rejected_before_materializing(self):
        for mode, path in [("120000", "link"), ("160000", "module"), ("100644", "../escape"),
                           ("100644", ".Git/config"), ("100644", "a\\b"), ("100644", "NUL.txt")]:
            listing = f"{mode} blob {OLD} 4\t{path}\0".encode()
            with patch.object(stage, "git", return_value=listing) as git:
                with self.assertRaises(ValueError):
                    stage.materialize(None, BASE, None)
                self.assertEqual(git.call_count, 1)

    def test_all_nested_skills_must_be_reviewable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for name in ["a", "b"]:
                (root / name).mkdir()
                (root / name / "SKILL.md").write_bytes(b"example")
            digest = stage.snapshot_hash(root, collection=True)
            ok = subprocess.CompletedProcess([], 0, b'{"status":"REVIEW_REQUIRED"}')
            blocked = subprocess.CompletedProcess([], 1, b'{"status":"BLOCKED"}')
            with patch.object(stage.subprocess, "run", side_effect=[ok, blocked]):
                self.assertEqual(stage.review(root, digest), 1)
            with patch.object(stage.subprocess, "run", return_value=ok):
                self.assertEqual(stage.review(root, digest), 0)
                (root / "plugin.json").write_bytes(b"{}")
                with self.assertRaises(ValueError):
                    stage.review(root, digest)

    def test_rejected_candidates_leave_no_stage(self):
        def fake_tree(tmp, revision, folder):
            folder.mkdir()
            (folder / "SKILL.md").write_bytes(b"example")
            return 1

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "stage"
            root.mkdir()
            with patch.object(stage, "tempfile", wraps=tempfile) as temp, \
                    patch.object(stage, "git", side_effect=[b"", b"", BASE.encode()]), \
                    patch.object(stage, "materialize", side_effect=fake_tree), \
                    patch.object(stage, "review", return_value=1):
                temp.mkdtemp.return_value = str(root)
                self.assertEqual(stage.prepare("demo", {"repo": "owner/repo", "base": BASE}, ["."]), 1)
            self.assertFalse(root.exists())

    def test_conditional_reviews_are_scoped_to_current_pins(self):
        manifest = sync.read_manifest()
        policy = json.loads((ROOT / "scripts/upstream-reviews.json").read_text(encoding="utf-8"))
        pins = {name: source for source in manifest["sources"] for name in source["targets"]}
        seen = set()
        for group in policy["reviews"]:
            name = group["name"]
            source = pins[name]
            self.assertEqual((source["repo"], source["base"]), (group["repo"], group["base"]))
            self.assertNotEqual(manifest["blocked"].get(name), source["base"])
            self.assertTrue(any(sync.matches(group["path"], prefix) for prefix in source["targets"][name]))
            for rel, item in group["skills"].items():
                key = (name, group["path"], rel)
                self.assertNotIn(key, seen)
                seen.add(key)
                self.assertTrue(item["condition"].strip())
                for digest in ("sha256", "windows_sha256"):
                    self.assertRegex(group[digest], "^[0-9a-f]{64}$")
                    if rel != ".":
                        self.assertRegex(item[digest], "^[0-9a-f]{64}$")
                self.assertTrue(item["findings"])
                for f in item["findings"]:
                    self.assertIn(f["severity"], ("HIGH", "CRITICAL"))
                    self.assertTrue(f["lines"] and all(type(n) is int and n > 0 for n in f["lines"]))
                    self.assertNotIn("*", f["file"] + f["rule"])

    def test_blocked_pins_stop_before_fetch(self):
        with patch.object(stage, "prepare") as prepare:
            for name in sync.read_manifest()["blocked"]:
                with patch.object(sys, "argv", ["script", name]):
                    self.assertEqual(stage.main(), 1)
            prepare.assert_not_called()

    def test_adapter_selection_and_dependency_paths(self):
        manifest = sync.read_manifest()
        manifest["blocked"] = {}
        for argv, paths in [(["pstack"], ["pstack"]), (["pstack", "--claude"], ["harness/pstack/claude-code"]),
                            (["grill-me"], ["skills/productivity/grill-me", "skills/productivity/grilling"])]:
            with patch.object(sys, "argv", ["script", *argv]), patch.object(stage, "prepare") as prepare, \
                    patch.object(stage, "read_manifest", return_value=manifest):
                stage.main()
                self.assertEqual(prepare.call_args.args[2], paths)
