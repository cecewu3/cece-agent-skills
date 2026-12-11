"""交付前核查。结构检查不代替设计、现场验收和授权审查。"""

import re, zipfile, csv
from lxml import etree as E
import fitz
import openpyxl
from budget import require, number, money
from model import digest
from docx import Document


def squash(s):
    return re.sub(r"\s", "", s)


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def inspect_word(path, blank, n, images=3):
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None, "Office 文件包损坏")
        ext = "template" if path.suffix == ".dotx" else "document"
        require(
            ("wordprocessingml." + ext + ".main+xml").encode() in z.read("[Content_Types].xml"),
            "Office 格式与内部类型不符",
        )
        doc = E.fromstring(z.read("word/document.xml"))
        names = set()
        for f in z.namelist():
            require("vbaProject" not in f, "检测到宏")
            if f.endswith(".rels"):
                require(not E.fromstring(z.read(f)).xpath('//*[@TargetMode="External"]'), "禁止外部加载")
            if f.startswith("word/") and f.endswith(".xml"):
                for elem in E.fromstring(z.read(f)).iter():
                    if elem.tag == W + "rFonts":
                        names.update(elem.attrib.values())
                    if elem.tag == W + "font":
                        names.add(elem.get(W + "name"))
                    if elem.get("typeface"):
                        names.add(elem.get("typeface"))
        require(names == {"Arial"}, "存在额外的显式字体依赖")
        require(not list(doc.iter(W + "shd")), "不应有表格底色")
        marks = [x.get(W + "name") for x in doc.iter(W + "bookmarkStart")]
        links = [x.get(W + "anchor") for x in doc.iter(W + "hyperlink")]
        require(marks == links == ["Section" + str(i + 1) for i in range(n)], "目录链接与书签不匹配")
        require(
            len(list(doc.iter("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}inline")))
            == images,
            "封面或拓扑图缺失",
        )
        for tab in doc.iter(W + "tbl"):
            if len(tab.findall(W + "tr")) > 1:
                require(tab.find(".//" + W + "tblHeader") is not None, "缺少跨页表头")
        t = "".join(i.text or "" for i in doc.iter(W + "t"))
        require(
            (blank and t.count("〔") == t.count("〕") > 0)
            or (not blank and not re.search(r"〔|〕|\{\S+?\}|TODO|TBD|#REF!|#VALUE!|#DIV/0!|#N/A", t)),
            "有未填写字段或公式错误",
        )
        return len(list(doc.iter(W + "tbl")))


def excel(path, d):
    x = openpyxl.load_workbook(path, data_only=True)
    xf = openpyxl.load_workbook(path, data_only=False)
    a = x["区域规划"]
    b = x["设备清单"]
    cnt = 0
    for sheet in xf:
        for row in sheet:
            for c in row:
                if c.data_type == "f":
                    cnt += 1
                    require(x[sheet.title][c.coordinate].data_type != "e", "工作簿公式错误 " + c.coordinate)
    for i, q in enumerate(d["qty"], 6):
        require(b[f"D{i}"].value == q, "清单数量异常")
        if d["priced"]:
            require(xf["设备清单"][f"F{i}"].data_type == "f", "小计须为公式")
            require(
                money(b[f"F{i}"].value) == money(money(b[f"E{i}"].value) * q) == d["costs"][i - 6],
                "单价或小计异常",
            )
    if d["priced"]:
        require(
            b["B3"].value == d["tax"] and money(b["F13"].value) == money(b["C3"].value) == d["total"],
            "清单合计或税务口径不匹配",
        )
    else:
        require(b.max_column == 4, "移除投资章节后不可保留价格列")
    for i, values in enumerate(d["capacity"], 6):
        require(tuple(a[col + str(i)].value for col in "EFGH") == values, "端口或供电结果不匹配")
    x.close()
    xf.close()
    return cnt


def check(model, folder, blank, stem):
    p, b, titles, no, req, files = model
    report = []

    def ok(msg):
        report.append("- 通过　" + msg)

    path = folder / (stem + ".docx")
    profile = p.get("_profile", {})
    images = 2 + int(bool(profile.get("cover"))) + bool(profile.get("logo"))
    nt = inspect_word(path, blank, len(no), images)
    require(len(Document(path).tables) == nt, "表格无法读回")
    if blank:
        inspect_word(path.with_suffix(".dotx"), True, len(no), images)
    ok(f"文档可读，{nt} 张原生表格，无底色，跨页重复表头。无外部资源或宏，显式字体仅 Arial。")
    pdf = fitz.open(path.with_suffix(".pdf"))
    pages = [squash(pg.get_text()) for pg in pdf]
    require(all(len(t) > 32 and "\ufffd" not in t for t in pages), "PDF 存在异常空白页或乱码")
    require(all(pdf.extract_font(x)[3] for x in {f[0] for pg in pdf for f in pg.get_fonts()}), "PDF 字体未嵌入")
    headings = [(squash(t), num) for level, t, num in pdf.get_toc() if level == 1]
    require(len(headings) == len(no) + 1 and headings[0][1] == 2, "封面、目录或章节分页异常")
    destinations = {link.get("page", -1) + 1 for link in pdf[1].get_links()}
    for i, ((text, num), title) in enumerate(zip(headings[1:], titles.values()), 1):
        require(text == squash("第" + str(i) + "章" + title) and num in destinations, "目录项不对应 " + title)
        require(squash(title) in pages[num - 1] and squash(title) in pages[1], "章节标题缺失")
    require(
        all(
            (f"第{i}章" + squash(title)) in pages[headings[i][1] - 1] for i, title in enumerate(titles.values(), 1)
        ),
        "正文章节编号不对应",
    )
    require(not blank or "示例科技园" not in "".join(pages), "模板残留示例")
    require(all(f"{i + 1}/{len(pdf)}" in pages[i] for i in range(1, len(pdf))), "页码或总页数错误")
    ok(f"{len(pdf)} 页、{len(no)} 章。目录与正文对应，页码正确，PDF 字体已嵌入。")
    pdf.close()
    if blank:
        ok("蓝色字段成对保留，DOCX 和 DOTX 均已通过类型核查。")
        return report

    def section(k):
        i = no[k]
        return "".join(pages[headings[i][1] - 1 : headings[i + 1][1] - 1 if i < len(no) else len(pages)])

    raw = "".join(pages)
    for k in re.findall(r"第(\d+)章", raw):
        require(1 <= int(k) <= len(no), "引用了不存在的章节")
    require(
        "〔" not in raw and "〕" not in raw and not re.search(r"#REF!|#VALUE!|#DIV/0!|错误!|Error!|TODO|TBD", raw),
        "成稿残留占位符、字段错误",
    )
    require(
        set(re.findall(r"R\d{2,4}", section("摘要")))
        == set(re.findall(r"R\d{2,4}", section("验收")))
        == {r[0] for r in req},
        "需求编号不一致",
    )
    with open(folder / "需求与验收表.csv", encoding="utf-8-sig", newline="") as inp:
        lines = list(csv.DictReader(inp))
    require(
        [i["requirement_id"] for i in lines] == [r[0] for r in req]
        and all(i["status"] == "PENDING" and not i["result"] and not i["result_evidence"] for i in lines),
        "验收表异常或提前填入测试结论",
    )
    for row, r in zip(lines, req):
        require(
            row["acceptance_method"] == r[5]
            and row["acceptance_target"] == r[6]
            and squash(r[5]) in section("验收")
            and squash(r[6]) in section("验收"),
            "验收方法或指标未同步",
        )
    ok(f"{len(req)} 条需求均与验收方法、证据和 CSV 编号对应，尚无实测结果。")
    nf = excel(folder / "设备清单.xlsx", b)
    require(
        f"{b['N']}个点位" in section("摘要")
        and f"{b['S']}台" in section("接入")
        and f"{b['links'] * 2}只" in section("接入"),
        "接入数量前后不一致",
    )
    if b["wireless"]:
        require(all(f"{b['A']}台AP" in section(k) for k in ["无线", "摘要"]), "无线点位不一致")
    else:
        require("D03" not in raw and "无线覆盖与业务容量" not in raw, "关闭无线后仍有引用")
    if b["priced"]:
        require(
            b["tax"] + "估算" in section("摘要") and f"{b['total'] / 10000:,.2f}万元" in section("摘要"),
            "摘要金额或税务口径错误",
        )
        require(
            b["tax"] + "投资估算" in section("投资") and number(b["total"]) in section("投资"),
            "总额或税务口径错误",
        )
        ok("摘要、投资表和设备清单一致，" + b["tax"] + "人民币 " + number(b["total"]) + " 元。")
    else:
        require(
            not any(x in raw for x in ["含税", "未税", "万元", "单价（元）", "投资估算"]),
            "无价格版包含金额或价格标记",
        )
    ok(f"核查 {nf} 个清单公式的缓存，复算数量、扩容余量和供电。")
    graph = E.parse(str(folder / "网络拓扑.drawio"), E.XMLParser(resolve_entities=False, no_network=True))
    diagrams = graph.findall("diagram")
    require(len(diagrams) >= 2, "需现网、目标两页可编辑图纸")
    for item in diagrams[:2]:
        if item.find("mxGraphModel") is None:
            import zlib, base64, urllib.parse

            dec = zlib.decompressobj(-15).decompress(base64.b64decode(item.text), 8000000)
            item = E.fromstring(
                urllib.parse.unquote(dec.decode()).encode(),
                parser=E.XMLParser(resolve_entities=False, no_network=True),
            )
        vertices = {e.get("id") for e in item.xpath('.//mxCell[@vertex="1"]')}
        edges = item.xpath('.//mxCell[@edge="1"]')
        require(
            vertices and edges and all(e.get("source") in vertices and e.get("target") in vertices for e in edges),
            "图纸必须有可编辑节点，连接线须绑定两端",
        )
    ok("两页 draw.io 图纸均有独立节点、文字和绑定连接线。")
    for k, id_, status in [("LLD", "D02", "待导出"), ("无线成果", "D03", "待勘测与仿真")]:
        if k == "无线成果" and not b["wireless"]:
            continue
        require(id_ in section("交付"), "附件编号缺失")
        places = ["交付"] + (["无线"] if k == "无线成果" else [])
        if k in files:
            f = files[k]
            require(digest(f) == digest(folder / "附件" / f.name), "原件被修改")
            require(all(squash(f.name) in section(x) for x in places), "附件文件名有差异")
            ok(k + "原件 SHA-256 与输入一致。")
        elif k in p.get("_withheld", []):
            require(all("本册不含原件" in section(x) for x in places), "附件分发范围不一致")
            ok(k + "另行交接，本册未随附。")
        else:
            require(all(status in section(x) for x in places), "附件交付状态不一致")
            ok(k + "仍未收到，交付清单按后续提交登记。")
    return report
