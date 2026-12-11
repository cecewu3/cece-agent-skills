"""用本地项目资料制作方案评审包。输出到新目录，不覆盖输入或上次交付。"""

from pathlib import Path
import csv, zipfile, shutil, re, os, sys, argparse, subprocess, tempfile
import fitz
from lxml import etree as E
import budget, document, graphs
from model import digest, init
from checks import check, W
from budget import require


def office():
    candidates = [
        os.getenv("SOFFICE"),
        shutil.which("soffice"),
        shutil.which("libreoffice"),
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        r"C:\Program Files\LibreOffice\program\soffice.exe",
    ]
    for name in candidates:
        if name and Path(name).is_file():
            return str(Path(name).resolve())
    raise ValueError("未检测到 LibreOffice，安装后可用 SOFFICE 指定可执行文件的绝对路径。")


def render(doc):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        profile = root / "profile"
        user = profile / "user"
        user.mkdir(parents=True)
        if (
            sys.platform.startswith("linux")
            and Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc").is_file()
        ):
            data = "".join(
                '<item oor:path="/org.openoffice.Office.Writer/DefaultFontCJK"><prop oor:name="'
                + k
                + '" oor:op="fuse"><value>Noto Sans CJK SC</value></prop></item>'
                for k in ["Standard", "Heading", "List", "Caption", "Index"]
            )
            (user / "registrymodifications.xcu").write_text(
                '<oor:items xmlns:oor="http://openoffice.org/2001/registry">' + data + "</oor:items>",
                encoding="utf8",
            )
        cmd = [
            office(),
            "-env:UserInstallation=" + profile.as_uri(),
            "--headless",
            "--norestore",
            "--convert-to",
            "pdf",
            "--outdir",
            str(root),
            str(doc.resolve()),
        ]
        subprocess.run(
            cmd,
            check=True,
            timeout=120,
            env={**os.environ, "XDG_CACHE_HOME": str(root / "cache")},
            capture_output=True,
        )
        pdf = doc.with_suffix(".pdf")
        require((root / pdf.name).exists(), "PDF 导出失败，请检查 LibreOffice 及中文字体")
        shutil.copyfile(root / pdf.name, pdf)
    with fitz.open(pdf) as preview:
        pages = [p for lvl, title, p in preview.get_toc() if lvl == 1][1:]
        length = len(preview)
    # Populate cached page numbers even for viewers that do not update Word fields.
    with zipfile.ZipFile(doc) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    for name in ["word/document.xml", "word/footer1.xml"]:
        root = E.fromstring(parts[name])
        for t in root.iter(W + "instrText"):
            code = t.text.strip()
            if code.startswith("PAGEREF"):
                value = pages[int(re.search(r"Section(\d+)", code)[1]) - 1]
            elif code == "NUMPAGES":
                value = length
            else:
                continue
            t.getparent().getnext().find(W + "t").text = str(value)
        parts[name] = E.tostring(root, encoding="utf-8", xml_declaration=True, standalone=True)
    with zipfile.ZipFile(doc, "w", zipfile.ZIP_DEFLATED) as z:
        for name, buf in parts.items():
            z.writestr(name, buf)
    return pdf


def acceptance(m, folder):
    p, b, titles, no, req, files = m

    def safe(x):
        s = str(x)
        return "'" + s if s.lstrip().startswith(("=", "+", "-", "@")) else s

    with (folder / "需求与验收表.csv").open("w", encoding="utf-8-sig", newline="") as out:
        w = csv.writer(out)
        w.writerow(
            "project,site,building,requirement_id,scope,requirement,requirement_source,survey_ref,design_ref,acceptance_method,acceptance_target,result,status,result_evidence,owner,next_action".split(
                ","
            )
        )
        for rid, key, label, old, benefit, method, target, proof, owner in req:
            parts = [z[0] for z in b["zones"] if key != "无线" or z[2]]
            w.writerow(
                [
                    safe(x)
                    for x in [
                        p["项目"],
                        p["园区"],
                        p["楼栋"],
                        rid,
                        "、".join(parts),
                        label + " · " + benefit,
                        "N1",
                        "S1",
                        p["编号"] + " / " + p["版本"] + " / 第 " + str(no[key]) + " 章",
                        method,
                        target,
                        "",
                        "PENDING",
                        "",
                        owner,
                        "确认门槛并实测，留存" + proof,
                    ]
                ]
            )


def output(model, source, folder, blank):
    p, b, titles, no, req, files = model
    stem = "网络建设技术方案书" + ("－可编辑模板" if blank else "")
    graphs.generate(folder, b["wireless"], source / "图纸" if p["使用自备图纸"] and not blank else None)
    if not blank:
        budget.write(b, folder / "设备清单.xlsx")
        acceptance(model, folder)
        for f in files.values():
            (folder / "附件").mkdir(exist_ok=True)
            shutil.copyfile(f, folder / "附件" / f.name)
    doc = folder / (stem + ".docx")
    document.make(model, doc, folder, blank)
    render(doc)
    if blank:
        with (
            zipfile.ZipFile(doc) as sourcezip,
            zipfile.ZipFile(doc.with_suffix(".dotx"), "w", zipfile.ZIP_DEFLATED) as z,
        ):
            for f in sourcezip.namelist():
                buf = sourcezip.read(f)
                if f == "[Content_Types].xml":
                    buf = buf.replace(b"wordprocessingml.document.main+xml", b"wordprocessingml.template.main+xml")
                z.writestr(f, buf)
    report = check(model, folder, blank, stem)
    report += [
        "",
        "## 人工复核",
        "",
        "正式签发前由项目负责人确认型号、标准、业务门槛、原件版本、分发范围和图纸内容。自动检查不验证设备的现场表现或真实授权。",
    ]
    report += ["", "## 文件摘要（SHA-256）", ""]
    report += [f"- {f.relative_to(folder)}  {digest(f)}" for f in sorted(folder.rglob("*")) if f.is_file()]
    (folder / "交付检查.md").write_text("# 交付前检查\n\n" + "\n".join(report) + "\n", encoding="utf-8")
    return report


def run(source, target, blank=False):
    source = Path(source).resolve()
    target = Path(target).resolve()
    require(not target.exists(), "请指定未使用的输出目录，避免覆盖已有记录。")
    model = init(source)
    target.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        folder = Path(tmp) / "result"
        folder.mkdir()
        report = output(model, source, folder, blank)
        folder.rename(target)
    print("检查通过，文件已生成至", target)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=document.ASSETS / "project")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--template", action="store_true", help="按章节开关生成留空的 DOCX、DOTX 与 PDF")
    args = parser.parse_args()
    try:
        run(args.project, args.out, args.template)
    except Exception as exc:
        print("生成中止，未交付未通过检查的文件。", str(exc), file=sys.stderr)
        sys.exit(1)
