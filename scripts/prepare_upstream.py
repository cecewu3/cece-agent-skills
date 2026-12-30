"""Stage pinned upstream Git blobs outside the project. No checkout, hooks or installation."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import shutil
import stat
import subprocess
import sys
import tempfile
import unicodedata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_upstreams import read_manifest
from review_install import MAX_ENTRIES, MAX_FILE, MAX_TOTAL, ReviewError, snapshot_hash


def git(directory, *args, data=None):
    # Ignore inherited Git repositories, URL rewrites, filters, hooks and credentials.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0",
               GIT_ALLOW_PROTOCOL="https", GIT_NO_REPLACE_OBJECTS="1")
    result = subprocess.run(["git", *args], cwd=directory, env=env, input=data,
                            capture_output=True, timeout=180)
    if result.returncode:
        raise ValueError(f"Git {args[0]} failed. Check Git, network and the pinned commit.")
    return result.stdout


def materialize(repo, revision, folder):
    entries = git(repo, "ls-tree", "-rlz", revision)
    objects = []
    total = 0
    names = set()
    for item in entries.split(b"\0"):
        if not item:
            continue
        info, raw = item.split(b"\t", 1)
        mode, kind, sha, size = info.split()
        name = raw.decode("utf-8")
        key = unicodedata.normalize("NFC", name).casefold()
        if (mode not in (b"100644", b"100755") or kind != b"blob" or key in names
                or not name.isprintable() or "\\" in name or ":" in name
                or any(part in ("", ".", "..", ".git") or part.endswith((" ", "."))
                       or PureWindowsPath(part).is_reserved() for part in key.split("/"))):
            raise ValueError("Unsafe file type or path in upstream tree")
        names.add(key)
        total += int(size)
        if int(size) > MAX_FILE or total > MAX_TOTAL or len(names) > MAX_ENTRIES:
            raise ValueError("Upstream exceeds review limits")
        objects.append((name, mode, sha, int(size)))
    if not objects:
        raise ValueError("Empty upstream tree")
    # Read raw objects, without Git archive attributes, line-ending or smudge filters.
    batch = git(repo, "cat-file", "--batch", data=b"".join(o[2] + b"\n" for o in objects))
    folder.mkdir()
    offset = 0
    for name, mode, sha, size in objects:
        header = sha + b" blob " + str(size).encode() + b"\n"
        if not batch.startswith(header, offset):
            raise ValueError("Unexpected Git object")
        offset += len(header)
        payload = batch[offset:offset + size]
        if batch[offset + size:offset + size + 1] != b"\n":
            raise ValueError("Incomplete Git object")
        offset += size + 1
        blob = b"blob " + str(size).encode() + b"\0" + payload
        if hashlib.sha1(blob, usedforsecurity=False).hexdigest().encode() != sha:
            raise ValueError("Git blob mismatch")
        dest = folder / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as stream:
            stream.write(payload)
        if os.name != "nt" and mode == b"100755":
            dest.chmod(stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)
    if offset != len(batch):
        raise ValueError("Incomplete Git data")
    return len(objects)


def review(directory, digest):
    entries = sorted(directory.rglob("SKILL.md"))
    if not entries:
        raise ValueError("No skill to review")
    for entry in entries:
        result = subprocess.run([sys.executable, "-I", "-B", str(HERE / "review_install.py"),
                                 str(entry.parent), "--upstream"], capture_output=True, timeout=420)
        report = json.loads(result.stdout)
        print(json.dumps({"path": entry.relative_to(directory.parent).as_posix(), "review": report}),
              flush=True)
        if "conditional_review" in report:
            print("有条件放行 ·", report["conditional_review"]["condition"], flush=True)
        if result.returncode or report.get("status") != "REVIEW_REQUIRED":
            return 1 if result.returncode == 1 else 2
    if snapshot_hash(directory, collection=True) != digest:
        raise ValueError("Candidate changed during review")
    return 0


@contextmanager
def pinned_repo(source):
    with tempfile.TemporaryDirectory(prefix="upstream-objects-") as tmp:
        git(tmp, "init", "--bare", "--template=")
        base = source["base"]
        git(tmp, "-c", "fetch.fsckObjects=true", "fetch", "--no-tags", "--depth=1",
            "https://github.com/" + source["repo"] + ".git", base)
        if git(tmp, "rev-parse", "FETCH_HEAD^{commit}").decode().strip() != base:
            raise ValueError("Wrong upstream commit")
        yield tmp


def prepare(name, source, paths):
    stage = Path(tempfile.mkdtemp(prefix="upstream-review-")).resolve()
    try:
        candidates = []
        base = source["base"]
        with pinned_repo(source) as tmp:
            for path in paths:
                directory = stage / (name if path == "." or name == "pstack" else path.rsplit("/", 1)[-1])
                count = materialize(tmp, base if path == "." else base + ":" + path, directory)
                if not (directory / (".claude-plugin/plugin.json" if path == "harness/pstack/claude-code" else
                                     "plugin.json" if name == "pstack" else "SKILL.md")).is_file():
                    raise ValueError("Missing upstream entry")
                findings = []
                digest = snapshot_hash(directory, findings=findings, collection=name == "pstack")
                if findings:
                    print(json.dumps({"status": "BLOCKED", "findings": findings[:20]}))
                    return 1
                print(f"{directory.name}  {count} files  SHA-256 {digest}")
                candidates.append((directory, digest))
        for directory, digest in candidates:
            status = review(directory, digest)
            if status:
                print("已停止，未保留候选。请检查报告，勿修改原版绕过检查。", file=sys.stderr)
                return status
        print(f"REVIEW_REQUIRED · 未安装。请人工复核全部文件、权限和依赖。\n{stage}")
        stage = None
        return 0
    finally:
        if stage is not None:
            shutil.rmtree(stage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    manifest = read_manifest()
    targets = {name: (s, paths) for s in manifest["sources"] for name, paths in s["targets"].items()
               if name not in manifest["reference_only"]}
    parser.add_argument("name", choices=sorted(targets))
    parser.add_argument("--claude", action="store_true", help="select the official pstack Claude Code adapter")
    args = parser.parse_args()
    source, paths = targets[args.name]
    if args.claude and args.name != "pstack":
        parser.error("--claude is for pstack only")
    if args.name in ("docx", "skill-creator"):
        print("BLOCKED · 仅允许使用 scripts/run_isolated.py 的隔离操作。详见 INSTALL.md#isolated", file=sys.stderr)
        return 1
    if manifest["blocked"].get(args.name) == source["base"]:
        print(f"BLOCKED · {args.name} 当前固定提交暂停使用。详见 docs/upstreams.md。", file=sys.stderr)
        return 1
    if args.name == "pstack":
        paths = ["harness/pstack/claude-code" if args.claude else "pstack"]
    else:
        paths = [p for p in paths if not p.endswith(".md")]
    print(source["repo"], source["base"])
    return prepare(args.name, source, paths)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.TimeoutExpired, ValueError, ReviewError) as error:
        print("ERROR · 已停止。", str(error) if isinstance(error, (ReviewError, ValueError))
              else type(error).__name__, file=sys.stderr)
        sys.exit(2)
