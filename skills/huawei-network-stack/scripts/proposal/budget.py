"""蓝字为录入值，黑字为公式。静态读回录入值，绝不执行输入文件中的宏。"""

from decimal import Decimal, ROUND_HALF_UP
from math import ceil
import xlsxwriter as xw
import openpyxl as ox


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def money(v):
    return Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def number(x):
    return f"{money(x):,.2f}"


items = [
    ("核心交换机", "互联与上联能力", "台"),
    ("接入交换机", "按各区域独立端口核算", "台"),
    ("无线 AP", "按点位统计", "台"),
    ("上联光模块", "每条链路两端各一只", "只"),
    ("无线管理许可", "扣除可复用许可", "份"),
    ("核心互联配套", "互联组件与线缆", "套"),
    ("实施服务", "部署、验证、培训与移交", "项"),
]


def read(path, wireless=True, priced=True):
    wb = ox.load_workbook(path, read_only=False, keep_links=False)
    a = wb["区域规划"]
    b = wb["设备清单"]

    def cell(s, p):
        x = s[p]
        require(x.data_type not in ["e", "f"], f"{s.title} {p} 录入区只接受常量")
        return x.value

    def n(s, p, low=0, high=100000):
        x = cell(s, p)
        require(
            type(x) in (float, int) and low <= x <= high and int(x) == x,
            f"{s.title} {p} 应为 {low} 至 {high} 的整数",
        )
        return int(x)

    zones = []
    for r in range(6, 18):
        tag = cell(a, "A" + str(r))
        if tag is None:
            require(all(a[c + str(r)].value is None for c in "BCD"), f"区域规划第 {r} 行缺少区域")
            continue
        require(isinstance(tag, str) and 1 <= len(tag.strip()) <= 16, "区域名称须为 1 至 16 个字符的文本")
        zones.append((tag.strip(), n(a, f"B{r}"), n(a, f"C{r}") if wireless else 0, n(a, f"D{r}", 1)))
    require(zones and len(set(z[0] for z in zones)) == len(zones), "区域不能为空或同名")
    require(not any(a.cell(r, 1).value is not None for r in range(24, a.max_row + 1)), "区域超过固定录入区")
    tax = cell(b, "B3") if priced else ""
    if priced:
        require(tax in ["含税", "未税"], "税务口径只能选含税或未税")
    prices = []
    for i, (name, *_) in enumerate(items):
        require(
            cell(b, "A" + str(6 + i)) == name
            or (i in (2, 4) and not wireless and cell(b, "A" + str(6 + i)) == "不适用"),
            "请保留清单行次与品名，并从完整输入表生成",
        )
        if not priced or not wireless and i in (2, 4):
            prices.append(money(0))
            continue
        v = cell(b, "E" + str(i + 6))
        require(
            type(v) in (int, float) and 0 <= v < 1e9 and money(v) == Decimal(str(v)),
            f"{name} 单价须为非负数且最多两位小数",
        )
        prices.append(money(v))
    for pos, v in [("D6", 2), ("D11", 1), ("D12", 1)]:
        require(cell(b, pos) == v, "固定双核心及配套数量不可直接更改，需调整工程模型")
    opts = dict(
        zones=zones,
        ports=n(a, "B20", 1, 512),
        margin=n(a, "D20", 0, 100),
        power=n(a, "F20", 1, 100) if wireless else 0,
        reuse=n(a, "H20") if wireless else 0,
        tax=tax,
        prices=prices,
        wireless=wireless,
        priced=priced,
    )
    wb.close()
    return opts


def compute(d):
    zones = d["zones"]
    N = sum(x[1] for x in zones)
    A = sum(x[2] for x in zones)
    S = sum(x[3] for x in zones)
    require(not d["wireless"] or A > 0, "启用无线时至少需要一个无线点位")
    require(d["reuse"] <= A, "复用许可超过点位数，请填本次实际抵扣量")
    results = []
    for name, w, a, s in zones:
        reserved = ceil((w + a) * (100 + d["margin"]) / 100)
        cap = s * d["ports"]
        p = (ceil(a / s) + 1) * d["power"] if a else 0
        require(reserved <= cap, f"{name} 预留后需 {reserved} 口，已设计 {cap} 口")
        results.append((w + a, reserved, cap, p))
    q = [2, S, A, S * 4, A - d["reuse"], 1, 1]
    costs = [money(x * y) for x, y in zip(q, d["prices"])]
    return dict(**d, N=N, A=A, S=S, capacity=results, qty=q, costs=costs, total=sum(costs), links=S * 2)


def write(d, path):
    z = d["zones"]
    wifi = d["wireless"]
    pr = d["priced"]
    wb = xw.Workbook(str(path), {"strings_to_urls": False, "strings_to_formulas": False})
    b = wb.add_worksheet("设备清单")
    a = wb.add_worksheet("区域规划")

    def fmt(color="#252525", size=11, bold=False, align="left", num=None, edge=1):
        kw = dict(
            font_name="Arial",
            font_size=size,
            font_color=color,
            bold=bold,
            align=align,
            valign="vcenter",
            bottom=edge,
            bottom_color="#CECECE",
            text_wrap=True,
        )
        if num:
            kw["num_format"] = num
        return wb.add_format(kw)

    head = fmt(bold=True, edge=2)
    title = fmt(size=17, bold=True, edge=0)
    note = fmt("#555555", 10, edge=0)
    ed = fmt("#185D93")
    dark = fmt()
    num = fmt(align="right", num="#,##0")
    edit = fmt("#185D93", align="right", num="#,##0")
    pc = fmt("#185D93", align="right", num="#,##0.00")
    amount = fmt(align="right", num="#,##0.00")
    total = fmt(bold=True, align="right", num="#,##0.00", edge=2)
    for sh, widths in [
        (b, [21, 32, 9, 12, 16, 18] if pr else [23, 43, 13, 14]),
        (a, [19, 12, 12, 12, 13, 14, 13, 16]),
    ]:
        sh.set_landscape()
        sh.set_paper(9)
        sh.fit_to_pages(1, 1)
        sh.hide_gridlines(2)
        sh.freeze_panes(5, 1)
        sh.set_margins(0.32, 0.32, 0.35, 0.45)
        sh.set_footer("&L" + ("示例数据  /  仅供评审" if d.get("demo") else "项目核算") + "&R&P / &N")
        sh.set_default_row(24)
        sh.set_row(0, 34)
        sh.set_row(4, 32)
        for i, width in enumerate(widths):
            sh.set_column(i, i, width)
    mark = "   /   虚构示例" if d.get("demo") else ""
    a.merge_range("A1:H1", "区域规划与接入容量" + mark, title)
    a.merge_range(
        "A2:H2", "蓝字可改。按区域填写在用终端、规划接入设备。E 至 H 列由公式重算，空行可继续录入。", note
    )
    a.merge_range(
        "A3:H3",
        "每台接入交换机双上联。单机供电按均衡分配并额外预留一个 AP 估算，工程师须按实际布点复核。"
        if wifi
        else "按每台接入交换机两条上联核算。",
        note,
    )
    a.write_row(
        4,
        0,
        [
            "区域",
            "有线点位",
            "AP 数" if wifi else "保留",
            "接入台数",
            "占用端口",
            "含扩容需求",
            "可用端口",
            "单机 PoE / W" if wifi else "保留",
        ],
        head,
    )
    for r in range(6, 18):
        vals = z[r - 6] if r - 6 < len(z) else (None,) * 4
        a.write_row(r - 1, 0, list(vals), edit)
        a.write("A" + str(r), vals[0], ed)
        for col, form, y in zip(
            "EFGH",
            [
                f"B{r}+C{r}",
                f"ROUNDUP(E{r}*(100+$D$20)/100,0)",
                f"D{r}*$B$20",
                f"IF(C{r}=0,0,(ROUNDUP(C{r}/D{r},0)+1)*$F$20)",
            ],
            d["capacity"][r - 6] if r - 6 < len(z) else [""] * 4,
        ):
            a.write_formula(f"{col}{r}", f'=IF(A{r}="","",{form})', num, y)
    a.write("A18", "合计 / 峰值", head)
    for i, col in enumerate("BCDEFGH"):
        values = [(*x[1:], *y)[i] for x, y in zip(z, d["capacity"])]
        a.write_formula(
            col + "18",
            f"={'MAX' if col == 'H' else 'SUM'}({col}6:{col}17)",
            num,
            max(values) if col == "H" else sum(values),
        )
    a.write_row(
        19,
        0,
        [
            "单机端口",
            d["ports"],
            "扩容 %",
            d["margin"],
            "单口 W" if wifi else "保留",
            d["power"],
            "许可抵扣" if wifi else "保留",
            d["reuse"],
        ],
        head,
    )
    center = fmt(bold=True, align="center", edge=2)
    for col, text in zip("ACEG", ["单机端口", "扩容 %", "单口 W", "许可抵扣"]):
        a.write(col + "20", text, center)
    for c in "BDFH":
        a.write(
            c + "20",
            d[dict(B="ports", D="margin", F="power", H="reuse")[c]],
            fmt("#185D93", align="center", num="#,##0", edge=2),
        )
    a.merge_range("A22:H22", "", note)
    a.write_formula(
        "A22",
        '=IF(SUMPRODUCT(--(F6:F17>G6:G17))>0,"端口不足，请复核","各区域均满足当前端口预留要求")',
        note,
        "各区域均满足当前端口预留要求",
    )
    a.conditional_format(
        "F6:F17",
        {
            "type": "formula",
            "criteria": "=F6>G6",
            "format": wb.add_format({"font_color": "#BB1822", "bold": True}),
        },
    )
    for area in ["B6:C17", "D6:D17"]:
        a.data_validation(area, {"validate": "integer", "criteria": ">=", "value": int(area[0] == "D")})
    if not wifi:
        for col in [2, 7]:
            a.set_column(col, col, None, None, {"hidden": True})
        a.write_blank("E20", None, head)
        a.write("F20", 0, head)
        a.write_blank("G20", None, head)
    last = "F" if pr else "D"
    b.merge_range("A1:" + last + "1", "设备及材料清单" + mark, title)
    b.merge_range(
        "A2:" + last + "2",
        "数量取自“区域规划”。蓝字为输入，单价须采用同一税务口径。更换口径不会自动换算价格。"
        if pr
        else "数量取自“区域规划”。按本期建设范围统计。",
        note,
    )
    if pr:
        b.write("A3", "人民币 / 元", head)
        b.write("B3", d["tax"], ed)
        b.data_validation("B3", {"validate": "list", "source": ["含税", "未税"]})
        b.merge_range("C3:F3", "", total)
        b.write_formula("C3", "=F13", total, float(d["total"]))
        b.data_validation("E6:E12", {"validate": "decimal", "criteria": ">=", "value": 0})
    b.write_row(
        4, 0, ["项目", "选型或计量依据", "单位", "数量"] + (["单价 / 元", "小计 / 元"] if pr else []), head
    )
    for i, ((name, desc, unit), f) in enumerate(
        zip(items, ["2", "'区域规划'!D18", "'区域规划'!C18", "D7*4", "D8-'区域规划'!H20", "1", "1"])
    ):
        r = i + 6
        b.write_row(r - 1, 0, [name, desc, unit], dark)
        if f.isdecimal():
            b.write("D" + str(r), int(f), num)
        else:
            b.write_formula("D" + str(r), "=" + f, num, d["qty"][i])
        if pr:
            b.write("E" + str(r), float(d["prices"][i]), pc)
            b.write_formula("F" + str(r), f"=ROUND(D{r}*E{r},2)", amount, float(d["costs"][i]))
        if not wifi and i in [2, 4]:
            b.set_row(r - 1, None, None, {"hidden": True})
            b.write("A" + str(r), "不适用", dark)
            b.write("B" + str(r), "", dark)
    if pr:
        b.merge_range("A13:E13", "", head)
        b.write_formula("A13", '="估算合计（"&B3&"）"', head, "估算合计（" + d["tax"] + "）")
        b.write_formula("F13", "=SUM(F6:F12)", total, float(d["total"]))
    b.merge_range(
        "A15:" + last + "15", "两台核心，每台接入设备两条上联，每条上联两端各一只光模块。核心互联配套单列。", note
    )
    b.merge_range(
        "A16:" + last + "16", "本表修改后需重新生成方案书。交付前复核型号、兼容性、库存及附件版本。", note
    )
    wb.close()
