"""Offline checks for the comment-only PR workflow."""
from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import base64
import os
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import review_pr as review

up = review.upstream
BASE, HEAD, BLOB = (c * 40 for c in "abc")


def sample():
    return {
        "base": {"sha": BASE, "ref": "main"},
        "head": {"sha": HEAD, "ref": "topic", "repo": {"full_name": review.REPO}},
        "state": "open", "user": {"login": review.BOT}, "changed_files": 1,
    }


class TestReview(unittest.TestCase):
    def test_comment_only_and_no_untrusted_text(self):
        pr = sample()
        file = {"filename": "notes.md\n@someone", "previous_filename": "scripts/old.py",
                "status": "renamed", "patch": "PRIVATE_TEST_DATA"}
        with patch.object(review, "get", side_effect=[pr, [], [file], pr]), \
                patch.object(up, "api", return_value={}) as post, redirect_stdout(StringIO()):
            review.inspect(25, True)
        post.assert_called_once()
        url, data = post.call_args.args
        self.assertEqual(url, review.REPO + "/issues/25/comments")
        self.assertEqual(list(data), ["body"])
        if "GITHUB_RUN_ID" in os.environ:
            self.assertIn(f"/actions/runs/{os.environ['GITHUB_RUN_ID']})", data["body"])
        for text in ("脚本", "改名", BASE, HEAD):
            self.assertIn(text, data["body"])
        for text in ("@someone", file["patch"]):
            self.assertNotIn(text, data["body"])

    def test_stale_head_or_base_no_write(self):
        for key in ("base", "head"):
            pr = sample()
            changed = deepcopy(pr)
            changed[key]["sha"] = BLOB
            with patch.object(review, "get", side_effect=[pr, [], [{"filename": "docs/a", "status": "added"}], changed]), \
                    patch.object(up, "api") as post, self.assertRaises(ValueError):
                review.inspect(25, True)
            post.assert_not_called()

    def test_trusted_duplicate_skips_and_forgery_does_not(self):
        comment = {"user": {"login": review.BOT}, "body": f"<!-- cece-pr-review:v2:25:{BASE}:{HEAD} -->"}
        with patch.object(review, "get", side_effect=[sample(), [comment]]) as get, redirect_stdout(StringIO()):
            review.inspect(25, True)
            self.assertEqual(get.call_count, 2)
        comment["user"]["login"] = "untrusted"
        with patch.object(review, "get", side_effect=[sample(), [comment], []]), self.assertRaises(ValueError):
            review.inspect(25, True)

    def test_incomplete_or_duplicate_paths(self):
        pr = sample()
        pr["changed_files"] = 2
        file = {"filename": "README.md"}
        for listing in ([file], [file, file]):
            with self.assertRaises(ValueError):
                review.describe(pr, listing)

    def test_report_rebuild_and_tamper(self):
        source = {"repo": "example/skills", "base": BASE, "id": 1, "channel": "main",
                  "targets": {"sample": ["."]}}
        before, after = {"file": ("100644", BASE)}, {"file": ("100644", BLOB)}
        updates = [dict(repo=source["repo"], base=BASE, head=HEAD, version="",
                        changes=up.compare(source, before, after))]
        pr = sample()
        pr["head"]["ref"] = up.PREFIX + up.review_id(updates)
        files = [{"filename": up.REPORT, "status": "added", "sha": BLOB}]
        report = up.render(updates, [])
        for extra in ("", "extra"):
            blob = {"encoding": "base64", "size": len(report.encode()),
                    "content": base64.b64encode((report + extra).encode()).decode()}
            with patch.object(review, "get", return_value=blob), \
                    patch.object(up, "read_manifest", return_value={"sources": [source], "reference_only": []}), \
                    patch.object(up, "snapshot", side_effect=[before, after]), \
                    patch.object(up, "api", return_value={"id": 1, "private": False, "full_name": source["repo"]}):
                if extra:
                    with self.assertRaises(ValueError):
                        review.describe(pr, files)
                else:
                    self.assertIn("1 个来源", review.describe(pr, files)[1])
        pr["head"]["repo"]["full_name"] = "example/fork"
        self.assertIn("人工核对", review.describe(pr, files)[0])

    def test_explicit_main_only(self):
        for change in ("closed", "other"):
            pr = sample()
            if change == "closed":
                pr["state"] = change
            else:
                pr["base"]["ref"] = change
            with patch.object(review, "get", side_effect=[pr]), patch.object(up, "api") as post:
                review.inspect(25, True)
                post.assert_not_called()

    def test_upstream_completion_only_selects_own_bot_branches(self):
        bot = sample()
        bot["head"]["ref"] = up.PREFIX + "a" * 24
        bot.update(number=25, draft=True)
        other = deepcopy(bot)
        other["user"]["login"] = "someone"
        other["number"] = 26
        with patch.dict("os.environ", {"GITHUB_REF": "refs/heads/main",
                                      "GITHUB_REPOSITORY": review.REPO,
                                      "GITHUB_EVENT_NAME": "workflow_run"}, clear=True), \
                patch.object(sys, "argv", ["review", "--post"]), \
                patch.object(review, "get", return_value=[bot, other, sample()]), \
                patch.object(review, "inspect") as inspect:
            review.main()
            inspect.assert_called_once_with(25, True)

    def test_pr_event_matches_head_only(self):
        current = sample()
        current["number"] = 25
        old = deepcopy(current)
        old["number"] = 99
        old["head"]["sha"] = BASE
        with patch.dict("os.environ", {"GITHUB_REF": "refs/heads/main",
                                      "GITHUB_REPOSITORY": review.REPO,
                                      "GITHUB_EVENT_NAME": "workflow_run"}, clear=True), \
                patch.object(sys, "argv", ["review", "--post", "--head", HEAD]), \
                patch.object(review, "get", return_value=[old, current]), \
                patch.object(review, "inspect") as inspect:
            review.main()
            inspect.assert_called_once_with(25, True, expected_head=HEAD)

    def test_changed_since_listing_does_not_comment(self):
        with patch.object(review, "get", side_effect=[sample()]), patch.object(up, "api") as post:
            review.inspect(25, True, expected_head=BASE)
            post.assert_not_called()

    def test_untrusted_events_cannot_post(self):
        for event in ("pull_request", "pull_request_target", "push"):
            with patch.dict("os.environ", {"GITHUB_REF": "refs/heads/main",
                                          "GITHUB_REPOSITORY": review.REPO,
                                          "GITHUB_EVENT_NAME": event}, clear=True), \
                    patch.object(sys, "argv", ["review", "--post", "25"]), \
                    patch.object(review, "inspect") as inspect, patch.object(sys, "stderr", StringIO()), \
                    self.assertRaises(SystemExit):
                review.main()
            inspect.assert_not_called()

    def test_pagination(self):
        with patch.object(review, "get", side_effect=[list(range(100)), [100]]) as get:
            self.assertEqual(list(review.pages("pulls?state=open")), list(range(101)))
            get.assert_called_with("pulls?state=open&per_page=100&page=2")

    def test_no_write_outside_actions(self):
        with patch.dict("os.environ", {}, clear=True), patch.object(sys, "argv", ["review", "25", "--post"]), \
                patch.object(sys, "stderr", StringIO()), self.assertRaises(SystemExit):
            review.main()


if __name__ == "__main__":
    unittest.main()
