"""Read-only release classification against the latest stable GitHub Release."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
TAG = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
TOOLS = {
    "scripts/package_skills.py", "scripts/package_huawei_stack.py",
    "scripts/prepare_upstream.py", "scripts/review_install.py", "scripts/run_isolated.py",
    "scripts/validate_skill.py", "scripts/upstream-reviews.json", "upstreams.json",
}


@dataclass(frozen=True)
class Plan:
    kind: str
    tag: str
    reason: str


def deliverable(path):
    if path in TOOLS or path.startswith(("scripts/isolated/", "scripts/local_review/")):
        return not path.endswith(("/README.md", "/UPSTREAM.md"))
    # SKILL.md, command prompts, references and template assets are functional content.
    if path.startswith(("skills/", "plugins/")):
        return not re.fullmatch(r"(?:skills/[^/]+|plugins/[^/]+(?:/[^/]+)?)/(?:README|UPSTREAM|CHANGELOG)\.md", path)
    return False


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root)


def changes(root, base, head):
    if subprocess.run(["git", "merge-base", "--is-ancestor", base, head], cwd=root,
                      capture_output=True).returncode:
        raise ValueError("Missing or unrelated release history")
    data = git(root, "diff", "--name-only", "-z", "--no-renames", base, head, "--")
    return {p for p in data.decode().split("\0") if p and deliverable(p)}


def interfaces(root, ref):
    paths = git(root, "ls-tree", "-r", "--name-only", "-z", ref).decode().split("\0")
    result = set()
    for path in paths:
        if re.fullmatch(r"skills/[^/]+/SKILL\.md", path):
            result.add(path)
        elif re.fullmatch(r"plugins/[^/]+/stack\.json", path):
            names = json.loads(git(root, "show", f"{ref}:{path}"))
            result.update(f"{path}:{name}" for name in names)
        elif path == "upstreams.json":
            manifest = json.loads(git(root, "show", f"{ref}:{path}"))
            result.update("upstream:" + name for src in manifest["sources"] for name in src["targets"])
        elif re.fullmatch(r"plugins/[^/]+/[^/]+/(?:\.[^/]+/)?(?:plugin|package|gemini-extension|opencode)\.json", path):
            result.add(path)
    return result


def plan(previous, head, before=None, root=ROOT):
    version = TAG.fullmatch(previous)
    if not version or not re.fullmatch("[0-9a-f]{40}", head):
        raise ValueError("Expected stable vX.Y.Z and a full commit SHA")
    if before is not None:
        if not re.fullmatch("[0-9a-f]{40}", before):
            raise ValueError("Invalid push baseline")
        if not changes(root, before, head):
            return Plan("skip", "", "本次推送未改动交付内容")
    ref = f"refs/tags/{previous}"
    delta = changes(root, ref, head)
    if not delta:
        return Plan("skip", "", "相对上次正式版没有交付差异")
    old, new = interfaces(root, ref), interfaces(root, head)
    if old - new:
        return Plan("hold", "", "移除或改名了技能、插件入口、Stack 成员或上游目标，需人工决定版本")
    major, minor, patch = map(int, version.groups())
    if new - old:
        return Plan("minor", f"v{major}.{minor + 1}.0", f"新增 {len(new - old)} 项可用入口或成员")
    return Plan("patch", f"v{major}.{minor}.{patch + 1}", f"更新 {len(delta)} 个交付文件")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", required=True)
    parser.add_argument("--before", help="Commit before this main push")
    parser.add_argument("--head", default=git(ROOT, "rev-parse", "HEAD").decode().strip())
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = plan(args.previous, args.head, args.before)
    print(f"### 版本判断 · {result.kind}\n\n{result.reason}。基线 `{args.previous}`，"
          f"候选 `{result.tag or '不发布'}`。")
    if args.output:
        with args.output.open("a", encoding="utf-8") as stream:
            print(f"previous={args.previous}\ntag={result.tag}", file=stream)


if __name__ == "__main__":
    main()
