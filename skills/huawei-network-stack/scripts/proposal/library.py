"""Render editable customer forms. Input catalog data never supplies executable content."""

import json
from pathlib import Path
import shutil
import zipfile
import fitz
from docx import Document
import build
import checks
import document
from budget import require

ASSETS = document.ASSETS
CATALOG = json.loads((ASSETS / "catalog.json").read_text(encoding="utf-8"))
STAGES = {"A": "需求与方案", "B": "设计与实施", "C": "验收与移交", "D": "运维与服务", "S": "安全专项"}
SIGNS = {
    "A": ("需求与方案确认", ["业务代表", "设计负责人"], "签署范围限于本次确认事项。采购和现场作业另行办理。"),
    "B": (
        "评审意见与实施条件",
        ["技术负责人", "客户代表"],
        "本页用于记录评审意见。涉及生产操作时，以批准的变更单为准。",
    ),
    "C": ("验收或接收意见", ["交付负责人", "接收代表"], "仅确认本次签署所列范围，保留未完成事项及处理期限。"),
    "D": ("处理意见与跟踪安排", ["运维负责人", "客户代表"], "问题关闭需具备对应范围的复验记录及责任方确认。"),
    "S": (
        "剩余风险与复核意见",
        ["安全负责人", "业务负责人"],
        "例外与剩余风险由获授权的责任方确认，记录有效期限及复审节点。",
    ),
}
GRIDS = {
    "A01": "需求追踪表",
    "A02": "现场点位记录",
    "A03": "选型依据表",
    "A04": "物料差异清单",
    "A06": "仿真分区统计",
    "A07": "试点测试记录",
    "A08": "逐条响应表",
    "B01": "设计差异清单",
    "B02": "施工里程碑",
    "B03": "功能映射与缺项",
    "B04": "窗口安排与决策点",
    "B05": "升级批次与回退条件",
    "B06": "基线对照表",
    "B07": "实物验收与差异",
    "B08": "变更前后对照",
    "B09": "分路径光功率核算",
    "B10": "故障条件下的容量",
    "B11": "站点业务矩阵",
    "C01": "测点记录",
    "C02": "逐项测试记录",
    "C03": "合同履约与验收意见",
    "C04": "竣工图纸索引",
    "C05": "日常维护任务表",
    "C06": "培训考核记录",
    "D01": "优先整改清单",
    "D02": "工程缺陷明细",
    "D03": "逐项复验结果",
    "D04": "事件时间线",
    "D05": "资产核对结果",
    "D06": "本期指标对照",
    "D07": "文件交接清单",
    "S01": "风险与建设措施",
    "S02": "基线检查发现",
    "S03": "规格条件对照",
    "S04": "控制条款与差距",
    "S05": "授权与例外清单",
    "S06": "双端核对结果",
    "S07": "正常及备用路径对照",
    "S08": "服务容量核对",
    "S09": "业务例外记录",
    "S10": "事件证据与处置记录",
}


def dotx(doc):
    with zipfile.ZipFile(doc) as src, zipfile.ZipFile(doc.with_suffix(".dotx"), "w", zipfile.ZIP_DEFLATED) as dest:
        for name in src.namelist():
            data = src.read(name)
            if name == "[Content_Types].xml":
                data = data.replace(b"wordprocessingml.document.main+xml", b"wordprocessingml.template.main+xml")
            dest.writestr(name, data)


def form(folder, code, profile=None, meta=None, record=None):
    spec = CATALOG[code].copy()
    decision, roles, sign = SIGNS[code[0]]
    spec.update(category=STAGES[code[0]], grid=GRIDS[code], decision=decision, roles=roles, sign=sign)
    titles = {"依据": spec["focus"], "记录": spec["grid"] + "与确认"}
    no = {k: i for i, k in enumerate(titles, 1)}
    # The worksheet layout shares the proposal styles but contains no campus project data.
    p = dict.fromkeys("园区 楼栋 版本 项目 编号 日期 客户 编制 分发 修订说明 复核".split(), "")
    p.update(示例=False, 章节=dict.fromkeys(["无线", "安全", "投资"], False), 技术指标={"上联速率": 0})
    empty = record is None
    if not empty:
        spec["record"] = record
        p.update(meta)
    p["_profile"] = profile or {}
    model = (p, dict(zones=[], N=0, A=0, S=0, links=0), titles, no, [], {})
    doc = folder / (code + " " + spec["title"] + ".docx")
    document.make(model, doc, folder, empty, spec)
    pdf = build.render(doc)
    if empty:
        dotx(doc)
    images = int(bool(p["_profile"].get("cover"))) + bool(p["_profile"].get("logo"))
    count = checks.inspect_word(doc, empty, 2, images)
    require(count == len(Document(doc).tables), "表格检查失败")
    if empty:
        require(checks.inspect_word(doc.with_suffix(".dotx"), True, 2, images) == count, "模板表格检查失败")
    with fitz.open(pdf) as reader:
        pages = [checks.squash(page.get_text()) for page in reader]
        headings = [n for level, title, n in reader.get_toc() if level == 1]
        require(
            len(headings) == 3 and headings[0] == 2 and headings[0] < headings[1] < headings[2], code + " 目录异常"
        )
        if empty:
            require(len(reader) == 4 and headings == [2, 3, 4], f"{code} 分页 {len(reader)} 页，标题 {headings}")
        require({x.get("page", -1) + 1 for x in reader[1].get_links()} == set(headings[1:]), "目录目标异常")
        require(
            all(reader.extract_font(x)[3] for x in {f[0] for pg in reader for f in pg.get_fonts()}), "未嵌入字体"
        )
        require(all(len(t) > 40 and "�" not in t for t in pages), "空页或乱码")
        require(all(f"{i}/{len(reader)}" in pages[i - 1] for i in range(2, len(reader) + 1)), "页码异常")
        first = "".join(pages[headings[1] - 1 : headings[2] - 1])
        last = "".join(pages[headings[2] - 1 :])
        require(all(checks.squash(label) in first for label in spec["checks"].values()), "核对字段缺失")
        require(all(checks.squash(label) in last for label in spec["columns"]), "表头缺失")
        if record:
            require(
                checks.squash(meta["项目"]) in pages[0] and checks.squash(record["意见"]) in last,
                code + " 项目或意见缺失",
            )
            require(all(checks.squash(row[0]) in last for row in record["明细"]), code + " 明细缺失")
    return doc


def blank(folder, code, profile=None):
    if code == "A05":
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)
            build.output(build.init(ASSETS / "project", profile), ASSETS / "project", src, True)
            for file in src.iterdir():
                if file.suffix in {".docx", ".dotx", ".pdf"}:
                    dest = folder / ("A05 " + CATALOG[code]["title"] + file.suffix)
                elif file.suffix in {".drawio", ".png"}:
                    dest = folder / file.name
                else:
                    continue
                shutil.copyfile(file, dest)
        return folder / ("A05 " + CATALOG[code]["title"] + ".docx")
    return form(folder, code, profile)
