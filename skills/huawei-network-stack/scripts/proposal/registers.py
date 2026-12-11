"""Project registers. Blue cells are inputs. Portable CSV schema mirrors the installed experts."""

import csv
import openpyxl as xl
import xlsxwriter as xw
from budget import require

# Each tuple defines a worksheet, its entry columns, and the limit of its interpretation.
BOOKS = {
    "W01": (
        "需求跟踪与验收",
        [
            (
                "需求与验收",
                "项目 站点 楼栋 需求编号 适用范围 业务需求 需求出处 勘察依据 设计定位 验收方法 通过门槛 实测结果 状态 结果证据 负责人 后续行动",
                "同一需求沿用原编号。PASS 和 FAIL 均需完整的实测、阈值和证据，缺项选 PENDING。",
            ),
            (
                "验收用例",
                "需求编号 用例编号 前提条件 操作场景 观测时长 预期值 实测值 单位 记录编号 见证人 复测日期",
                "复测新增一行，保留原记录。指标和实测使用相同单位。",
            ),
        ],
    ),
    "W02": (
        "现场勘察与资源核算",
        [
            (
                "场地记录",
                "站点 楼层 位置编号 勘察日期 机柜余量 配电余量 布线路径 可用纤芯 照片编号 未勘区域 责任方",
                "标明余量单位，照片单独受控保管。",
            ),
            (
                "接入容量",
                "位置编号 有线端口 AP端口 其他端口 预留比例 可用端口 需用端口 剩余端口 核对结果",
                "预留比例以百分比输入。需用端口向上取整，负余量需调整方案。",
            ),
        ],
    ),
    "W03": (
        "无线点位与供电",
        [
            (
                "AP点位",
                "站点 楼栋 楼层 AP编号 位置 型号 交换机 预留功率W 来源",
                "按物理 AP 填写一行，同一站点、楼栋和楼层内编号唯一。功率为交换机供电侧预留。",
            ),
            (
                "交换机预算",
                "站点 楼栋 交换机 可用供电口 可分配功率W 依据 已用端口 已用功率W 端口余量 功率余量W",
                "按站点、楼栋和交换机汇总点位表。仅汇总有匹配键的记录，另核对点位漏配、单口能力和上联。",
            ),
            (
                "实测记录",
                "楼层 测点编号 频段 终端与方向 信号dBm 信噪比dB 业务结果 通过条件 证据 判定",
                "注明测量日期和工具，仿真结果不得混填。",
            ),
        ],
    ),
    "W04": (
        "物料审核与数量差异",
        [
            (
                "数量核对",
                "清单行 站点 料号 单位 设计数 备件数 可复用数 已列数量 应采数量 数量差异 依据",
                "数量差异为已列减应采。正值多列，负值少列。甲供和套装需先按供货口径拆分。",
            ),
            (
                "兼容核验",
                "清单行 主件 配件 软件版本 适用条件 原厂资料定位 核实结果 责任角色",
                "授权及订阅周期单独复核，不能只看数量。",
            ),
        ],
    ),
    "W05": (
        "工程进度与变更窗口",
        [
            (
                "里程碑",
                "任务编号 阶段 起止时间 依赖项目 见证点 负责角色 交付物 完成依据 风险与措施",
                "按现场基准更新，实际状态需有记录。",
            ),
            (
                "窗口预算",
                "变更编号 窗口分钟 实施分钟 验证分钟 回退分钟 回退复测分钟 缓冲分钟 机动分钟 决策点分钟",
                "决策点从窗口起点算起，已扣回退、回退复测与缓冲。机动分钟为负时需重排，不能自动放行。",
            ),
            (
                "变更确认",
                "变更编号 关联需求 原基准 建议变更 影响范围 复核条件 批准依据 生效版本 回填人",
                "提议、批准和实际执行记录分别保留。",
            ),
        ],
    ),
    "W06": (
        "施工连线与竣工回填",
        [
            (
                "安装与竣工",
                "本端设备 本端端口 对端设备 对端端口 模式 业务标记 项目 站点 楼栋 楼层 链路编号 需求编号 位置 设计依据 实接本端 实接端口 实接对端 对端实口 实物证据 差异状态 竣工依据 复核人",
                "原设计六列保留。实接端点据实填写，PENDING 待查，OPEN 差异，MATCHED 一致，UPDATED 已回填。",
            ),
            (
                "到货核对",
                "批次 清单行 物料代号 单位 应到 实到 破损 可用数量 缺口 保管人",
                "差额为应到减可用，超收时单独确认归属。",
            ),
            (
                "竣工图纸",
                "图号 图纸名称 位置 设计版次 变更编号 竣工版次 源文件 签收依据",
                "竣工图需能定位已核实的实体链路。",
            ),
        ],
    ),
    "W07": (
        "问题整改与复验",
        [
            (
                "整改台账",
                "问题编号 项目或站点 设备代号 问题简述 原始证据位置 变更编号 实施状态 负责人 到期日 复验方法及通过条件 复验时间 复验结果 复验证据位置 问题状态 下一步",
                "问题复发沿用原编号并新增记录。实施完成不等于复验通过。",
            ),
            (
                "工程质检",
                "检查点号 原始等级 依据条款 现场证据 整改要求 到期日 问题编号 复核意见",
                "记录原厂分级与条款，保留未检查项。",
            ),
        ],
    ),
    "W08": (
        "资产与运维保障",
        [
            (
                "资产清册",
                "资产代号 站点 位置 设备角色 型号 数量 软件版次 维保到期 支持截止 原始依据",
                "使用脱敏代号，原始硬件标识和管理地址按约定另交。",
            ),
            (
                "服务指标",
                "业务 周期 应服务分钟 约定扣除分钟 有效中断分钟 可用率 数据源",
                "有效中断不含已扣除时段。按服务协议核实统计方法，分母不完整时不填。",
            ),
            (
                "运行事件",
                "事件号 发现时间 影响业务 影响范围 恢复时间 根因状态 预防措施 复查日期",
                "记录时区和实际恢复证据。",
            ),
        ],
    ),
    "W09": (
        "安全域与权限复核",
        [
            (
                "业务访问矩阵",
                "申请编号 业务角色 来源域 目标域 服务用途 授权范围 有效期 审批凭据 验证结果 复核人",
                "只填写业务级信息，敏感参数与凭据另行保管。",
            ),
            (
                "安全差距",
                "控制条款 适用依据 现有措施 证据编号 剩余差距 优先级 整改计划 责任方",
                "以适用条款为基准，保留未核实项。",
            ),
            (
                "例外登记",
                "例外编号 申请理由 影响范围 补偿措施 批准角色 生效时间 到期日 复核凭据",
                "不得默认续期，复审后另记批准依据。",
            ),
        ],
    ),
    "W10": (
        "资料移交与培训",
        [
            (
                "文件交接",
                "交付编号 文件名 版本 日期 原件或副本 摘要或定位 分发范围 交付状态 接收角色 回执编号",
                "保留原厂文件和版本。未收到原件时填待交付，不能选已签收。",
            ),
            (
                "运维交接",
                "服务对象 保障边界 支持角色 备份记录 恢复验证 资料位置 接收回执",
                "仅记保管角色与凭证编号，不填写账号口令。",
            ),
            (
                "培训记录",
                "课程编号 岗位 应到 实到 完成实操 达标人数 待补训人数 考核依据 复训日期",
                "按岗位统计，待补训人数按应到减达标计算。",
            ),
        ],
    ),
    "W11": (
        "投标逐条响应",
        [
            (
                "技术响应",
                "条款编号 来源页码 实质条款 招标原文 响应描述 偏离性质 偏离说明 证明文件 证明页码 复核状态",
                "按招标指定表式调整。匿名技术标应核对文件属性、图文件及文内身份线索。",
            ),
            (
                "澄清记录",
                "澄清编号 原条款 生效日期 修订内容 影响文件 更新版次 核实依据",
                "保留原条款编号和变更顺序。",
            ),
        ],
    ),
    "W12": (
        "商务报价明细",
        [
            (
                "报价明细",
                "行号 料号 名称 计量单位 数量 未税单价 税率 未税金额 税额 含税金额 报价依据",
                "仅用于获授权的商务分册。人民币，逐行未税额及税额四舍五入到分。税率填写百分比，核实报价有效期。",
            )
        ],
    ),
}

CSV = {
    "需求与验收": (
        "requirements-acceptance",
        "project,site,building,requirement_id,scope,requirement,requirement_source,survey_ref,design_ref,acceptance_method,acceptance_target,result,status,result_evidence,owner,next_action",
    ),
    "安装与竣工": (
        "installation-as-built",
        "LocalDevice,LocalPort,PeerDevice,PeerPort,Mode,VLAN_or_IP,project,site,building,floor,link_id,requirement_id,location,design_ref,actual_local_device,actual_local_port,actual_peer_device,actual_peer_port,physical_evidence,deviation_status,as_built_ref,reviewer",
    ),
    "整改台账": ("remediation-ledger", BOOKS["W07"][1][0][1].replace(" ", ",")),
    "AP点位": ("ap-handoff", "site,building,floor,ap_id,location,model,switch,poe_reserved_w,source"),
    "交换机预算": ("poe-budget", "site,building,switch,available_poe_ports,allocatable_poe_w,source"),
}

# The range must be complete before a numerical result can be displayed.
CALCS = {
    "接入容量": ("B:F", {"G": "ROUNDUP(SUM(B@:D@)*(1+E@),0)", "H": "F@-G@", "I": 'IF(H@<0,"不足","余量非负")'}),
    "数量核对": ("E:H", {"I": "MAX(0,E@+F@-G@)", "J": "H@-I@"}),
    "窗口预算": ("B:G", {"H": "B@-SUM(C@:G@)", "I": "B@-SUM(E@:G@)"}),
    "到货核对": ("E:G", {"H": 'IF(G@>F@,"核对破损数",F@-G@)', "I": 'IF(ISNUMBER(H@),MAX(E@-H@,0),"")'}),
    "服务指标": ("C:E", {"F": 'IF(OR(C@<=D@,E@>C@-D@),"核对时长",1-E@/(C@-D@))'}),
    "培训记录": ("C:F", {"G": 'IF(OR(D@>C@,E@>D@,F@>E@),"核对人数",C@-F@)'}),
    "报价明细": ("E:G", {"H": "ROUND(E@*F@,2)", "I": "ROUND(H@*G@,2)", "J": "H@+I@"}),
}
ENUMS = {
    "状态": ["PENDING", "PASS", "FAIL"],
    "差异状态": ["PENDING", "OPEN", "MATCHED", "UPDATED"],
    "问题状态": ["待整改", "待复验", "已关闭", "重新打开"],
    "交付状态": ["待交付", "待签收", "已签收", "不适用"],
    "偏离性质": ["待核", "无偏离", "正偏离", "负偏离"],
    "实质条款": ["待核", "是", "否"],
}
NUMBERS = {"AP点位": "H", "交换机预算": "DE", "资产清册": "F"}
RATES = {"预留比例", "税率", "可用率"}
LAST = 25


def formula(name, col, n):
    if name == "交换机预算" and col in "GHIJ":
        cond = ",".join(f"'AP点位'!${k}$6:${k}${LAST},{k}{n}" for k in "AB") + f",'AP点位'!$G$6:$G${LAST},C{n}"
        power = f"'AP点位'!$H$6:$H${LAST}"
        op = {
            "G": f"COUNTIFS({cond})",
            "H": f'IF(COUNTIFS({cond},{power},"")>0,"待核",SUMIFS({power},{cond}))',
            "I": f'IF(ISNUMBER(D{n}),D{n}-G{n},"")',
            "J": f'IF(AND(ISNUMBER(E{n}),ISNUMBER(H{n})),E{n}-H{n},"")',
        }[col]
        return f'=IF(COUNTA(A{n}:C{n})=3,{op},"")'
    bounds, expr = CALCS.get(name, ("", {}))
    if col not in expr:
        return None
    a, b = bounds.split(":")
    region = f"{a}{n}:{b}{n}"
    return f'=IF(COUNT({region})={ord(b) - ord(a) + 1},{expr[col].replace("@", str(n))},"")'


def write(folder, code, accent="B51D25", data=None, meta=None):
    data = data or {}
    title, tabs = BOOKS[code]
    path = folder / (code + " " + title + ".xlsx")
    wb = xw.Workbook(path, {"strings_to_urls": False, "strings_to_formulas": False})

    def fmt(**opts):
        return wb.add_format(dict(font_name="Arial", font_size=10, valign="vcenter", **opts))

    hd = fmt(bold=True, font_color="#151515", bottom=1, bottom_color="#" + accent)
    hint = fmt(font_color="#505050", text_wrap=True)
    header = fmt(bold=True, text_wrap=True, bottom=1, top=1, align="left")
    styles = {}
    for out in (0, 1):
        for typ in ("@", "0.00%", "#,##0.00", "General"):
            styles[out, typ] = fmt(
                num_format=typ,
                font_color="#202020" if out else "#245F92",
                bottom=1,
                bottom_color="#DBDBDB",
                text_wrap=True,
            )
    for name, cols, desc in tabs:
        sh = wb.add_worksheet(name)
        labels = cols.split()
        rows = data.get(name, [])
        end = len(labels) - 1
        sh.hide_gridlines(2)
        sh.set_landscape()
        sh.set_paper(8 if end >= 12 else 9)
        sh.fit_to_pages(1, 1)
        sh.repeat_rows(0, 4)
        sh.freeze_panes(5, 2)
        sh.set_margins(0.3, 0.3, 0.4, 0.5)
        sh.set_footer("&L" + title + "&R&P / &N")
        sh.set_row(0, 32)
        sh.merge_range(0, 0, 0, end, code + "   /   " + title + "      " + name, hd)
        sh.set_row(1, 30)
        sh.merge_range(1, 0, 1, end, desc, hint)
        sh.set_row(2, 23)
        sh.merge_range(
            2,
            0,
            2,
            end,
            ("虚构示例　" if meta["示例"] else "")
            + "　　".join(k + "　" + meta[k] for k in ("项目", "编号", "版本", "日期"))
            if meta
            else "项目　                      站点　                      版本　                      记录人　                      日期",
            hint,
        )
        sh.set_row(3, 20)
        sh.merge_range(
            3,
            0,
            3,
            end,
            "蓝字为输入项，黑字为计算结果。当前表含 20 个记录行。超出时按批次另存，关联记录和汇总按批核对。",
            hint,
        )
        sh.set_row(4, 32)
        sh.write_row(4, 0, labels, header)
        for k, label in enumerate(labels):
            col = chr(65 + k)
            sh.set_column(k, k, 14 if end >= 12 else 17)
            if label in ENUMS:
                sh.data_validation(5, k, LAST - 1, k, {"validate": "list", "source": ENUMS[label]})
            nums = NUMBERS.get(name, "")
            if name in CALCS:
                a, b = CALCS[name][0].split(":")
                if a <= col <= b:
                    nums += col
            if col in nums:
                limits = {
                    "validate": "decimal"
                    if label in RATES or label.endswith("W") or label == "未税单价"
                    else "integer",
                    "criteria": ">=",
                    "value": 0,
                }
                if label in RATES:
                    limits.update(criteria="between", minimum=0, maximum=1)
                sh.data_validation(5, k, LAST - 1, k, limits)
            for n in range(6, LAST + 1):
                sh.set_row(n - 1, 26)
                eq = formula(name, col, n)
                typ = (
                    "0.00%"
                    if label in RATES
                    else "#,##0.00"
                    if label in ("未税单价", "未税金额", "税额", "含税金额")
                    else "General"
                    if eq or col in nums
                    else "@"
                )
                style = styles[int(bool(eq)), typ]
                value = rows[n - 6].get(label) if n - 6 < len(rows) else None
                if eq:
                    sh.write_formula(n - 1, k, eq, style, "")
                elif value is None:
                    sh.write_blank(n - 1, k, None, style)
                else:
                    if col in nums:
                        require(
                            type(value) in (int, float) and value >= 0 and (label not in RATES or value <= 1),
                            name + " 数值超出范围",
                        )
                        if label not in RATES and not label.endswith("W") and label != "未税单价":
                            require(value == int(value), name + " 需要非负整数")
                    sh.write(n - 1, k, value, style)
        if name == "报价明细":
            sh.write(LAST, 0, "合计", hd)
            for col in "HIJ":
                sh.write_formula(col + "26", f"=SUM({col}6:{col}25)", styles[1, "#,##0.00"], "" if rows else 0)
        if name in CSV:
            dest = folder / (CSV[name][0] + ".csv")
            with dest.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream)
                csv_header = CSV[name][1].split(",")
                writer.writerow(csv_header)
                for row in rows:
                    writer.writerow(row.get(label, "") for label in labels[: len(csv_header)])
    wb.close()
    book = xl.load_workbook(path)
    require(book.sheetnames == [t[0] for t in tabs] and not book._external_links, "工作表不匹配")
    for ws, (name, cols, _) in zip(book, tabs):
        require([cell.value for cell in ws[5]] == cols.split() and ws.max_row >= LAST, "表头或行数错误")
        for row in ws.iter_rows(min_row=6, max_row=LAST):
            for c in row:
                eq = formula(name, c.column_letter, c.row)
                rows = data.get(name, [])
                v = rows[c.row - 6].get(cols.split()[c.column - 1]) if c.row - 6 < len(rows) else None
                require(c.value == (eq if eq else v) and (eq or c.data_type not in ("f", "e")), "公式或输入区错误")
    book.close()
    return path
