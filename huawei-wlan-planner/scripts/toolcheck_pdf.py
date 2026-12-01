"""用合成单页 PDF 检查本机 Poppler 命令。"""

import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile


MARKER = b"CADPROBE42"


def _sample_pdf():
    stream = b"BT /F1 12 Tf 12 32 Td (" + MARKER + b") Tj ET\n"
    objects = (
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 144 72] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"endstream",
    )
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf.extend(b"%d 0 obj\n" % index + obj + b"\nendobj\n")
    xref = len(pdf)
    count = len(objects) + 1
    pdf.extend(b"xref\n0 %d\n0000000000 65535 f \n" % count)
    for offset in offsets:
        pdf.extend(b"%010d 00000 n \n" % offset)
    pdf.extend(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (count, xref))
    return pdf


def _probe(name, executable, folder, env):
    (folder / "page.pdf").write_bytes(_sample_pdf())
    arguments = {
        "pdftoppm": ["-r", "72", "-png", "-singlefile", "page.pdf", "render"],
        "pdftotext": ["-enc", "UTF-8", "page.pdf", "-"],
        "pdfinfo": ["page.pdf"],
    }
    isolated_env = dict(env, LC_ALL="C", TMPDIR=str(folder),
                        XDG_CACHE_HOME=str(folder / "cache"), XDG_CONFIG_HOME=str(folder / "config"))
    result = subprocess.run([executable, *arguments[name]], cwd=folder, env=isolated_env,
                            capture_output=True, timeout=10, check=False)
    if result.returncode:
        raise ValueError(f"命令退出码为 {result.returncode}")
    if name == "pdftoppm":
        png = folder / "render.png"
        if not png.is_file():
            raise ValueError("命令未生成 PNG 文件")
        with png.open("rb") as file:
            header = file.read(24)
        expected = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + struct.pack(">II", 144, 72)
        if header != expected:
            raise ValueError("渲染结果的 PNG 文件头或像素尺寸不符")
        return "已将单页 PDF 渲染为 144 × 72 像素的 PNG"
    if name == "pdftotext":
        if MARKER not in result.stdout.split():
            raise ValueError("输出中缺少测试页的已知文字")
        return "已从测试页提取已知文字"
    if not any(line.split() == [b"Pages:", b"1"] for line in result.stdout.splitlines()):
        raise ValueError("未读出预期的单页页数")
    return "已读出测试 PDF 的页数为 1"


def check_pdf(work, env):
    """在 work 的临时子目录中分别检查三个命令，仅从 env 的 PATH 查找。"""
    checks = []
    for name in ("pdftoppm", "pdftotext", "pdfinfo"):
        path = shutil.which(name, path=env["PATH"]) if env.get("PATH") else None
        if path is None:
            checks.append({"key": name, "status": "MISSING", "detail": "指定的 PATH 中未找到此命令"})
            continue
        executable = os.path.abspath(path)
        try:
            with tempfile.TemporaryDirectory(dir=work, prefix="pdf-check-") as tmp:
                detail = _probe(name, executable, Path(tmp).resolve(), env)
            status = "PASS"
        except subprocess.TimeoutExpired:
            status, detail = "FAILED", "试用超过 10 秒"
        except (OSError, ValueError) as error:
            status, detail = "FAILED", f"试用失败，{error}"
        checks.append({"key": name, "status": status, "detail": detail, "path": executable})
    return checks
