"""Run selected operations from pinned originals without installing either skill."""

import argparse
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import review_install as gate
from check_upstreams import read_manifest
from prepare_upstream import materialize, pinned_repo

OPERATIONS = {
    "docx": {"pdf": ".pdf", "accept-changes": ".docx", "validate": ".txt"},
    "skill-creator": {"static": ".html", "validate": ".txt"},
}
RUNTIME = HERE / "isolated"


def approved_files(name):
    """Only this private path accepts the exact reviewed findings. Never expose an install tree."""
    policy = json.loads((HERE / "upstream-reviews.json").read_text(encoding="utf-8"))
    isolation = policy["isolated_only"]
    manifest = read_manifest()
    item = isolation["skills"][name]
    pin = isolation["base"]
    sources = [s for s in manifest["sources"] if name in s["targets"]]
    path = "skills/" + name
    gate.require(len(sources) == 1 and sources[0]["repo"] == isolation["repo"] == "anthropics/skills"
                 and sources[0]["base"] == pin == manifest["blocked"].get(name)
                 and sources[0]["targets"][name] == [path] and policy["scanner"] == gate.CISCO_VERSION,
                 "来源、版本或隔离策略不匹配，请重新复核。")
    expected = item["windows_sha256" if os.name == "nt" else "sha256"]
    files = {}
    with tempfile.TemporaryDirectory(prefix="cece-original-") as tmp:
        folder = Path(tmp) / name
        with pinned_repo(sources[0]) as git:
            materialize(git, pin + ":" + path, folder)
        # Archive exactly the bytes hashed, without reopening candidate files after the scan.
        gate.require(gate.snapshot_hash(folder, capture=files) == expected, "原版目录摘要不匹配。")
        args = argparse.Namespace(skill=folder, supply_chain_only=False, cisco_only=False,
                                  upstream=False, install=False, scanner=None)
        report, code = gate.review(args)
        gate.require(code == 1 and report["status"] == "BLOCKED" and report["sha256"] == expected
                     and report["supply_chain"]["count"] == 0 and report["sentry"]["coverage"]["complete"]
                     and gate.exact_findings(report["cisco"], item),
                     "扫描不完整、发现投毒特征或告警变化，已停止。")
    print(f"仅限隔离运行 · {name} · {pin} · SHA-256 {expected}", file=sys.stderr)
    return files


def read_file(path):
    info = path.lstat()
    gate.require(stat.S_ISREG(info.st_mode) and not gate.link(info) and info.st_nlink == 1
                 and 0 < info.st_size <= gate.MAX_TOTAL, "输入必须是大小合规的独立普通文件。")
    with path.open("rb") as stream:
        gate.require(os.path.samestat(info, os.fstat(stream.fileno())), "输入发生变化。")
        data = stream.read(gate.MAX_TOTAL + 1)
    gate.require(len(data) == info.st_size, "输入大小发生变化。")
    return data


def inputs(name, action, source):
    if name == "docx":
        gate.require(source.suffix.lower() == ".docx", "仅接受 .docx 文件。")
        return {"source.docx": read_file(source)}
    if action == "validate":
        gate.require(source.name == "SKILL.md", "请指定待校验的 SKILL.md 文件。")
        return {"SKILL.md": read_file(source)}
    # Only copy report data from a dedicated evaluation directory, never mount a workspace.
    gate.require(not gate.link(source.lstat()) and source.is_dir(), "请指定独立的评估目录。")
    files = {}
    gate.snapshot_hash(source.resolve(), collection=True, capture=files)
    selected = {}
    for key, data in files.items():
        parts = key.split("/")
        if any(p.startswith(".") or p in ("node_modules", "__pycache__", "inputs", "skill")
               for p in parts):
            continue
        if parts[-1] in ("eval_metadata.json", "grading.json", "transcript.md") or (
                len(parts) >= 2 and parts[-2] == "outputs" and
                Path(key).suffix.lower() in {".txt", ".md", ".json", ".csv", ".xml", ".html", ".yaml", ".yml"}):
            selected[key] = data
    gate.require(any("/outputs/" in "/" + key for key in selected), "评估目录缺少 outputs 下的文本结果。")
    return selected


def local_docker():
    docker = shutil.which("docker")
    gate.require(docker and Path(docker).is_absolute(), "未找到可信 Docker CLI。")
    gate.require(not os.getenv("DOCKER_HOST"), "请使用本地 Docker context，勿指定 DOCKER_HOST。")
    def query(*args):
        result = subprocess.run([docker, "context", *args], capture_output=True, timeout=15, check=True)
        return result.stdout.decode().strip()
    context = query("show")
    gate.require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", context), "Docker context 无效。")
    endpoint = query("inspect", context, "--format", '{{(index .Endpoints "docker").Host}}')
    gate.require(endpoint.startswith(("unix:///", "npipe:////./pipe/")), "拒绝远程 Docker 服务。")
    return [docker, "--context", context]


def build_image(docker):
    # The build gets just the trusted Dockerfile, before any input is read.
    with tempfile.TemporaryDirectory() as tmp:
        iid = Path(tmp) / "id"
        subprocess.run([*docker, "build", "--iidfile", str(iid), "-"],
                       input=(RUNTIME / "Dockerfile").read_bytes(), capture_output=True,
                       check=True, timeout=900)
        image = iid.read_text(encoding="ascii").strip()
    gate.require(re.fullmatch(r"sha256:[0-9a-f]{64}", image), "无法确定镜像 ID。")
    return image


def execute(docker, image, operation, files, data):
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as bundle:
        for prefix, entries in (("official", files), ("input", data)):
            for key, value in entries.items():
                bundle.writestr(prefix + "/" + key, value)
    command = [
        *docker, "run", "--rm", "-i", "--init", "--pull=never", "--network=none", "--ipc=none",
        "--read-only", "--security-opt=no-new-privileges", "--cap-drop=ALL", "--user=65534:65534",
        "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=384m,mode=1777", "--pids-limit=96",
        "--memory=1g", "--cpus=2", "--log-driver=none", "--entrypoint=/usr/bin/python3",
        image, "-I", "-B", "-c", (RUNTIME / "worker.py").read_text(encoding="utf-8"), operation,
    ]
    result = subprocess.run(command, input=archive.getvalue(), capture_output=True, check=True, timeout=150)
    gate.require(0 < len(result.stdout) <= gate.MAX_TOTAL, "输出缺失或超过限制。")
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("skill", choices=list(OPERATIONS))
    parser.add_argument("action", choices=sorted({a for group in OPERATIONS.values() for a in group}))
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    name, action, dest = args.skill, args.action, args.output
    if action not in OPERATIONS[name] or dest.suffix.lower() != OPERATIONS[name][action]:
        parser.error("不支持该组合或输出扩展名，请查看 INSTALL.md#isolated。")
    phase = "检查路径和本地 Docker"
    try:
        gate.require(not os.path.lexists(dest) and dest.parent.is_dir(), "目标已存在或父目录不存在。")
        docker = local_docker()
        phase = "获取并复核原版"
        files = approved_files(name)
        phase = "准备本地 Linux 镜像"
        image = build_image(docker)
        phase = "读取指定输入"
        data = inputs(name, action, args.input)
        phase = "执行隔离任务并验证结果"
        output = execute(docker, image, name + "/" + action, files, data)
        if action == "validate":
            gate.require(output.startswith((b"PASS\n", b"FAIL\n")), "校验器未返回结论。")
        phase = "保存到新文件"
        with dest.open("xb") as stream:
            stream.write(output)
    except (gate.ReviewError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        # Never print raw Docker commands, workspace data or external error bodies.
        detail = str(error) if isinstance(error, gate.ReviewError) else type(error).__name__
        print(f"已停止 · {phase} · {detail}", file=sys.stderr)
        return 1
    if action == "validate" and output.startswith(b"FAIL\n"):
        print("校验未通过，原因已写入指定的文本报告。", file=sys.stderr)
        return 1
    print(f"完成 · {len(output)} 字节 · 未安装技能")
    return 0


if __name__ == "__main__":
    sys.exit(main())
