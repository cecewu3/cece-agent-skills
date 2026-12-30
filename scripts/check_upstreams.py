"""Compare pinned Git trees. Never check out, import or execute upstream content."""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import quote


ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "cecewu3/cece-agent-skills"
REPORT = "docs/upstream-review.md"
PREFIX = "automation/upstreams-"
LEGAL = re.compile(r"(?:licen[cs]e|notice|copying|third_party_notices)(?:\..+)?$", re.I)


def api(path, body=None):
    """Use gh credentials only for api.github.com. Do not echo response bodies on errors."""
    command = ["gh", "api", "--hostname", "github.com", f"repos/{path}"]
    if body is not None:
        command += ["--method", "POST", "--input", "-"]
    result = subprocess.run(command, input=json.dumps(body).encode() if body else None,
                            capture_output=True, timeout=90)
    if result.returncode:
        status = re.search(rb"HTTP (\d{3})", result.stderr)
        raise RuntimeError(f"GitHub API {status[1].decode() if status else 'error'}: {path}")
    return json.loads(result.stdout)


def oid(value):
    if not re.fullmatch("[0-9a-f]{40}", value):
        raise ValueError("Invalid Git object ID")
    return value


def read_manifest():
    manifest = json.loads((ROOT / "upstreams.json").read_text(encoding="utf-8"))
    seen = set()
    for source in manifest["sources"]:
        repo = source["repo"]
        if not re.fullmatch(r"[a-zA-Z0-9][\w.-]*/[a-zA-Z0-9][\w.-]*", repo, re.ASCII) or source["channel"] not in ("main", "release"):
            raise ValueError("Invalid upstream repository or channel")
        pin = f"https://github.com/{repo}/"
        base = oid(source["base"])
        for name, paths in source["targets"].items():
            if name in seen or not re.fullmatch("[a-z0-9-]+", name) or not paths:
                raise ValueError("Duplicate or invalid target")
            if not isinstance(paths, list) or any(
                    path != "." and (not re.fullmatch(r"[a-zA-Z0-9_./-]+", path)
                                     or any(part in ("", ".", "..") for part in path.split("/")))
                    for path in paths):
                raise ValueError("Unsafe upstream path")
            seen.add(name)
            guide = ROOT / "docs" / "upstream" / (name + ".md")
            provenance = guide.read_text(encoding="utf-8")
            if not any(f"{pin}{kind}/{base}" in provenance for kind in ("blob", "tree")):
                raise ValueError(f"Pin differs from {guide.name}")
    if not set(manifest["reference_only"]) <= seen:
        raise ValueError("Unknown reference-only target")
    for name, revision in manifest["blocked"].items():
        if name not in seen or not oid(revision):
            raise ValueError("Invalid hold")
    return manifest


def snapshot(repo, sha):
    data = api(f"{repo}/git/trees/{oid(sha)}?recursive=1")
    if data.get("truncated") is not False or not data["tree"]:
        raise ValueError("Incomplete Git tree")
    files = {}
    for entry in data["tree"]:
        if entry["type"] == "tree":
            continue
        path = entry["path"]
        if path in files:
            raise ValueError("Duplicate Git path")
        files[path] = (entry["mode"], oid(entry["sha"]))
    return files


def matches(path, prefix):
    return prefix == "." or path == prefix or path.startswith(prefix + "/")


def compare(source, before, after):
    targets = source["targets"]
    for paths in targets.values():
        for prefix in paths:
            if not any(matches(p, prefix) for p in before):
                raise ValueError(f"Path missing at pinned commit: {prefix}")
    changes = []
    for path in sorted(before.keys() | after.keys()):
        if before.get(path) == after.get(path):
            continue
        legal = LEGAL.fullmatch(path.rsplit("/", 1)[-1])
        owners = [name for name, paths in targets.items()
                  if (legal and "/" not in path) or any(matches(path, p) for p in paths)]
        if owners:
            kind = "新增" if path not in before else "删除" if path not in after else "修改"
            if legal:
                kind += " · 许可"
            elif (after.get(path, ("",))[0] not in ("", "100644")
                  or "/scripts/" in f"/{path}" or path.endswith((".py", ".js", ".ts", ".sh", ".ps1"))):
                kind += " · 脚本或特殊文件"
            changes.append((path, kind, owners, before.get(path), after.get(path)))
    return changes


def check(source):
    repo, base = source["repo"], source["base"]
    meta = api(repo)
    if meta["id"] != source["id"] or meta["full_name"].lower() != repo.lower() or meta["private"]:
        raise ValueError("Upstream repository identity changed")
    version = ""
    if source["channel"] == "release":
        release = api(f"{repo}/releases/latest")
        version = release["tag_name"]
        if release["draft"] or release["prerelease"] or not re.fullmatch(r"v?\d+\.\d+\.\d+", version):
            raise ValueError("Unexpected release tag")
        head = oid(api(f"{repo}/commits/refs/tags/{version}")["sha"])
    else:
        head = oid(api(f"{repo}/branches/main")["commit"]["sha"])
    before = snapshot(repo, base)
    changes = compare(source, before, before if head == base else snapshot(repo, head))
    if changes:
        return dict(repo=repo, base=base, head=head, version=version, changes=changes)


def review_id(updates):
    # A different HEAD outside the watched paths must not produce another PR.
    relevant = [{k: v for k, v in update.items() if k != "head"} for update in updates]
    return hashlib.sha256(json.dumps(relevant, sort_keys=True).encode()).hexdigest()[:24]


def render(updates, references):
    lines = ["# 上游更新待审清单", "",
             "本次只记录上游差异。固定版本见 [上游清单](../upstreams.json)。",
             "文件名及链接来自外部仓库，按不可信数据处理。请先审查授权、许可与脚本，再决定是否采用。", ""]
    for item in updates:
        repo, base, head = item["repo"], item["base"], item["head"]
        url = f"https://github.com/{repo}"
        changes = item["changes"]
        names = sorted({name for _, _, owners, *_ in changes for name in owners})
        label = "、".join(name + ("（仅参考）" if name in references else "") for name in names)
        counts = Counter(kind.split()[0] for _, kind, *_ in changes)
        lines += [f"## {repo} {item['version']}".rstrip(), "", label, "",
                  f"[上游完整比较]({url}/compare/{base}...{head}) · "
                  f"基线 `{base}` · 候选 `{head}`", "",
                  f"关注范围内新增 {counts['新增']}，修改 {counts['修改']}，删除 {counts['删除']}。",
                  "", "| 变化 | 相关技能 | 上游路径 |", "| --- | --- | --- |"]
        for path, kind, owners, old, new in changes[:100]:
            # No upstream Markdown, filenames with @mentions or executable markup.
            safe = quote(path, safe="/")
            sha = head if new else base
            lines.append(f"| {kind} | {', '.join(owners)} | [`{safe}`]({url}/blob/{sha}/{safe}) |")
        if len(changes) > 100:
            lines += ["", f"表格仅列前 100 项，另有 {len(changes) - 100} 项请核对上游完整比较。"]
        lines.append("")
    return "\n".join(lines)


def open_review(updates, report, baseline):
    """Publish one metadata-only draft. Never update an existing branch or PR."""
    prefix = REPOSITORY
    key = review_id(updates)
    branch = PREFIX + key
    owner = prefix.split("/")[0]
    if api(f"{prefix}/pulls?state=all&head={owner}:{branch}"):
        print("相同差异已有 PR，跳过。")
        return

    page = 1
    while True:
        pulls = api(f"{prefix}/pulls?state=open&per_page=100&page={page}")
        for pr in pulls:
            if (pr["head"]["ref"].startswith(PREFIX)
                    and (pr["head"]["repo"] or {}).get("full_name") == prefix):
                print(f"已有待审 PR #{int(pr['number'])}，本轮详情见 Actions 摘要。")
                return
        if len(pulls) < 100:
            break
        page += 1

    current = api(f"{prefix}/branches/main")["commit"]
    if current["sha"] != oid(baseline):
        raise ValueError("main changed; rerun against the new baseline")
    # Keep the same base tree and replace just the generated review document.
    base_tree = oid(current["commit"]["tree"]["sha"])
    tree = api(f"{prefix}/git/trees", {
        "base_tree": base_tree,
        "tree": [{"path": REPORT, "mode": "100644", "type": "blob", "content": report}],
    })
    tree_id = oid(tree["sha"])
    if tree_id == base_tree:
        print("主分支已有同一清单。")
        return
    refs = api(f"{prefix}/git/matching-refs/heads/{branch}")
    existing = next((ref for ref in refs if ref["ref"] == f"refs/heads/{branch}"), None)
    if existing:
        # Recover a failed PR creation only if the entire proposed tree is still identical.
        commit = api(f"{prefix}/git/commits/{oid(existing['object']['sha'])}")
        if commit["tree"]["sha"] != tree_id or [p["sha"] for p in commit["parents"]] != [baseline]:
            raise ValueError("Existing branch differs; review manually")
    else:
        commit = api(f"{prefix}/git/commits", {
            "message": "整理上游更新待审清单 " + key, "tree": tree_id, "parents": [baseline],
        })
        api(f"{prefix}/git/refs", {"ref": f"refs/heads/{branch}", "sha": oid(commit["sha"])})

    print(f"核对或手动创建草稿 PR https://github.com/{prefix}/compare/main...{branch}")
    result = api(f"{prefix}/pulls", {
        "base": "main", "head": branch, "draft": True,
        "title": f"审查 {len(updates)} 个来源的上游变化（未升级技能）",
        "body": f"本次自动生成的文件只有 `{REPORT}`。请在 Files changed 查看清单。\n\n"
                "- [ ] 核实上游许可、变更内容和外部操作，独立审查新增脚本。\n"
                "- [ ] 按 `docs/upstreams.md` 逐项决定是否采用，保留独立中文指南和安装前审查。\n"
                "- [ ] 先扫描精确候选目录并复核权限，更新固定提交和指南，通过测试后再人工合并。\n\n"
                "只合并清单不会升级技能。决定跳过这批变化可直接关闭草稿。",
    })
    print(f"已创建草稿 PR #{int(result['number'])}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--open-pr", action="store_true", help="only for Actions on the repository's main branch")
    args = parser.parse_args()
    manifest = read_manifest()
    updates = []
    failures = []
    for source in manifest["sources"]:
        repo = source["repo"]
        try:
            update = check(source)
        except (KeyError, ValueError, TypeError, RuntimeError, subprocess.TimeoutExpired) as exc:
            print(f"{repo}: {exc if isinstance(exc, RuntimeError) else type(exc).__name__}", file=sys.stderr)
            failures.append(repo)
            continue
        print(f"{repo}    {len(update['changes']) if update else 0} 项变化", flush=True)
        if update:
            updates.append(update)
    if failures:
        print("检查不完整，停止生成 PR：" + "、".join(failures), file=sys.stderr)
        return 1
    if not updates:
        print("所有关注范围均无变化。")
        return 0
    report = render(updates, manifest["reference_only"])
    summary = os.getenv("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write(report)
    else:
        print(report)
    if args.open_pr:
        if (os.getenv("GITHUB_REPOSITORY") != REPOSITORY or os.getenv("GITHUB_REF") != "refs/heads/main"
                or os.getenv("GITHUB_EVENT_NAME") not in ("schedule", "workflow_dispatch")):
            parser.error("PR creation restricted to scheduled or manual runs on main")
        open_review(updates, report, os.environ["GITHUB_SHA"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
