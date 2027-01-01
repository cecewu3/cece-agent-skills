"""Chinese PR triage. Read GitHub metadata only, never check out the PR."""
import argparse
import base64
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_upstreams as upstream

REPO = upstream.REPOSITORY
BOT = "github-actions[bot]"


def get(path):
    return upstream.api(f"{REPO}/{path}")


def pages(path):
    separator = "&" if "?" in path else "?"
    for page in range(1, 32):
        batch = get(f"{path}{separator}per_page=100&page={page}")
        yield from batch
        if len(batch) < 100:
            return
    raise ValueError("Incomplete GitHub pagination")


def is_upstream(pr):
    head = pr["head"]
    return (pr["user"]["login"] == BOT and (head.get("repo") or {}).get("full_name") == REPO
            and re.fullmatch(re.escape(upstream.PREFIX) + r"[a-f0-9]{24}", head["ref"]))


def verify_report(file, branch):
    """Rebuild the report at its recorded commits, independent of today's upstream HEADs."""
    blob = get("git/blobs/" + upstream.oid(file["sha"]))
    if blob["encoding"] != "base64" or blob["size"] > 2_000_000:
        raise ValueError("Unexpected report encoding or size")
    report = base64.b64decode(blob["content"]).decode("utf-8")
    manifest = upstream.read_manifest()
    records = re.findall(r"^## ([\w.-]+/[\w.-]+)(?: (v?\d+\.\d+\.\d+))?$", report, re.M)
    revisions = re.findall(r"基线 `([0-9a-f]{40})` · 候选 `([0-9a-f]{40})`", report)
    sources = {item["repo"]: item for item in manifest["sources"]}
    if not records or len(records) != len(revisions) or len(records) > len(sources):
        raise ValueError("Incomplete report")
    updates, seen = [], set()
    for (repo, version), (base, head) in zip(records, revisions):
        source = sources.get(repo)
        if not source or repo in seen or base != source["base"]:
            raise ValueError("Unknown, duplicate or mismatched source")
        seen.add(repo)
        identity = upstream.api(repo)
        if identity["id"] != source["id"] or identity["private"] or identity["full_name"] != repo:
            raise ValueError("Repository identity changed")
        if source["channel"] == "release":
            if not version or upstream.api(f"{repo}/commits/refs/tags/{version}")["sha"] != head:
                raise ValueError("Release reference mismatch")
        elif version:
            raise ValueError("Unexpected version")
        changes = upstream.compare(source, upstream.snapshot(repo, base), upstream.snapshot(repo, head))
        if not changes:
            raise ValueError("Empty comparison")
        updates.append(dict(repo=repo, base=base, head=head, version=version, changes=changes))
    if (branch != upstream.PREFIX + upstream.review_id(updates)
            or report != upstream.render(updates, manifest["reference_only"])):
        raise ValueError("Review ID or report differs")
    total = sum(len(item["changes"]) for item in updates)
    hidden = sum(max(0, len(item["changes"]) - 100) for item in updates)
    return f"按清单记录的提交重建了 {len(updates)} 个来源的差异，共 {total} 项，表格省略 {hidden} 项。重建结果与清单一致。"


def describe(pr, files):
    paths = {item[key] for item in files for key in ("filename", "previous_filename") if key in item}
    if (len(files) != pr["changed_files"] or not files
            or len({item["filename"] for item in files}) != len(files)):
        raise ValueError("Incomplete or duplicate file list")
    if is_upstream(pr) and paths == {upstream.REPORT} and files[0]["status"] in ("added", "modified"):
        detail = verify_report(files[0], pr["head"]["ref"])
        return ["仅更新上游差异清单，未调整安装版本或执行逻辑。", detail,
                "升级前仍需逐项复核真实候选内容、来源、许可和安装行为。"]
    notes = []
    if any(p.startswith((".github/", "scripts/")) or p in {"AGENTS.md", "upstreams.json"}
           or p.endswith((".py", ".sh", ".js", ".ts", ".ps1")) for p in paths):
        notes.append("涉及脚本、来源或审查规则。人工核对权限、外部数据传输、固定版本与安装行为。")
    if any(p.startswith(("skills/", "plugins/")) for p in paths):
        notes.append("涉及技能或插件。核对触发范围、工具权限、相对链接、跨平台兼容性及打包结果。")
    if any(item["status"] in ("removed", "renamed") for item in files):
        notes.append("存在删除或改名。核对旧入口、引用和迁移影响。")
    if upstream.REPORT in paths:
        notes.append("清单未通过专用来源识别或混有其他变更。请人工核对完整差异。")
    return notes or ["请人工核对内容、使用示例、外部链接和兼容性。"]


def marker_for(number, base, head):
    return f"<!-- cece-pr-review:v2:{number}:{base}:{head} -->"


def inspect(number, post=False, expected_head=None):
    path = f"pulls/{number}"
    pr = get(path)
    if pr["state"] != "open" or pr["base"]["ref"] != "main":
        return
    head, base = (upstream.oid(pr[side]["sha"]) for side in ("head", "base"))
    if expected_head and head != expected_head:
        return
    marker = marker_for(number, base, head)
    comments = f"issues/{number}/comments"
    if post and any(c["user"]["login"] == BOT and c["body"].startswith(marker)
                    for c in pages(comments)):
        print(f"#{number} 已有相同版本的规则报告。")
        return
    files = list(pages(path + "/files"))
    notes = describe(pr, files)
    report = "\n".join([marker, "### PR 中文初审 · 规则检查", "",
                        f"#{number} · 基线 `{base}` · 候选 `{head}` · {len(files)} 个文件", ""]
                       + ["- " + note for note in notes]
                       + ["", "仅供复核。未运行候选代码，不代表 Codex 审查、CI 通过或批准合并。"])
    if post and os.getenv("GITHUB_RUN_ID"):
        run_id = int(os.environ["GITHUB_RUN_ID"])
        report += f"\n\n[查看工作流](https://github.com/{REPO}/actions/runs/{run_id})"
    current = get(path)
    if (current["state"] != "open" or current["base"]["ref"] != "main"
            or current["head"]["sha"] != head or current["base"]["sha"] != base):
        raise ValueError("PR changed during review")
    print(report)
    if post:
        upstream.api(f"{REPO}/{comments}", {"body": report})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group()
    target.add_argument("number", type=int, nargs="?")
    target.add_argument("--head", type=upstream.oid, help="review only open PRs with this exact head SHA")
    parser.add_argument("--post", action="store_true")
    args = parser.parse_args()
    if args.post and (os.getenv("GITHUB_REPOSITORY") != REPO or os.getenv("GITHUB_REF") != "refs/heads/main"
                      or os.getenv("GITHUB_EVENT_NAME") not in {"workflow_run", "workflow_dispatch"}):
        parser.error("Comments restricted to trusted workflows on main")
    if args.number is not None:
        if args.number < 1:
            parser.error("Expected a positive PR number")
        inspect(args.number, args.post)
    else:
        for pr in pages("pulls?state=open&base=main"):
            if args.head:
                if pr["head"]["sha"] == args.head:
                    inspect(int(pr["number"]), args.post, expected_head=args.head)
            elif is_upstream(pr):
                inspect(int(pr["number"]), args.post)


if __name__ == "__main__":
    main()
