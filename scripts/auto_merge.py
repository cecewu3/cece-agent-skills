"""Fail-closed P1 policy. No PR code, PR checkout, model credentials or release steps."""
import argparse
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_upstreams as upstream
import review_pr as review

REPO = upstream.REPOSITORY
REPO_ID = 1445143987
OWNER_ID = 152375534
ACTIONS_ID = 41898282
CODEX_ID = 199175422
CI = ".github/workflows/check-skills.yml"
REQUEST = ".github/workflows/pr-review-request.yml"
REPORT = ".github/workflows/pr-review.yml"
REQUIRED_JOBS = {"Cisco skill security scan", "check (macos-26-intel)",
                 "check (ubuntu-latest)", "check (windows-latest)", "package"}
DOC = re.compile(r"(?:README|skills/[a-z0-9-]+/README|docs/(?:upstream|pstack)/[a-z0-9-]+)\.md")
PROSE = re.compile(r"[a-zA-Z\u3400-\u9fff][a-zA-Z\u3400-\u9fff ，。、；！？「」“”（）·,!?-]{0,300}")
SENSITIVE = re.compile(r"安装|执行|权限|令牌|密钥|密码|授权|上传|下载|忽略|审核|审查|安全|跳过|发布|"
                       r"install|execute|token|password|secret|ignore|bypass|https?|sudo|curl|wget|"
                       r"\b(?:sh|bash|pwsh|powershell|cmd|pip|python|npm|npx|rm|git|ssh)\b", re.I)


class Hold(Exception):
    """Expected manual-review or waiting state."""


def require(condition, reason):
    if not condition:
        raise Hold(reason)


def text_blob(sha):
    blob = review.get("git/blobs/" + upstream.oid(sha))
    require(blob["encoding"] == "base64" and blob["size"] <= 256_000, "文件过大或格式未知")
    return base64.b64decode(blob["content"]).decode("utf-8")


def prose_edits(old, new):
    before, after = old.split("\n"), new.split("\n")
    require(len(before) == len(after), "仅允许原行文字修订")
    fenced = False
    edits = 0
    for a, b in zip(before, after):
        if a == b:
            if a.lstrip().startswith(("```", "~~~")):
                fenced = not fenced
            continue
        require(not fenced and all(PROSE.fullmatch(s) and not SENSITIVE.search(s)
                                   for s in (a, b)), "超出普通文字范围")
        edits += 1
    require(edits, "未识别文字修改")
    return edits


def classify(pr, base, head):
    files = list(review.pages(f"pulls/{pr['number']}/files"))
    paths = {f["filename"] for f in files}
    require(0 < len(paths) == len(files) == pr["changed_files"] <= 3, "文件数量或完整性不符")
    robot = pr["user"]["id"] == ACTIONS_ID and review.is_upstream(pr)
    if robot:
        require(paths == {upstream.REPORT} and files[0]["status"] in {"modified", "added"},
                "机器人仅可提交差异清单")
    else:
        require(pr["user"]["id"] == OWNER_ID and all(
            DOC.fullmatch(f["filename"]) and f["status"] == "modified" for f in files),
            "仅允许维护者修订现有说明或上游机器人提交清单")
    # Compare complete trees as well as the PR list, including modes and hidden paths.
    before, after = (upstream.snapshot(REPO, sha) for sha in (base, head))
    actual = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
    require(paths == actual, "实际 Git 树与清单不一致")
    for item in files:
        path = item["filename"]
        require(after.get(path) == ("100644", item["sha"]) and
                (before.get(path, (None,))[0] == "100644" if item["status"] == "modified"
                 else path not in before), "不允许文件模式变更、特殊文件或链接")
    if robot:
        review.verify_report(files[0], pr["head"]["ref"])
        return "已重建的上游差异清单"
    require(sum(prose_edits(text_blob(before[p][1]), text_blob(after[p][1]))
                for p in paths) <= 10, "修订超过十行")
    return "小范围文字修订"


def check_pr(number, base, head):
    pr = review.get(f"pulls/{number}")
    require(pr["number"] == number and pr["state"] == "open" and pr["draft"] is False
            and pr["merged"] is False and pr["auto_merge"] is None, "非可处理的待审 PR")
    require(pr["base"]["ref"] == "main" and all((pr[k]["repo"] or {}).get("id") == REPO_ID
                                                for k in ("base", "head")), "仅允许同仓 main 目标")
    require(pr["head"]["sha"] == head and pr["base"]["sha"] == base, "提交或基线已变化")
    require(pr["user"]["id"] in (OWNER_ID, ACTIONS_ID), "提交人需人工确认")
    require(not pr["labels"] and not pr["requested_reviewers"] and not pr["requested_teams"]
            and pr["review_comments"] == 0, "存在标签、待审人员或行内讨论")
    require(pr["mergeable"] is True and pr["mergeable_state"] == "clean", "合并状态未就绪")
    return pr


def trusted(comment, user_id, app_id):
    return (comment["user"]["type"] == "Bot" and comment["user"]["id"] == user_id
            and (comment.get("performed_via_github_app") or {}).get("id") == app_id)


def reviews(number, base, head):
    require(all(r["state"] == "APPROVED" and r["commit_id"] == head
                for r in review.pages(f"pulls/{number}/reviews")), "存在待人工处理的评审意见")
    comments = list(review.pages(f"issues/{number}/comments"))
    summaries = [c["body"] for c in comments if trusted(c, CODEX_ID, 1144995) and
                 c["body"].startswith("<!-- codex-pull-request-review-summary -->\n")]
    require(len(summaries) == 1, "缺少唯一可信的 Codex 摘要")
    match = re.fullmatch(r"<!-- codex-review-state:v1 (.+) -->", summaries[0].split("\n")[1])
    require(match, "Codex 摘要格式未知")
    state = json.loads(match[1])
    code = state["code_review"]
    require(code["commit_sha"] == head and code["status"] == "completed"
            and code["has_any_findings"] is False and code["has_unresolved_findings"] is False,
            "Codex 未完成当前版本审查或有发现")
    security = state["security_review"]
    require(all(security[k] is None for k in ("status", "commit_sha", "has_any_findings",
                                            "has_unresolved_findings")) or
            (security["commit_sha"] == head and security["status"] == "completed"
             and security["has_any_findings"] is False and security["has_unresolved_findings"] is False),
            "已启动的安全审查未通过")
    reports = [c["body"] for c in comments if trusted(c, ACTIONS_ID, 15368)
               and c["body"].startswith(review.marker_for(number, base, head) + "\n")]
    require(len(reports) == 1, "缺少当前版本中文报告")
    link = re.search(r"/actions/runs/([1-9][0-9]*)\)$", reports[0])
    require(link, "缺少中文报告运行记录")
    run = review.get("actions/runs/" + link[1])
    require(run["path"] == REPORT and run["head_sha"] == base and run["head_branch"] == "main"
            and run["event"] in ("workflow_run", "workflow_dispatch")
            and run["status"] == "completed" and run["conclusion"] == "success", "报告任务未通过")


def complete(data, key):
    items = data[key]
    require(len(items) == data["total_count"] < 100, "检查数据缺失或超出查询上限")
    return items


def checks(head, branch):
    runs = complete(review.get(f"actions/runs?head_sha={head}&per_page=100"), "workflow_runs")
    suites = {}
    needed = {(CI, "pull_request"), (REQUEST, "pull_request")}
    for run in runs:
        require(run["head_sha"] == head and run["status"] == "completed" and
                run["conclusion"] == "success", "工作流有失败、跳过或等待项")
        if run["path"] not in (CI, REQUEST):
            continue
        require(run["head_repository"]["id"] == REPO_ID and run["head_branch"] == branch
                and run["event"] in ("pull_request", "push"), "检查来源不符")
        needed.discard((run["path"], run["event"]))
        suites[run["check_suite_id"]] = (run["path"], set())
    require(not needed, "缺少 PR 完整 CI 或中文审核触发任务")
    checks = complete(review.get(f"commits/{head}/check-runs?per_page=100"), "check_runs")
    for check in checks:
        require(check["head_sha"] == head and check["status"] == "completed", "检查未完成")
        suite = suites.get(check["check_suite"]["id"])
        if suite:
            require(check["app"]["id"] == 15368, "检查来源不是 GitHub Actions")
            suite[1].add(check["name"])
            if suite[0] == CI and check["name"] == "release" and check["conclusion"] == "skipped":
                continue  # Release is inapplicable to PRs and topic branches.
        require(check["conclusion"] == "success", "检查未通过或意外跳过")
    for path, names in suites.values():
        require((REQUIRED_JOBS if path == CI else {"request"}) <= names, "必要检查项不完整")
    statuses = review.get(f"commits/{head}/status?per_page=100")
    require(all(s["state"] == "success" for s in complete(statuses, "statuses")),
            "提交状态未通过")


def merge_once(number, head):
    # No retries after an ambiguous write. Never push, approve, enable auto-merge or tag.
    proc = subprocess.run(["gh", "api", "--hostname", "github.com", "--method", "PUT",
                           f"repos/{REPO}/pulls/{number}/merge", "--input", "-"],
                          input=json.dumps({"sha": head, "merge_method": "squash",
                                            "commit_title": f"文档修订 (#{number})",
                                            "commit_message": ""}).encode(),
                          capture_output=True, timeout=45)
    if proc.returncode or json.loads(proc.stdout).get("merged") is not True:
        raise RuntimeError("合并未确认，请核对 GitHub 记录")
    result = review.get(f"pulls/{number}")
    if result["merged"] is not True or result["head"]["sha"] != head or result["base"]["ref"] != "main":
        raise RuntimeError("合并结果待核对")


def evaluate(number, base, head, write):
    pr = check_pr(number, base, head)
    comparison = review.get(f"compare/{base}...{head}?per_page=1")
    require(comparison["status"] == "ahead" and comparison["merge_base_commit"]["sha"] == base,
            "请先同步 main 并重跑检查")
    kind = classify(pr, base, head)
    reviews(number, base, head)
    checks(head, pr["head"]["ref"])
    check_pr(number, base, head)
    require(review.get("branches/main")["commit"]["sha"] == base, "main 已变化")
    if write:
        merge_once(number, head)
    return kind


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--merge", action="store_true")
    args = parser.parse_args()
    if args.merge and not (os.getenv("GITHUB_ACTIONS") == "true" and
                           os.getenv("GITHUB_REPOSITORY") == REPO and
                           os.getenv("GITHUB_REF") == "refs/heads/main" and
                           os.getenv("GITHUB_EVENT_NAME") in {"workflow_run", "issue_comment"}):
        parser.error("仅允许主分支自动任务执行合并")
    base = upstream.oid(os.environ["GITHUB_SHA"] if args.merge else
                        review.get("branches/main")["commit"]["sha"])
    print("### 低风险 PR 合并" if args.merge else "### 低风险 PR 预览（只读）")
    for item in review.pages("pulls?state=open&base=main"):
        number, head = int(item["number"]), upstream.oid(item["head"]["sha"])
        try:
            kind = evaluate(number, base, head, args.merge)
        except Hold as exc:
            print(f"- #{number} `{head[:12]}` 保留待审。{exc}")
        else:
            print(f"- #{number} `{head[:12]}` {'已合并' if args.merge else '符合条件'}。{kind}")
            if args.merge:
                break  # All remaining PRs have a different base now.


if __name__ == "__main__":
    main()
