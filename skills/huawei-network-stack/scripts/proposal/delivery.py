"""Select Word and Excel templates for a Huawei enterprise project. No network or upload."""

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
import zipfile
import fitz
from docx.image.image import Image
from lxml import etree as ET
import build
import records
from budget import require
from library import ASSETS, CATALOG, STAGES, blank, form
from model import init, digest, starter
from registers import BOOKS, write

PROFILES = json.loads((ASSETS / "profiles.json").read_text(encoding="utf-8"))
EXPERTS = json.loads((ASSETS / "experts.json").read_text(encoding="utf-8"))
DEFAULT = json.loads((ASSETS / "交付设置示例.json").read_text(encoding="utf-8"))


def image_file(config, name, logo=False):
    path = config.parent / name
    require(
        path.name == name
        and path.is_file()
        and not path.is_symlink()
        and path.resolve().parent == config.parent.resolve(),
        "图片应位于配置同级，使用本地文件名",
    )
    require(
        path.stat().st_size <= 12 * 1024 * 1024 and path.suffix.lower() in [".png", ".jpg", ".jpeg"],
        "请使用 12 MB 以内的 PNG 或 JPEG",
    )
    img = Image.from_file(str(path))
    ratio = img.px_width / img.px_height
    require(
        img.content_type in ("image/jpeg", "image/png") and img.px_width * img.px_height <= 36000000,
        "请核对图片格式及尺寸",
    )
    require(
        (0.5 <= ratio <= 5) if logo else (1.22 <= ratio <= 2.1), "标志宽高比限 0.5 到 5，封面宽高比限 1.22 到 2.1"
    )
    return path


def settings(mode, industry, config=None):
    c = DEFAULT.copy()
    if config:
        raw = json.loads(config.read_text(encoding="utf-8-sig"))
        require(isinstance(raw, dict) and raw.keys() <= c.keys(), "未知交付设置，请按示例填写")
        require(all(type(value) == type(c[key]) for key, value in raw.items()), "配置中的开关必须用 JSON 布尔值")
        c.update(raw)
    blind = mode == "投标" and not c["投标允许署名"]
    sector, color, focus, question = PROFILES["行业"][industry]
    profile = dict(
        mode=mode,
        sector=sector,
        focus=focus,
        question=question,
        blind=blind,
        color="191919" if blind else color,
        originals=c["随附获准原件"],
        commercial=c["允许商务分册"],
    )
    require(not profile["originals"] or mode == "建设实施", "原件仅可在已授权的建设实施中随附")
    require(not profile["commercial"] or mode in ("投标", "建设实施"), "技术交流不生成商务分册")
    if c["标志"] or c["封面图片"] or c["品牌色"]:
        require(not blind and c["允许使用品牌"], "未授权品牌或匿名投标，不允许指定品牌素材")
        if c["品牌色"]:
            require(re.fullmatch("[0-9a-fA-F]{6}", c["品牌色"]), "品牌色使用六位 HEX 色值")
            rgb = bytes.fromhex(c["品牌色"])
            require(sum(c * v for c, v in zip(rgb, (0.213, 0.715, 0.072))) < 155, "请使用在白底上对比度较高的深色")
            profile["color"] = c["品牌色"].upper()
        if c["标志"]:
            profile["logo"] = image_file(config, c["标志"], True)
        if c["封面图片"]:
            profile["cover"] = image_file(config, c["封面图片"])
    return profile


def select(mode, scope, pick, profile):
    preset = PROFILES["场景"][mode]
    keys = list(dict.fromkeys(pick or (preset["数通"] + preset["安全"] if scope == "联合" else preset[scope])))
    require(keys and all(k in CATALOG or k in BOOKS for k in keys), "未知模板编号，请先执行 --list")
    if "W12" in keys:
        require(profile["commercial"], "生成 W12 需明确授权商务分册")
    elif profile["commercial"] and not pick:
        keys.append("W12")
    return keys


def verify_technical(folder, profile):
    money = re.compile(r"含税|未税|万元|人民币|单价|税额|报价明细|投资估算|[￥¥$]\s*[0-9]|\d[\d,]*(?:\.\d+)?\s*元")
    # Search visible text as well as hidden workbook strings, DOCX properties and comments.
    for file in folder.rglob("*"):
        if file.is_dir():
            continue
        rel = file.relative_to(folder)
        if rel.parts[0] == "商务分册":
            continue
        if "附件" in rel.parts:
            require(profile["originals"], "原件未获准随附")
            continue
        texts = []
        if file.suffix in (".xlsx", ".docx", ".dotx"):
            with zipfile.ZipFile(file) as z:
                for part in z.namelist():
                    if not part.endswith(".xml"):
                        continue
                    root = ET.fromstring(
                        z.read(part), parser=ET.XMLParser(resolve_entities=False, no_network=True)
                    )
                    for node in root.iter():
                        if ET.QName(node).localname in ("definedName", "f"):
                            continue
                        if node.text and node.text.strip():
                            texts.append(node.text)
                if profile["blind"] and file.suffix in (".docx", ".dotx"):
                    require(
                        not any(
                            p.startswith("word/media/") and not p.endswith(("/image1.png", "/image2.png"))
                            for p in z.namelist()
                        ),
                        "匿名册出现额外图片",
                    )
        elif file.suffix == ".pdf":
            with fitz.open(file) as doc:
                texts.extend(p.get_text() for p in doc)
        elif file.suffix in (".drawio", ".csv"):
            texts = [file.read_text(encoding="utf-8-sig")]
        require(not any(money.search(t) for t in texts), f"{file.name} 含疑似金额或价格字段，复核资料后重试")


def deliver(target, mode, industry, scope, pick=None, config=None, project=None, expert=None, inputs=None):
    profile = settings(mode, industry, config)
    require(not (profile["blind"] and (project or inputs)), "匿名投标仅生成中性空表，禁用自动带入客户资料")
    campus = init(project, profile) if project else None
    meta, docs, books = records.load(inputs, campus) if inputs else ({}, {}, {})
    if expert:
        require(not pick, "--expert 与 --pick 只选一种")
        pick = [key for name in expert for key in EXPERTS[name]]
    elif inputs and not pick:
        pick = (["A05"] if project else []) + list(docs) + list(books)
    keys = select(mode, scope, pick, profile)
    require(set(docs).union(books) <= set(keys), "交付记录存在未选择的编号，请核对 --pick")
    if project:
        require("A05" in keys, "--project 只填充 A05 园区方案，请显式选择 A05")
    require(not profile["originals"] or project, "随附原件需要明确的项目目录")
    require(not target.resolve().is_relative_to(ASSETS.parents[1]), "输出目录不能位于技能内部")
    require(not target.exists() and not target.is_symlink(), "请指定新的输出目录")
    if any(key in CATALOG for key in keys):
        build.office()
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        root = Path(tmp) / "result"
        tech = root / ("技术分册" if mode == "投标" else "技术资料")
        tech.mkdir(parents=True)
        entries = [
            "# " + industry + " · " + scope + " · " + mode,
            "",
            PROFILES["场景"][mode]["说明"],
            "",
            "此目录供内部制作。只对已完成复核、填妥并获准的分册另行分发。空表和示例均不代表实际验收。",
            "",
            "行业待核事项　" + profile["question"],
            "",
            "## 文件选择",
            "",
        ]
        for key in keys:
            if key in CATALOG:
                spec = CATALOG[key]
                dest = tech / (key[0] + " " + STAGES[key[0]])
                dest.mkdir(exist_ok=True)
                if key == "A05" and project:
                    work = dest / "A05 园区方案评审稿"
                    work.mkdir()
                    build.output(campus, project, work, False)
                    internal = root / "内部核对"
                    internal.mkdir(exist_ok=True)
                    (work / "交付检查.md").rename(internal / "A05 交付检查.md")
                    entries.append("- A05 园区方案数据稿。按输入材料复核图纸、附件、范围及示例标识。")
                elif key in docs:
                    form(dest, key, profile, meta, docs[key])
                    entries.append(f"- {key} {spec['title']} · 专家记录评审稿，签收和待核项需另行确认。")
                else:
                    blank(dest, key, profile)
                    entries.append(f"- {key} {spec['title']} · 待填。{spec['summary']}")
            else:
                where = root / "商务分册" if key == "W12" else tech / "W 配套台账"
                where.mkdir(exist_ok=True)
                write(where, key, profile["color"], books.get(key), meta if key in books else None)
                state = "按记录填写，请在办公软件重算并复核" if key in books else "空白工作表"
                entries.append(f"- {key} {BOOKS[key][0]} · {state}")
        # Preserve an explicit distinction between originals, editable drawings and review copies.
        for file in list(tech.rglob("*")):
            if not file.is_file():
                continue
            if file.parent.name == "附件":
                continue
            if file.suffix in (".drawio", ".png", ".dotx", ".csv"):
                dest = root / "可编辑源文件" / file.relative_to(tech)
                dest.parent.mkdir(parents=True, exist_ok=True)
                file.rename(dest)
        verify_technical(root, profile)
        entries += [
            "",
            "## 交付前复核",
            "",
            "- 技术资料已检查常见价格标记。单独核对文件名、图片、元数据、招标格式、分发范围和原厂附件，附件正文不属于自动脱敏范围。",
            "- 技术和商务分别审批。原件、内部检查报告、可编辑源文件按接收人权限选择。",
        ]
        if profile["blind"]:
            entries += [
                "- 匿名技术册无客户资料、品牌图及署名栏。填写后按招标要求复查所有身份线索，不能视为自动匿名审查通过。"
            ]
        entries += ["", "## 文件摘要（SHA-256）", ""]
        entries += [
            "- " + str(f.relative_to(root)) + "  " + digest(f) for f in sorted(root.rglob("*")) if f.is_file()
        ]
        (root / "制作与复核.md").write_text("\n".join(entries) + "\n", encoding="utf-8")
        root.rename(target)
    return keys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--init-project", type=Path, help="在新目录创建虚构示例项目及带公式的可编辑工作簿")
    parser.add_argument("--mode", choices=PROFILES["场景"], default="技术交流")
    parser.add_argument("--industry", choices=PROFILES["行业"], default="通用")
    parser.add_argument("--scope", choices=["数通", "安全", "联合"], default="数通")
    parser.add_argument("--expert", choices=EXPERTS, nargs="+", help="按专家选用常用模板，可选多个")
    parser.add_argument("--records", type=Path, nargs="+", help="合并同一项目的专家记录文件")
    parser.add_argument("--pick", nargs="+", help="只生成指定编号，替换默认清单")
    for opt in ["out", "config", "project"]:
        parser.add_argument("--" + opt, type=Path)
    args = parser.parse_args()
    if args.init_project:
        require(
            not (args.list or args.out or args.project or args.config or args.pick or args.records or args.expert),
            "--init-project 需单独执行",
        )
        starter(args.init_project)
        print("示例副本已建立。更换为核准的项目资料后再生成。")
        return
    if args.list:
        for key, spec in CATALOG.items():
            print(key, spec["title"], spec["skill"], *spec.get("also", []))
        for key, (title, tabs) in BOOKS.items():
            print(key, title)
        return
    if not args.out:
        parser.error("需要 --out 指定新目录")
    keys = deliver(
        args.out,
        args.mode,
        args.industry,
        args.scope,
        args.pick,
        args.config,
        args.project,
        args.expert,
        args.records,
    )
    print("已生成", *keys, "至", args.out)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("生成中止，未交付。", exc, file=sys.stderr)
        sys.exit(1)
