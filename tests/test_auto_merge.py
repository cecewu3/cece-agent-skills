"""Synthetic GitHub responses only. Never send a live merge request."""
import base64
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import auto_merge as policy

BASE, HEAD, OLD, NEW = (x * 40 for x in "abcd")
FILE = "docs/upstream/humanizer.md"
NUMBER = 42


def comment(actor, app, text):
    return {"user": {"id": actor, "type": "Bot"},
            "performed_via_github_app": {"id": app}, "body": text}


def collection(key, items):
    return {key: items, "total_count": len(items)}


class MergeTests(unittest.TestCase):
    def setUp(self):
        self.pr = dict(number=NUMBER, state="open", merged=False, draft=False, auto_merge=None,
                       head=dict(sha=HEAD, ref="topic", repo=dict(id=policy.REPO_ID)),
                       base=dict(sha=BASE, ref="main", repo=dict(id=policy.REPO_ID)),
                       user=dict(id=policy.OWNER_ID), labels=[], requested_reviewers=[],
                       requested_teams=[], review_comments=0, mergeable=True,
                       mergeable_state="clean", changed_files=1)
        self.files = [dict(status="modified", filename=FILE, sha=NEW)]
        self.trees = {BASE: {FILE: ("100644", OLD)}, HEAD: {FILE: ("100644", NEW)}}
        self.code = dict(commit_sha=HEAD, status="completed", has_any_findings=False,
                         has_unresolved_findings=False)
        self.state = dict(code_review=self.code, security_review=dict.fromkeys(self.code))
        self.bot = comment(policy.CODEX_ID, 1144995, "")
        self.report = comment(policy.ACTIONS_ID, 15368,
                              policy.review.marker_for(NUMBER, BASE, HEAD)
                              + f"\n报告\n[查看工作流](https://github.com/{policy.REPO}/actions/runs/22)")
        self.comments = [self.bot, self.report]
        self.reviews = []
        self.runs, self.checks = [], []
        for i, (path, event, names) in enumerate([
                (policy.CI, "pull_request", sorted(policy.REQUIRED_JOBS) + ["release"]),
                (policy.REQUEST, "pull_request", ["request"]),
                (policy.CI, "push", sorted(policy.REQUIRED_JOBS) + ["release"])]):
            self.runs.append(dict(path=path, event=event, status="completed", conclusion="success",
                                  head_sha=HEAD, head_branch="topic", check_suite_id=i,
                                  head_repository={"id": policy.REPO_ID}))
            for name in names:
                self.checks.append(dict(head_sha=HEAD, status="completed", app=dict(id=15368),
                                        check_suite=dict(id=i), name=name,
                                        conclusion="skipped" if name == "release" else "success"))
        self.data = {
            "pulls/42": self.pr,
            "branches/main": {"commit": {"sha": BASE}},
            f"compare/{BASE}...{HEAD}?per_page=1": {"status": "ahead", "merge_base_commit": {"sha": BASE}},
            "pulls/42/files": self.files,
            "pulls/42/reviews": self.reviews,
            "issues/42/comments": self.comments,
            "actions/runs/22": dict(path=policy.REPORT, head_sha=BASE, head_branch="main",
                                    event="workflow_run", status="completed", conclusion="success"),
            f"actions/runs?head_sha={HEAD}&per_page=100": collection("workflow_runs", self.runs),
            f"commits/{HEAD}/check-runs?per_page=100": collection("check_runs", self.checks),
            f"commits/{HEAD}/status?per_page=100": collection("statuses", []),
        }
        for sha, line in [(OLD, "润色英文邮件。"), (NEW, "润色英文邮件和技术说明。")]:
            self.data["git/blobs/" + sha] = dict(size=len(line.encode()), encoding="base64",
                                                content=base64.b64encode(line.encode()).decode())
        for obj, attr, fn in [(policy.review, "get", self.get),
                              (policy.upstream, "snapshot", lambda repo, sha: self.trees[sha])]:
            mock = patch.object(obj, attr, side_effect=fn)
            mock.start()
            self.addCleanup(mock.stop)
        mock = patch.object(policy, "merge_once")
        self.merge = mock.start()
        self.addCleanup(mock.stop)

    def get(self, path):
        self.bot["body"] = ("<!-- codex-pull-request-review-summary -->\n<!-- codex-review-state:v1 "
                            + json.dumps(self.state) + " -->")
        return self.data[path.removesuffix("?per_page=100&page=1")]

    def blocked(self):
        with self.assertRaises(policy.Hold):
            policy.evaluate(NUMBER, BASE, HEAD, True)
        self.merge.assert_not_called()

    def test_positive_and_preview(self):
        policy.evaluate(NUMBER, BASE, HEAD, False)
        self.merge.assert_not_called()
        policy.evaluate(NUMBER, BASE, HEAD, True)
        self.merge.assert_called_once_with(NUMBER, HEAD)

    def test_robot_only_rebuilt_report(self):
        self.pr["user"] = {"id": policy.ACTIONS_ID, "login": policy.review.BOT}
        self.pr["head"].update(ref=policy.upstream.PREFIX + "e" * 24,
                               repo={"id": policy.REPO_ID, "full_name": policy.REPO})
        for run in self.runs:
            run["head_branch"] = self.pr["head"]["ref"]
        self.blocked()
        self.files[0].update(filename=policy.upstream.REPORT, status="added")
        self.trees.update({BASE: {}, HEAD: {policy.upstream.REPORT: ("100644", NEW)}})
        with patch.object(policy.review, "verify_report", side_effect=ValueError("mismatch")), \
                self.assertRaises(ValueError):
            policy.evaluate(NUMBER, BASE, HEAD, True)
        self.merge.assert_not_called()
        with patch.object(policy.review, "verify_report") as rebuild:
            policy.evaluate(NUMBER, BASE, HEAD, True)
            rebuild.assert_called_once()
        self.merge.assert_called_once_with(NUMBER, HEAD)

    def test_blocked_pr_states(self):
        for key, value in [("draft", True), ("state", "closed"), ("labels", ["manual"]),
                           ("mergeable_state", "unstable"), ("mergeable", None),
                           ("requested_reviewers", ["a"]), ("requested_teams", ["team"]),
                           ("auto_merge", {}), ("review_comments", 1), ("user", {"id": 3})]:
            with self.subTest(key=key), patch.dict(self.pr, {key: value}):
                self.blocked()
        for side in ("base", "head"):
            for field, value in [("repo", {"id": 123}), ("sha", NEW)]:
                with patch.dict(self.pr[side], {field: value}):
                    self.blocked()
        self.reviews.append({"state": "CHANGES_REQUESTED"})
        self.blocked()

    def test_mixed_paths_modes_and_hidden_changes(self):
        for filename in ("scripts/install.sh", "upstreams.json", "skills/foo/SKILL.md",
                         ".github/workflows/check.yml", "AGENTS.md", "docs/upstream-review.md"):
            with patch.dict(self.files[0], filename=filename):
                self.blocked()
        for status in ("added", "removed", "renamed"):
            with patch.dict(self.files[0], status=status):
                self.blocked()
        for path, mode in [(FILE, "100755"), (FILE, "120000"), (".github/hidden", "100644")]:
            with patch.dict(self.trees[HEAD], {path: (mode, NEW)}):
                self.blocked()

    def test_code_and_nonprose(self):
        for text in ["npm test", "`cmd`", "https://example.org", "[新链接](url)", "请安装此插件。",
                     "<script>", "含\u200b隐藏符", "  indent", "数据。\n新增。", "v1.0.1"]:
            with self.assertRaises(policy.Hold):
                policy.prose_edits("普通说明。", text)
        with self.assertRaises(policy.Hold):
            policy.prose_edits("```text\nbefore\n```", "```text\nafter\n```")

    def test_stale_missing_or_forged_review(self):
        for key, val in [("status", "running"), ("commit_sha", OLD), ("has_any_findings", True),
                         ("has_unresolved_findings", None)]:
            with patch.dict(self.code, {key: val}):
                self.blocked()
        with patch.dict(self.state["security_review"], status="running"):
            self.blocked()
        for c in (self.report, self.bot):
            with patch.dict(c["user"], id=1):
                self.blocked()
            with patch.dict(c["performed_via_github_app"], id=1):
                self.blocked()
        with patch.dict(self.report, body=self.report["body"].replace(BASE, OLD)):
            self.blocked()
        with patch.dict(self.data["actions/runs/22"], conclusion="failure"):
            self.blocked()
        self.comments.clear()
        self.blocked()

    def test_incomplete_jobs_or_other_status(self):
        for conclusion in ("failure", "skipped", "cancelled", "neutral", None):
            with patch.dict(self.checks[0], conclusion=conclusion):
                self.blocked()
        with patch.dict(self.checks[0], name="other"):
            self.blocked()
        with patch.dict(self.runs[0], event="push"):
            self.blocked()
        with patch.dict(self.runs[0], status="in_progress"):
            self.blocked()
        with patch.dict(self.runs[1], conclusion="action_required"):
            self.blocked()
        with patch.dict(self.data, {f"commits/{HEAD}/status?per_page=100":
                                    collection("statuses", [{"state": "pending"}])}):
            self.blocked()
        self.checks.pop()
        self.blocked()

    def test_base_and_head_races(self):
        with patch.dict(self.data["branches/main"]["commit"], sha=NEW):
            self.blocked()
        changed = deepcopy(self.pr)
        changed["head"]["sha"] = NEW
        with patch.object(policy, "checks", side_effect=lambda *_: self.data.update({"pulls/42": changed})):
            self.blocked()

    def test_no_writes_on_manual_event(self):
        with patch.dict("os.environ", {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": policy.REPO,
                                      "GITHUB_REF": "refs/heads/main", "GITHUB_EVENT_NAME": "workflow_dispatch"}), \
                patch.object(sys, "argv", ["auto_merge", "--merge"]), \
                patch.object(sys, "stderr", io.StringIO()), self.assertRaises(SystemExit):
            policy.main()
        self.merge.assert_not_called()


class MergeRequestTests(unittest.TestCase):
    def test_pins_head_and_reads_back(self):
        with patch.object(policy.subprocess, "run") as run, patch.object(policy.review, "get") as get:
            run.return_value.returncode = 0
            run.return_value.stdout = b'{"merged":true}'
            get.return_value = {"merged": True, "head": {"sha": HEAD}, "base": {"ref": "main"}}
            policy.merge_once(42, HEAD)
            self.assertEqual(run.call_count, 1)
            args, kwargs = run.call_args
            self.assertIn("PUT", args[0])
            self.assertIn(f"repos/{policy.REPO}/pulls/42/merge", args[0])
            self.assertEqual(json.loads(kwargs["input"])["sha"], HEAD)
            get.assert_called_once_with("pulls/42")

    def test_failed_write_not_retried(self):
        with patch.object(policy.subprocess, "run") as run, patch.object(policy.review, "get") as get:
            run.return_value.returncode = 1
            with self.assertRaises(RuntimeError):
                policy.merge_once(42, HEAD)
            self.assertEqual(run.call_count, 1)
            get.assert_not_called()
