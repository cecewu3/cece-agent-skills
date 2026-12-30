"""Internal entry point, executed only in a disposable Linux container."""

import html
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import zipfile


def check_environment():
    status = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines())
    tmp = next(line.split() for line in Path("/proc/mounts").read_text().splitlines()
               if line.split()[1] == "/tmp")
    if (os.getuid() != 65534 or int(status["CapEff"], 16) or int(status["NoNewPrivs"]) != 1
            or not os.statvfs("/").f_flag & os.ST_RDONLY or os.listdir("/sys/class/net") != ["lo"]
            or tmp[2] != "tmpfs" or not {"noexec", "nodev", "nosuid"} <= set(tmp[3].split(","))
            or os.listdir("/tmp")):
        raise RuntimeError("Missing isolation")


def run(script, *args, validation=False):
    # Execute a fixed original entry point, with only system tools and the private home.
    result = subprocess.run(["/usr/bin/python3", "-B", "/tmp/official/" + script, *args],
                            env={"PATH": "/usr/bin:/bin", "HOME": "/tmp/home", "TMPDIR": "/tmp",
                                 "LANG": "C.UTF-8", "PYTHONNOUSERSITE": "1"},
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT if validation else subprocess.DEVNULL,
                            timeout=90, check=False)
    if validation and result.returncode in (0, 1) and not result.stdout.startswith(b"Traceback"):
        return (b"PASS" if not result.returncode else b"FAIL") + b"\n" + result.stdout
    result.check_returncode()
    return result.stdout


def static_report():
    # Keep the upstream viewer and generated file inside the container. Only inert
    # text goes to the user's browser, never viewer scripts, external assets or attachments.
    run("eval-viewer/generate_review.py", "input", "--static", "review.html")
    text = Path("review.html").read_text()
    data, _ = json.JSONDecoder().raw_decode(text.split("const EMBEDDED_DATA = ", 1)[1])
    page = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
            """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">""",
            "<title>技能评估报告</title><style>body{max-width:56rem;margin:3rem auto;padding:0 1rem;"
            "font:16px/1.6 system-ui;color:#162535}article{border-top:2px solid #28616d;margin:2rem 0}"
            "pre{white-space:pre-wrap;overflow-wrap:anywhere;padding:1rem;background:#f2f5f7}</style>",
            f"<h1>技能评估报告</h1><p>共 {len(data['runs'])} 组结果 · 离线只读</p>"]
    for item in data["runs"]:
        page.append(f"<article><h2>{html.escape(item['id'])}</h2><h3>任务</h3>"
                    f"<pre>{html.escape(item['prompt'])}</pre>")
        for output in item["outputs"]:
            body = output.get("content", "非文本附件，仅列文件名")
            page.append(f"<h3>{html.escape(output['name'])}</h3><pre>{html.escape(body)}</pre>")
        if item["grading"]:
            grading = json.dumps(item["grading"], ensure_ascii=False, indent=2)
            page.append(f"<h3>评分</h3><pre>{html.escape(grading)}</pre>")
        page.append("</article>")
    return ("".join(page) + "</html>").encode()


def document(path):
    from defusedxml import ElementTree
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        if (len(entries) > 4096 or sum(i.file_size for i in entries) > 128 * 1024 * 1024
                or len({i.filename.casefold() for i in entries}) != len(entries)
                or any(i.filename.lower().endswith("vbaproject.bin") for i in entries)
                or b"macroenabled" in archive.read("[Content_Types].xml").lower()):
            raise ValueError("Unsupported document")
        return ElementTree.fromstring(archive.read("word/document.xml"))


def operation(name):
    if name == "skill-creator/static":
        return static_report()
    if name == "skill-creator/validate":
        return run("scripts/quick_validate.py", "input", validation=True)
    if name not in ("docx/validate", "docx/pdf", "docx/accept-changes"):
        raise ValueError("Unsupported operation")
    src = "input/source.docx"
    document(src)
    if name == "docx/validate":
        return run("scripts/office/validate.py", src, validation=True)
    if name == "docx/pdf":
        run("scripts/office/soffice.py", "--headless", "--convert-to", "pdf", "--outdir", ".", src)
        result = Path("source.pdf").read_bytes()
        if not result.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF")
        return result
    run("scripts/accept_changes.py", src, "accepted.docx")
    # The upstream helper can report success on timeout. Check the resulting document too.
    tree = document("accepted.docx")
    if any(node.tag.split("}")[-1] in {"ins", "del", "moveFrom", "moveTo"} for node in tree.iter()):
        raise ValueError("Tracked changes remain")
    return Path("accepted.docx").read_bytes()


def main():
    signal.alarm(110)
    check_environment()
    os.chdir("/tmp")
    Path("home").mkdir(mode=0o700)
    with zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read())) as files:
        for path in files.namelist():
            if not path.startswith(("official/", "input/")) or ".." in path.split("/") or "\\" in path:
                raise ValueError("Unexpected path")
            dest = Path(path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(files.read(path))
    output = operation(sys.argv[1])
    if not output or len(output) > 50 * 1024 * 1024:
        raise ValueError("Invalid output size")
    sys.stdout.buffer.write(output)


if __name__ == "__main__":
    main()
