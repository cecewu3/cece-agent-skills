from pathlib import Path
import re
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as A, WD_TAB_ALIGNMENT as TA, WD_TAB_LEADER as TL
from docx.enum.table import WD_TABLE_ALIGNMENT as T, WD_CELL_VERTICAL_ALIGNMENT as V
from docx.enum.style import WD_STYLE_TYPE as S
from docx.oxml import OxmlElement as X
from docx.oxml.ns import qn
from datetime import datetime, timezone
from budget import number
from typeclean import portabilize

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "proposal"


def make(model, out, folder, blank=False, spec=None):
    title_text = spec["title"] if spec else "网络建设技术方案书"
    pjt, b, titles, no, req, files = model
    demo = not blank
    opt = pjt["章节"]
    m = pjt["技术指标"]
    wifi = opt["无线"]
    sec = opt["安全"]
    cost = opt["投资"]

    def v(content, prompt):
        return content if demo else prompt

    def fld(val, key):
        return v(val, "〔" + key + "〕")

    nv = "131313"
    ink = "232323"
    blue = "1A1A1A"
    teal = "1E1E1E"
    muted = "555555"
    line = "C8C8C8"
    white = "FFFFFF"
    profile = pjt.get("_profile", {})
    blind = profile.get("blind", False)
    red = profile.get("color", "B51D25")

    def rgb(c):
        return RGBColor.from_string(c)

    def el(elementname, **attrs):
        obj = X("w:" + elementname)
        for k, value in attrs.items():
            obj.set(qn("w:" + k), str(value))
        return obj

    def val(parent, tag, value):
        child = el(tag, val=value)
        parent.append(child)
        return child

    d = Document()
    chapter = None
    sub = 0
    s = d.sections[0]
    s.page_width = Mm(210)
    s.page_height = Mm(297)
    s.left_margin = Mm(21)
    s.right_margin = Mm(21)
    s.top_margin = Mm(22)
    s.bottom_margin = Mm(21)
    s.header_distance = Mm(10)
    s.footer_distance = Mm(10)
    s.different_first_page_header_footer = False
    width = 168
    d.core_properties.title = title_text + v(" · " + pjt["项目"], " · 可编辑模板")
    d.core_properties.author = "" if blind else "项目技术组"
    d.core_properties.subject = title_text
    d.core_properties.keywords = ""
    d.core_properties.comments = ""
    d.core_properties.created = datetime(2026, 12, 12, 0, 0, tzinfo=timezone.utc)
    d.core_properties.modified = d.core_properties.created

    def font_prop(o, size=10.5, bold=False, col=ink, east="", latin="Arial"):
        o.font.name = latin
        o.font.size = Pt(size)
        o.font.bold = bold
        o.font.color.rgb = rgb(col)
        prop = o._element.get_or_add_rPr()
        f = prop.find(qn("w:rFonts"))
        for key in ("eastAsiaTheme", "asciiTheme", "hAnsiTheme", "cstheme"):
            if qn("w:" + key) in f.attrib:
                del f.attrib[qn("w:" + key)]
        lang = el("lang", val="en-US", eastAsia="zh-CN")
        prop.append(lang)
        return o

    def style(name, size, bold, col, leading, before=0, after=0, keep=False):
        sty = d.styles[name] if name in d.styles else d.styles.add_style(name, S.PARAGRAPH)
        font_prop(sty, size, bold, col)
        p = sty.paragraph_format
        p.space_before = Pt(before)
        p.space_after = Pt(after)
        p.line_spacing = Pt(leading)
        p.keep_with_next = keep
        p.widow_control = True
        return sty

    style("Normal", 10.5, False, ink, 18, 0, 4)
    style("Heading 1", 24, True, nv, 35, 0, 0, True)
    style("Heading 2", 14.5, True, nv, 23.5, 14, 7, True)
    style("Caption", 9, False, muted, 15, 2, 4)
    style("Table Body", 9.5, False, ink, 15)
    style("Table title", 9.5, True, nv, 15)
    style("Proposal Lead", 12, False, nv, 20, 0, 5)
    style("文档导航", 10.5, False, nv, 22)
    style("文档注记", 9.5, False, muted, 16, 4, 4)
    style("方案要点", 10.5, False, nv, 17)
    style("项目名称", 16, True, blue, 26)
    style("方案书封面", 33, True, nv, 54)
    style("行眉", 9, False, muted, 15)
    for name in ("Heading 1", "Heading 2", "Caption"):
        d.styles[name].font.italic = False
        for child in list(d.styles[name]._element.get_or_add_pPr()):
            if child.tag == qn("w:pBdr"):
                d.styles[name]._element.get_or_add_pPr().remove(child)

    def fmt(p, leading=None, before=None, after=None, align=None, keep=None):
        q = p.paragraph_format
        if leading is not None:
            q.line_spacing = Pt(leading)
        if before is not None:
            q.space_before = Pt(before)
        if after is not None:
            q.space_after = Pt(after)
        if align is not None:
            p.alignment = align
        if keep is not None:
            q.keep_with_next = keep
        return p

    def run(p, t, size=10.5, b=False, c=ink, ff="", latin="Arial"):
        r = p.add_run(t)
        font_prop(r, size, b, c, ff, latin)
        return r

    def put(p, t, sz=10.5, b=False, c=ink, ff=""):
        for part in re.split(r"(〔[^〕]+〕)", str(t)):
            if not part:
                continue
            field = part.startswith("〔")
            run(p, part, sz, b, ("245F92" if c != white else white) if field else c, ff)
        return p

    def para(t, sz=10.5, b=False, c=ink, style="Normal", leading=18, before=0, after=4, align=None, keep=None):
        p = fmt(d.add_paragraph(style=style), leading, before, after, align, keep)
        if (
            style in ("Normal", "Proposal Lead")
            and not b
            and not t.startswith("待确认事项")
            and not t.startswith("〔")
        ):
            p.paragraph_format.first_line_indent = Pt(sz * 2)
        put(p, t, sz, b, c)
        return p

    def rule(p, side="bottom", col=line, sz=7, gap=4):
        bd = el("pBdr")
        bd.append(el(side, val="single", sz=sz, space=gap, color=col))
        p._p.get_or_add_pPr().append(bd)

    def field(p, code, cached, sz=9, c=muted):
        r = run(p, "", sz, False, c)
        r._r.append(el("fldChar", fldCharType="begin"))
        txt = el("instrText")
        txt.set(qn("xml:space"), "preserve")
        txt.text = " " + code + " "
        r._r.append(txt)
        r._r.append(el("fldChar", fldCharType="separate"))
        run(p, str(cached), sz, False, c)
        run(p, "", sz, False, c)._r.append(el("fldChar", fldCharType="end"))

    def bookmark(p, num):
        o = el("bookmarkStart", id=num, name="Section" + str(num))
        p._p.insert(1, o)
        p._p.append(el("bookmarkEnd", id=num))

    def page(title, num=None):
        nonlocal chapter, sub
        chapter = num
        sub = 0
        p = d.add_paragraph(style="Heading 1")
        p.alignment = A.RIGHT
        p.paragraph_format.page_break_before = bool(num)
        if num:
            a = run(p, f"第 {num} 章", 15.5, True, nv)
            a.add_break()
        run(p, title, 24, True, nv)
        if num:
            bookmark(p, num)
        dash = fmt(d.add_paragraph(), 2, 1, 19, A.RIGHT, True)
        dash.paragraph_format.left_indent = Mm(width - 24)
        rule(dash, "bottom", red, 13, 0)

    def h(title):
        nonlocal sub
        sub += 1
        p = d.add_paragraph(style="Heading 2")
        if chapter:
            run(p, f"{chapter}.{sub}  ", 14.5, True, nv)
        run(p, title, 14.5, True, nv)
        return p

    def lead(t):
        return para(t, 11, False, ink, "Proposal Lead", 19, 0, 6)

    def note(t):
        return para(t, 9.25, False, muted, "文档注记", 15, 5, 3)

    def picture(file, desc):
        p = fmt(d.add_paragraph(), before=2, after=5, align=A.CENTER)
        p.paragraph_format.line_spacing = 1.0
        pic = p.add_run().add_picture(file, width=Mm(width - 6))
        pic._inline.docPr.set("descr", desc)
        for k in "TLBR":
            pic._inline.set("dist" + k, "0")

    def base_table(weights, pady=67, padx=99, rulebottom=True):
        tab = d.add_table(rows=0, cols=len(weights))
        tab.alignment = T.CENTER
        tab.autofit = False
        prop = tab._tbl.tblPr
        w = prop.find(qn("w:tblW"))
        w.set(qn("w:w"), str(round(width * 1440 / 25.4)))
        w.set(qn("w:type"), "dxa")
        m = el("tblCellMar")
        for side, n in [("top", pady), ("left", padx), ("bottom", pady), ("right", padx)]:
            m.append(el(side, w=n, type="dxa"))
        prop.append(m)
        b = el("tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            edge = side in ("top", "bottom")
            col = "777777" if edge else "CBCBCB" if side == "insideH" else "DADADA"
            sz = 6 if edge else 4
            on = rulebottom or edge or side == "insideV"
            b.append(el(side, val="single" if on else "nil", sz=sz if on else 0, color=col))
        prop.append(b)
        for i, ww in enumerate(weights):
            tab.columns[i].width = Mm(width * ww / sum(weights))
        return tab

    def row(tab, weights, bg, header=False, minimum=None):
        tr = tab.add_row()
        props = tr._tr.get_or_add_trPr()
        props.append(el("cantSplit"))
        if header:
            props.append(el("tblHeader", val="true"))
        if minimum:
            props.append(el("trHeight", val=round(minimum * 20), hRule="atLeast"))
        cells = tr.cells
        for i, cell in enumerate(cells):
            cell.width = Mm(width * weights[i] / sum(weights))
            cell.vertical_alignment = V.CENTER
            if header:
                pr = cell._tc.get_or_add_tcPr()
                ed = el("tcBorders")
                ed.append(el("bottom", val="single", sz=5, color="8A8A8A"))
                pr.insert(1, ed)
        return cells

    def table(
        labels, rows, weights, sz=9.5, lh=15.4, pad=83, highlight=False, align=(), bold0=False, minimum=None
    ):
        tab = base_table(
            weights, pad + ((10 if demo else 14) if chapter == no.get("交付") else (20 if demo else 40)), 104
        )
        for i, content in enumerate([labels] + rows):
            assert len(content) == len(weights), (labels, content)
            special = i == len(rows) and highlight
            cells = row(tab, weights, white, i == 0, minimum if i else None)
            for j, txt in enumerate(content):
                p = cells[j].paragraphs[0]
                p.style = "Table title" if i == 0 else "Table Body"
                fmt(p, lh, 0, 0, A.RIGHT if j in align else A.LEFT)
                put(
                    p,
                    txt,
                    sz if i else max(sz, 9.1),
                    i == 0 or special or (j == 0 and bold0),
                    nv if not i or special or j == 0 else ink,
                )
        return tab

    def callout(title, body):
        p = para(title, 11.2, True, nv, "方案要点", 18, 7, 2, keep=True)
        rule(p, "top", "B0B0B0", 4, 5)
        return para(body, 10.4, False, ink, "方案要点", 17.5, 0, 3)

    def gap(n=6):
        return fmt(d.add_paragraph(), n, 0, 0)

    def statband(pairs):
        w = [1] * len(pairs)
        t = base_table(w, 145, 155, False)
        cells = row(t, w, white)
        for i, (label, amount) in enumerate(pairs):
            p = cells[i].paragraphs[0]
            fmt(p, 15, 0, 2, A.CENTER)
            put(p, label, 9.2, False, muted)
            p = cells[i].add_paragraph()
            fmt(p, 23, 0, 0, A.CENTER)
            put(p, amount, 14.5 if len(amount) < 11 else 11, True, nv)

    def boldpara(label, t):
        p = fmt(d.add_paragraph(), 19, 0, 6)
        run(p, label + "　", 10.5, True, teal)
        put(p, t)
        return p

    def get(k, label=None):
        return fld(pjt[k], label or k)

    def ref(k):
        return f"第 {no[k]} 章"

    ver = get("版本")
    project = get("项目", "项目全称")
    code = get("编号", "文件编号")
    date = get("日期", "编制日期")
    client = get("客户", "客户单位")
    team = get("编制", "编制单位")
    category = spec["category"] if spec else "企业园区网络"
    # A4 title page, with the illustration in the text flow.
    s.left_margin = Mm(0)
    s.right_margin = Mm(0)
    s.top_margin = Mm(0)
    s.bottom_margin = Mm(6)
    s.header_distance = Mm(0)
    s.footer_distance = Mm(0)
    hero = fmt(d.add_paragraph(), before=0, after=0, align=A.LEFT)
    hero.paragraph_format.line_spacing = 1.0
    if blind:
        hero.paragraph_format.space_before = Mm(88)
        put(hero, "技术文件", 16, True, ink)
        hero.alignment = A.CENTER
    elif not profile.get("cover"):
        # Native, fully editable title page for installations without project artwork.
        hero.paragraph_format.left_indent = Mm(21)
        hero.paragraph_format.right_indent = Mm(21)
        hero.paragraph_format.space_before = Mm(70)
        hero.paragraph_format.space_after = Mm(6)
        hero.paragraph_format.tab_stops.add_tab_stop(Mm(188), TA.RIGHT)
        put(hero, category, 13, True, ink)
        put(
            hero,
            chr(9) + "PROJECT   /   " + ("SECURITY" if spec and spec["category"] == "安全专项" else "NETWORK"),
            10,
            False,
            muted,
        )
    else:
        pic = hero.add_run().add_picture(str(profile["cover"]), width=Mm(209.8))
        pic._inline.docPr.set("descr", "项目封面")
        pic._inline.docPr.set("name", "Cover")
        for k in "TLBR":
            pic._inline.set("dist" + k, "0")
    rule(hero, "bottom", red, 16, 0)

    def covertext(t, sz, weight, col, lh, before, after, sty="Normal"):
        p = fmt(d.add_paragraph(style=sty), lh, before, after)
        pf = p.paragraph_format
        pf.left_indent = Mm(21)
        pf.right_indent = Mm(21)
        pf.tab_stops.add_tab_stop(Mm(188.5), TA.RIGHT)
        put(p, t, sz, weight, col)
        return p

    if profile:
        cat = profile["sector"] + "    /    " + profile["mode"]
        eyebrow = covertext(cat, 14, True, red, 26, 20, 1)
        if profile.get("logo"):
            run(eyebrow, chr(9), 9)
            shape = eyebrow.add_run().add_picture(str(profile["logo"]), height=Mm(7))
            shape._inline.docPr.set("name", "Brand")
    else:
        if profile.get("cover"):
            covertext(category, 15.5, True, nv, 25, 29, 2)
        else:
            gap(30)
    covertext(title_text, min(33, 450 / len(title_text)), True, "080808", 50, 0, 6, "方案书封面")
    covertext(project, 15, False, ink, 25, 0, 0, "项目名称")
    if profile:
        covertext(profile["focus"], 10.5, False, muted, 20, 4, 0)
    p = covertext(
        "项目标段　〔标段编号〕" if blind else "客户单位　" + client,
        10.5,
        False,
        ink,
        19,
        23 if profile.get("cover") else 90,
        1,
    )
    rule(p, "top", "C5C5C5", 5, 11)
    put(p, "\t" + code + "   /   " + ver, 10.1, False, muted)
    covertext(("技术册　〔分册号〕" if blind else "编制单位　" + team) + "\t" + date, 10.5, False, ink, 19, 0, 1)
    covertext(
        "文件状态　"
        + v(
            ("评审稿" if spec else "方案评审稿") + ("  ·  虚构项目示例" if pjt["示例"] else ""),
            "〔草案 / 评审稿 / 批准稿〕",
        ),
        10.5,
        False,
        muted,
        19,
        0,
        0,
    )
    s = d.add_section()
    s.left_margin = Mm(21)
    s.right_margin = Mm(21)
    s.top_margin = Mm(20)
    s.bottom_margin = Mm(20)
    s.header_distance = Mm(8.5)
    s.footer_distance = Mm(10)
    s.footer.is_linked_to_previous = False
    foot = s.footer.paragraphs[0]
    foot.style = "行眉"
    foot.paragraph_format.tab_stops.add_tab_stop(Mm(width - 0.5), TA.RIGHT)
    put(
        foot,
        code
        + "   /   "
        + ver
        + "      "
        + title_text
        + "      "
        + v(("示例  ·  " if pjt["示例"] else "") + pjt["分发"], "〔分发范围〕"),
        8.4,
        False,
        muted,
    )
    run(foot, "\t", 9)
    field(foot, "PAGE", 2)
    run(foot, "  /  ", 9, False, muted)
    field(foot, "NUMPAGES", len(no) + 2)
    rule(foot, "top", "9A9A9A", 5, 6)

    def ch(k):
        page(titles[k], no[k])

    def cells(vals, labels):
        return vals if demo else ["〔" + x + "〕" for x in labels]

    def attached(k):
        if blank:
            return "〔状态、文件名、版本与定位〕"
        if k in pjt.get("_withheld", []):
            return "另行交接，本册不含原件"
        if k in files:
            return "随附原件 · " + files[k].name
        return "待导出，深化设计确认后另交" if k == "LLD" else "待勘测与仿真，试点前另交"

    def rows(sets, labels):
        return [cells(x, labels) for x in sets]

    def reqids(group):
        return "、".join(x[0] for x in req if x[1] == group)

    n = len(b["zones"])
    w = b["N"]
    a = b["A"]
    s = b["S"]
    links = b["links"]
    speed = m["上联速率"]
    page("文档控制与目录")
    if spec:
        para(spec["summary"], 10.5, leading=18)
    else:
        para(
            v(
                ("本项目、数据与指标均为虚构示例。" if pjt["示例"] else "")
                + "本次评审确认技术路线、建设范围和验证方法。正式采购、生产变更和项目验收分别审批。",
                "蓝色括号内填写项目值。按范围增删专题，检查图号、需求编号、金额和附件状态。提交前删除本段并更新目录。",
            ),
            10,
            False,
            muted,
            leading=17,
        )
    if profile:
        note("行业复核　" + profile["question"])
    h("版本记录")
    table(
        ["版本", "日期", "修订内容", "复核状态" if blind else "编制 / 复核"],
        [[ver, date, get("修订说明"), "〔状态〕" if blind else get("复核", "编制与复核")]],
        [19, 30, 76, 43],
        sz=9.5,
    )
    h("目录")
    for i, title in enumerate(titles.values(), 1):
        p = d.add_paragraph(style="文档导航")
        fmt(p, min(26, 312 / len(titles)), before=1, after=0)
        p.paragraph_format.tab_stops.add_tab_stop(Mm(29), TA.LEFT)
        p.paragraph_format.tab_stops.add_tab_stop(Mm(width - 1), TA.RIGHT, TL.DOTS)
        run(p, f"第 {i} 章\t", 11, True, nv)
        link = el("hyperlink", anchor="Section" + str(i))
        r = run(p, title + "   ", 11, False, nv)
        link.append(r._r)
        p._p.append(link)
        run(p, "\t", 9, False, muted)
        field(p, "PAGEREF Section" + str(i) + " " + chr(92) + "h", i + 2, 10, nv)
    gap(11)
    if spec:
        values = spec.get("record", {})
        h("依据文件与适用范围")
        table(
            ["依据编号", "文件名、版次与日期", "页签、位置或适用范围"],
            values.get("依据", [["〔编号〕", "〔文件与版次〕", "〔范围与定位〕"] for _ in range(3)]),
            [29, 66, 73],
            minimum=31,
        )
        callout("本次交付边界", spec["limit"])
        note(
            "分发范围　"
            + get("分发", "接收单位与授权用途")
            + "　　未包含事项　"
            + values.get("排除", "〔范围及原因〕")
        )

        ch("依据")
        lead(values.get("概述", "〔概述本次工作对象、时间范围、关键发现和需要确认的事项。〕"))
        h("适用条件")
        table(
            ["事项", "本次范围或约定", "依据编号"],
            [
                [
                    key,
                    *values.get("范围", {}).get(
                        key, ["待核", "待核"] if values else ["〔" + prompt + "〕", "〔编号〕"]
                    ),
                ]
                for key, prompt in spec["scope"].items()
            ],
            [36, 101, 31],
            bold0=True,
            minimum=38,
        )
        h("逐项核对")
        table(
            ["核对项", "核对口径", "本次记录"],
            [
                [key, rule, values.get("核对", {}).get(key, "待核" if values else "〔观察或缺口〕")]
                for key, rule in spec["checks"].items()
            ],
            [35, 95, 38],
            bold0=True,
            minimum=41,
        )
        gap(5)
        callout("对业务的影响", values.get("影响", "〔受影响的业务、时间、可替代路径，以及需要优先处理的事项。〕"))
        ch("记录")
        h(spec["grid"])
        table(
            spec["columns"],
            values.get("明细", [["〔填写〕"] * 5] + [[""] * 5 for _ in range(3)]),
            [31, 35, 36, 35, 31],
            minimum=34,
        )
        note("明细较多时附表列示。按编号关联原始记录、证据和后续处理结果。")
        h("待办与复核")
        table(
            ["关联编号", "未决事项与补充材料", "责任方与期限", "确认条件"],
            values.get(
                "待办", [["〔编号〕", "〔事项或材料〕", "〔角色、日期〕", "〔复核条件〕"], ["", "", "", ""]]
            ),
            [28, 60, 41, 39],
            minimum=32,
        )
        h(spec["decision"])
        para(values.get("意见", "〔记录结论、适用范围、保留意见与下次确认节点。〕"), 10, leading=16)
        table(
            ["确认角色", "核对内容" if blind else "单位或部门", "状态" if blind else "签字", "日期"],
            [[x, "", "", ""] for x in spec["roles"]],
            [39, 49, 47, 33],
            minimum=29,
        )
        note(spec["sign"])
        d.save(out)
        portabilize(out)
        return
    callout(
        "设计文件的分工",
        "本方案说明建设目标、技术路线与验收方法。设备、端口、地址等详细参数以双方确认的华为官方详细设计（LLD）原件为准。附件状态见"
        + ref("交付")
        + "。",
    )

    ch("摘要")
    lead(
        v(
            f"建议以{pjt['试点']}为试点，先验证高峰接入和业务恢复，再按区域推广。拟改造 {n} 个区域，保留既有出口，采用双核心和接入双上联。",
            "建议以〔试点〕验证〔核心业务〕，按〔顺序〕在〔建设范围〕实施〔推荐技术路线〕。",
        )
    )
    stats = [("建设区域", fld(f"{n} 个", "区域数")), ("有线接入", fld(f"{w} 个点位", "点位数"))]
    if wifi:
        stats.append(("无线接入", fld(f"{a} 台 AP", "点位总数")))
    if cost:
        stats.append(
            (v(b["tax"] + "估算", "〔税务口径〕估算"), fld(f"{b['total'] / 10000:,.2f} 万元", "估算金额"))
        )
    else:
        stats.append(("接入交换机", fld(f"{s} 台", "设备数")))
    gap(4)
    statband(stats)
    h("建设前后的业务变化")
    table(
        ["需求", "建设前", "预期收益与核验重点"],
        [[r[0] + "  " + fld(r[2], "场景")] + cells(r[3:5], ["现状和证据", "建设目标及业务收益"]) for r in req],
        [36, 62, 70],
        sz=9.4,
        bold0=True,
    )
    note("本表列出预期变化。每项需求的验证方法、通过标准和证据类型见" + ref("验收") + "。")
    h("本次需要确认的事项")
    para(get("本次决策"))
    callout(
        "试点结束后的决定",
        v(
            "业务代表按需求编号逐项核对结果。只在目标达到、关键风险解除且变更获批后推广，其余问题登记责任人及复测日期。",
            "〔试点通过条件、需关闭的风险、批准人和下一批计划〕。",
        ),
    )

    ch("依据")
    lead(get("建设边界"))
    h("设计输入与适用范围")
    table(
        ["编号", "依据", "文件与版本定位", "用途及待核事项"],
        [[r[0]] + cells(r[1:], ["类别", "文件名、版本、页码", "适用条款和影响"]) for r in pjt["设计依据"]],
        [16, 31, 58, 63],
        sz=9.4,
        pad=75,
        bold0=True,
    )
    note("N1 为客户需求，S1 为勘测依据。采用新版本时记录差异、受影响的设备和需要复验的需求编号。")
    h("改造范围与外部配合")
    boldpara(
        "本期范围",
        v(
            "、".join(x[0] for x in b["zones"]) + "。以各区域的点位清单和设备交接处为界。",
            "〔园区、楼栋、区域和交接界面〕。",
        ),
    )
    boldpara("客户配合", get("客户配合"))
    gap(3)
    callout(
        "设计冻结前",
        "双方确认需求、勘测和选型依据后，记录采用的文档版本。未核实的标准、产品能力及授权情况列为待确认项，不作为采购或验收承诺。",
    )

    ch("拓扑")
    lead(get("现网说明"))
    for idx, key in enumerate(["现网", "目标"], 1):
        para(
            "图 "
            + str(chapter)
            + "-"
            + str(idx)
            + "　"
            + key
            + "逻辑拓扑"
            + ("（参考图，定稿时替换）" if blank else ""),
            9.7,
            False,
            red,
            "Caption",
            15,
            4,
            2,
            A.CENTER,
            True,
        )
        picture(str(folder / (key + ".png")), key + "逻辑拓扑")
    note(
        "两图分别对应《网络拓扑.drawio》中的现网和目标图页。"
        + (
            "示意图选取两台接入设备展示链路关系，完整数量见" + ref("接入") + "。"
            if not pjt["使用自备图纸"]
            else "链路与设备的详细信息按图纸版本核对。"
        )
    )
    para(get("推荐路径"), 10.4, leading=17.2)

    ch("选型")
    lead(
        v(
            "选择方案时，先核对业务恢复目标，再比较可用线路、设备兼容性与后期扩容条件。本期建议优先解决楼层上联单点问题。",
            "〔说明选型关注点、候选路线及推荐原因〕。",
        )
    )
    h("技术路线的取舍")
    table(
        ["可选方案", "对业务的影响", "适用条件和代价"],
        rows(
            [
                [
                    "局部更新",
                    "保留单上联，施工范围小，可分批更新热点区域。",
                    "单路检修仍影响业务，无法满足连续性目标。",
                ],
                [
                    "双核心改造",
                    "接入设备跨两台核心上联。单条上联中断后保留另一条路径。",
                    "增加上联资源和互联组件，须核对物理路由及聚合兼容性。",
                ],
            ],
            ["方案名称", "业务结果与限制", "前置条件及投入差异"],
        ),
        [32, 69, 67],
        bold0=True,
    )
    h("设备选型与核实依据")
    choices = [pjt["选型"][x] for x in ["核心", "接入", "光模块", "无线", "安全"] if opt.get(x, True)]
    table(
        ["设备或服务", "选择理由", "采购前核实"],
        rows(choices, ["品类及型号", "业务依据和规格约束", "文档版本及限制"]),
        [35, 62, 71],
        sz=9.35,
        pad=72,
        bold0=True,
    )
    note("数量与接口要求见" + ref("接入") + "。型号应与厂商资料、软硬件版本及项目清单一致。")
    callout(
        "选型结论",
        v(
            "暂按功能和容量条件确定设备类别。核实型号、供电、许可及互通能力后，由客户确认采购清单。",
            "〔候选型号、替代条件、复核记录、责任人与确认节点〕。",
        ),
    )

    ch("接入")
    lead(
        v(
            f"本期拟配置 {s} 台 {b['ports']} 口接入交换机。每台使用独立光口上联，按当前下行需求增加 {b['margin']}% 并逐区向上取整，避免用其他区域的余量抵扣缺口。",
            "〔列明接入设备、接口类型、逐区统计口径及扩容比例〕。",
        )
    )
    h("各区域端口核算")
    headers = (
        ["区域", "终端"]
        + (["AP"] if wifi else [])
        + ["接入台数", "含扩容需求", "可用端口"]
        + (["单机供电"] if wifi else [])
    )
    grp = []
    for (z, t, ap, sw), (_, need, cap, poe) in zip(b["zones"], b["capacity"]):
        arr = [z, t] + ([ap] if wifi else []) + [sw, need, cap] + ([f"{poe} W"] if wifi else [])
        grp.append(
            cells(
                arr,
                ["区域", "点位"]
                + (["AP"] if wifi else [])
                + ["台数", "扩容后", "容量"]
                + (["供电"] if wifi else []),
            )
        )
    table(
        headers,
        grp,
        [27, 19] + ([17] if wifi else []) + [21, 29, 25] + ([26] if wifi else []),
        sz=9.2,
        align=tuple(range(1, len(headers))),
    )
    if wifi:
        note(
            v(
                f"每台按均分后的 AP 数向上取整，再预留 1 台，单口供电端按 {b['power']} W 估算。无 AP 的区域不计供电。布点不均时按实际设备逐台复核。",
                "〔单口功率、单机预算和预留点位的计算方法〕。",
            )
        )
    h("上联与单点故障")
    para(
        v(
            f"每台接入交换机配置 2 条 {speed}GE 上联，共 {links} 条、{2 * links} 只上联光模块。每台核心至少提供 {s} 个接入侧接口，另留出口和互联接口。",
            "〔列出上联带宽、光口、纤芯、模块及核心预留〕。",
        )
    )
    table(
        ["故障范围", "保留能力与限制", "复核方法"],
        rows(
            [
                [
                    "单条上联",
                    f"接入设备仍有一条 {speed}GE 路径。",
                    "按" + ref("验收") + "计时，并复测剩余带宽和业务质量。",
                ],
                ["同路由光缆", "共用管道可能导致两条链路同时中断。", "标出共用段，确认是否增设独立路由。"],
                ["设备与电源", "单台接入设备故障仍影响直连用户。", "复核机柜配电、备用电源和设备替换时限。"],
            ],
            ["故障点", "影响边界", "冗余或应对措施"],
        ),
        [33, 65, 70],
        sz=9.25,
        pad=65,
        bold0=True,
    )
    h("网关与地址规划")
    para(
        v(
            "办公网关设在核心，保留现有地址分配和域名解析服务。按峰值终端和租期复核地址池，固定地址单独登记。网段、地址和接口分配见 D02 对应版本。",
            "〔网关位置、跨网段转发、出口回程、地址池及详细设计定位〕。",
        )
    )

    gap(3)
    callout(
        "扩容触发条件",
        v(
            "当任一区域新增点位将占用预留端口，或单链路剩余带宽无法承载关键业务时，先核查局部扩容能力，再评估新增交换机、纤芯和核心端口。",
            "〔容量预警门槛、扩容顺序和复核人〕。",
        ),
    )
    if wifi:
        ch("无线")
        area_count = sum(x[2] > 0 for x in b["zones"])
        lead(
            v(
                f"共 {area_count} 个区域规划无线覆盖，初估 {a} 台 AP。点位和数量在勘测、仿真及试点实测后确认。各区域暂按相同的高峰业务模型估算。",
                "〔重点应用、区域差异、点位数量及估算条件〕。",
            )
        )
        h("单个覆盖区域的并发需求")
        data = []
        peak = 0
        for name in ["会议", "办公"]:
            cnt = m[name + "并发"]
            rate = m[name + "下行"]
            peak += cnt * rate
            data.append([name + "区", f"{cnt} 台", f"{rate} Mbit/s", f"{cnt * rate} Mbit/s"])
        data.append(["区域合计", str(m["会议并发"] + m["办公并发"]) + " 台", "按场景相加", f"{peak} Mbit/s"])
        table(
            ["业务类型", "峰值并发", "单终端下行", "合计下行"],
            rows(data, ["业务区域", "并发数", "带宽", "业务量"]),
            [42, 38, 44, 44],
            highlight=True,
        )
        note(
            v(
                f"若全部覆盖区域同时达到峰值，估算下行需求为 {peak * area_count} Mbit/s。出口需求还要核对外网占比、上行业务和已有负荷。",
                "〔并发叠加假设、上下行比例及出口复核方法〕。",
            )
        )
        h("点位与射频设计")
        boldpara(
            "覆盖",
            v(
                "在重点工位和会议座位验证 5 GHz 覆盖。核对吊顶、玻璃和金属隔断，墙体材质未确定的区域先列为待勘。",
                "〔频段、重点区域与障碍物〕。",
            ),
        )
        boldpara(
            "容量",
            v(
                "记录关联分布、信道利用率、重传及业务吞吐。终端过度集中时先复核安装位置、功率与信道，再决定是否加点。",
                "〔现场容量验证与调整条件〕。",
            ),
        )
        h("规划与实测文件")
        table(
            ["阶段", "交付内容或核对方式"],
            [
                ["规划成果", "D03 · " + attached("无线成果") + "。按楼层、图例、频段及仿真假设索引。"],
                ["业务实测", "依据 " + reqids("无线") + " 的约定条件复测并留存原始记录。仿真图只用于设计评审。"],
                ["变更复核", "点位调整后，同步核对端口、供电、许可、材料清单和竣工图。"],
            ],
            [32, 136],
            bold0=True,
        )
    if sec:
        ch("安全")
        lead(
            v(
                "按用户身份和业务资源确认最小访问范围。业务负责人批准权限，运维人员按已批准的角色清单维护，安全负责人核查例外项。",
                "〔业务范围、角色与权限审批责任〕。",
            )
        )
        h("业务访问矩阵")
        table(
            ["访问主体", "目标资源", "接入与访问条件", "验证依据"],
            rows(pjt["访问规则"], ["人员或终端", "业务资源", "授权条件与例外", "证据定位"]),
            [33, 38, 57, 40],
            sz=9.3,
            pad=90,
        )
        note("与业务验收表中的 " + reqids("安全") + " 对应。权限例外需列明申请方、业务理由、到期日和回收责任。")
        h("安全边界与异常处置")
        para(
            v(
                "访客使用独立网段，业务流量经边界设备访问已授权的服务。办公终端按职责访问内部业务。认证服务异常时，分别确认办公和访客准入行为并在试点验证。",
                "〔安全域划分、认证依赖、例外路径与异常处置〕。",
            )
        )
        h("运维交接")
        boldpara("监测与告警", get("运行维护"))
        boldpara("备份与恢复", "变更前保留配置和版本基线，变更后复核并归档。按约定周期验证备份可用性和恢复步骤。")
        boldpara(
            "日志与权限", "客户确定留存期限和查询权限。移交时回收临时账号，敏感信息通过客户认可的独立渠道交接。"
        )
    if cost:
        ch("投资")
        tax = b["tax"]
        amt = number(b["total"])
        lead(
            v(
                f"本期{tax}投资估算为人民币 {amt} 元。{pjt['价格依据']}",
                "本期投资估算为〔币种、金额和税务口径〕。〔报价来源、版本、有效期和计量范围〕。",
            )
        )
        h("投资构成")
        from budget import items

        lineitems = []
        for i, (name, desc, unit) in enumerate(items):
            if not wifi and i in [2, 4]:
                continue
            lineitems.append(
                cells(
                    [name, desc, unit, b["qty"][i], number(b["prices"][i]), number(b["costs"][i])],
                    ["品类", "计量依据", "单位", "数量", "单价", "小计"],
                )
            )
        lineitems.append(["合计", v("人民币，" + tax, "〔税务口径〕"), "", "", "", fld(amt, "合计")])
        table(
            ["项目", "计量依据", "单位", "数量", "单价（元）", "小计（元）"],
            lineitems,
            [30, 41, 20, 20, 28, 29],
            sz=9.1,
            pad=65,
            lh=14.5,
            align=(3, 4, 5),
            highlight=True,
        )
        note(
            "以 D04 的分项计算为准，摘要按万元取两位小数。"
            + (
                v(f"本期拟复用 {b['reuse']} 份管理许可，新增 {b['qty'][4]} 份。", "〔授权扣减依据〕。")
                if wifi
                else ""
            )
        )
        h("估算范围及费用变化")
        para(get("费用边界"))
        para("复用条件或数量发生变化时，先登记原因、受影响的清单行及工期，再由双方确认追加范围和费用。")
        callout(
            "数量核对",
            v(
                f"{s} 台接入交换机 × 每台 2 条上联 × 每条 2 端，共需 {4 * s} 只上联光模块。核心互联配套单列，规格按纤型和实测距离确定。",
                "〔高价值或易漏算设备的数量、来源及复核人〕。",
            ),
        )
    if opt["实施"]:
        ch("实施")
        lead(
            v(
                f"自设备到齐且开工条件满足后，预计用 {m['实施周']} 周完成建设。每批迁移单独安排维护窗口，前一批通过后再推进下一批。",
                "自〔前提条件〕起预计〔工期〕。分〔批次〕组织实施。",
            )
        )
        h("里程碑与放行条件")
        table(
            ["阶段", "执行内容", "进入下一阶段的条件", "牵头方"],
            rows(
                [
                    ["准备", "复核光纤、供电及设备兼容性。", "复用条件和设计版本已确认。", "设计组"],
                    ["试点", pjt["试点"] + "按需求编号实测。", "关键业务达标，客户同意推广。", "实施组"],
                    ["迁移", "分区迁移，逐批验证业务。", "验证通过，变更记录及偏差清单齐备。", "交付组"],
                    ["移交", "完成复测、竣工回填和培训。", "证据归档，遗留项落实责任人与期限。", "项目经理"],
                ],
                ["阶段", "范围与批次", "放行依据", "责任方"],
            ),
            [24, 51, 66, 27],
            sz=9.25,
            pad=70,
        )
        h("维护窗口与回退条件")
        win = m["窗口分钟"]
        u, vv, y, z = win
        para(
            v(
                f"每批预留 {sum(win)} 分钟。基线及备份检查 {u} 分钟，实施 {vv} 分钟，业务验证 {y} 分钟。最迟在第 {u + vv + y} 分钟决定是否回退，为恢复和复测保留 {z} 分钟。",
                "〔窗口长度、各阶段时长、最迟回退时间和责任人〕。",
            )
        )
        para(
            "关键业务不可用时，暂停后续批次。客户变更负责人按预案作出回退决定，工程师恢复原路径，业务代表复核并留存结果。"
        )
        h("风险与应对措施")
        risks = [
            ["光纤复测不通过", "核实替代路径与施工周期，调整受影响区域的迁移顺序。", "设施组"],
            ["代表无法到场", "预先确定替补人员。缺少业务验证条件时重新安排窗口。", "客户项目组"],
        ]
        if wifi:
            risks.insert(1, ["控制器余量不足", "采购前核实纳管上限及许可余量，确认增补范围。", "无线组"])
        table(
            ["风险", "应对措施", "责任方"],
            rows(risks, ["风险描述", "影响与处理措施", "责任人"]),
            [38, 98, 32],
            sz=9.25,
            pad=64,
        )
    for idx, extra in enumerate(pjt["补充章节"]):
        ch("专题" + str(idx))
        lead(fld(extra["说明"], "专题目标"))
        for title, body in extra["小节"]:
            h(title)
            para(fld(body, "专题内容与依据"))
    ch("验收")
    lead("双方应在开工前确认以下目标与方法。按同一需求编号记录测试区域、时间、终端、应用版本和证据位置。")
    h("业务验收矩阵")
    table(
        ["需求", "验证方法与范围", "拟定通过标准", "留存证据"],
        [
            [r[0] + "\n" + fld(r[2], "名称")] + cells(r[5:8], ["测试条件及过程", "通过标准", "证据编号"])
            for r in req
        ],
        [26, 52, 57, 33],
        sz=9.3,
        lh=15.3,
        pad=75,
        bold0=True,
    )
    h("判定与复验")
    para(
        "已测且达到约定目标的项目记为“通过”。已测且未达标的项目记为“未通过”。缺少阈值、证据或仍有区域未测时记为“待验证”。"
    )
    para(
        "按需求编号登记偏差位置、影响、整改责任和期限。复测采用相同方法，保留首次和复测证据。由业务代表和项目负责人确认结果。"
    )
    callout(
        "验收范围",
        "本次评审确认目标和方法。需求与验收表初始状态为待验证，正式结果须以现场实测记录为依据并单独签署。",
    )
    ch("交付")
    lead("本页区分本次随附文件和后续提交项。详细设计的设备、连线、地址和接口信息按原件中的工程、版本和页签核对。")
    fileset = [
        ["D01", "网络建设技术方案书", code + " / " + ver, "本次评审 · 设计组"],
        ["D02", "华为官方 LLD 原件", attached("LLD"), "深化设计 · 设计组"],
    ]
    if wifi:
        fileset.append(["D03", "无线规划报告及点位图", attached("无线成果"), "试点前 · 无线组"])
    fileset.append(["D04", "设备及材料清单", v("随附 · 设备清单.xlsx", "〔清单文件与版本〕"), "评审 · 方案组"])
    if opt["实施"]:
        fileset.append(
            ["D05", "实施、回退及验证方案", v("待按批准窗口编制", "〔状态和变更编号〕"), "迁移前 · 实施组"]
        )
    fileset.extend(
        [
            [
                "D06",
                "需求与验收表",
                v("随附空白结果表，现场复测后签认", "〔记录版本与归档位置〕"),
                "移交 · 交付组",
            ],
            ["D07", "现网与目标拓扑", v("随附 · 网络拓扑.drawio", "〔图纸编号与版本〕"), "评审 · 设计组"],
        ]
    )
    h("交付文件与责任")
    table(
        ["编号", "文件", "交付状态与定位", "节点及责任方"],
        fileset,
        [17, 45, 64, 42],
        sz=9.2,
        lh=14.5,
        pad=65,
        bold0=True,
    )
    gap(4)
    callout(
        "详细设计与现场差异",
        "保留华为官方 LLD 原有结构和内容。差异另行登记原页签、调整原因、确认人与生效版本。竣工图反映现场实际，敏感资料通过约定渠道交接。",
    )
    h("评审意见")
    para("评审结论　　□ 同意本方案　　　□ 修改后复审　　　□ 暂缓决定", 10.5, True, nv, leading=18, after=5)
    para(
        v(
            "待确认事项　试点条件、设备兼容性和验收目标由项目组在采购前提交复核。",
            "待确认事项　〔事项、责任人、完成日期与复审条件〕",
        ),
        10,
        leading=16,
        after=6,
    )
    table(
        ["确认角色", "核对内容" if blind else "单位 / 部门", "状态" if blind else "签字", "日期"],
        [["客户代表", "", "", ""], ["技术负责人", "", "", ""], ["项目负责人", "", "", ""]],
        [38, 55, 43, 32],
        sz=9.4,
        lh=14,
        pad=60,
        minimum=28,
    )
    note(
        "按招标文件规定的表样和匿名要求复核技术册。"
        if blind
        else "签署范围仅限本版技术方案。采购、生产变更及最终验收分别办理。"
    )
    d.save(out)
    portabilize(out)
