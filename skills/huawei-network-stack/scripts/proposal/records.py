"""Merge approved expert records before rendering. Do not interpret inputs as commands or file paths."""

import json
import math
import re
from datetime import date

from budget import require
from registers import BOOKS, ENUMS, LAST, formula
from library import CATALOG

META = "项目 编号 版本 日期 客户 编制 复核 修订说明 分发".split()
TOKEN = re.compile(r"\{\{([^{}]+)\}\}")
PENDING = "待核"


def unique(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, "输入含重复字段，先合并同名项")
        result[k] = v
    return result


def scalar(value):
    require(
        (
            isinstance(value, str)
            and value.strip()
            and len(value) <= 1500
            and not re.search(r"[\x00-\x08\x0b-\x1f]", value)
        )
        or (type(value) in (int, float) and math.isfinite(value)),
        "只接受非空短文本或有限数值",
    )
    return value


def expand(value, facts):
    if isinstance(value, list):
        return [expand(v, facts) for v in value]
    if isinstance(value, dict):
        return {k: expand(v, facts) for k, v in value.items()}
    scalar(value)
    if not isinstance(value, str):
        return value

    def resolve(m):
        require(m[1] in facts, "记录引用了未定义的共享字段")
        return facts[m[1]]

    match = TOKEN.fullmatch(value)
    return resolve(match) if match else TOKEN.sub(lambda m: str(resolve(m)), value)


def matrix(rows, cols, label):
    require(
        isinstance(rows, list) and rows and all(isinstance(row, list) and len(row) == cols for row in rows),
        f"{label} 每行需要 {cols} 列",
    )
    return [[str(scalar(v)) for v in row] for row in rows]


def review(code, item):
    spec = CATALOG[code]
    require(
        isinstance(item, dict) and item.keys() <= set("依据 范围 核对 概述 排除 影响 明细 待办 意见".split()),
        code + " 文档字段不匹配",
    )
    for k in ("排除", "影响", "意见", "概述"):
        require(isinstance(item.setdefault(k, PENDING), str), code + " 需要文字说明")
    item["依据"] = matrix(item.get("依据"), 3, code + " 依据")
    refs = {row[0] for row in item["依据"]}
    require(len(refs) == len(item["依据"]), code + " 依据编号重复")
    item["明细"] = matrix(item.get("明细"), 5, code + " 明细")
    item["待办"] = matrix(item.get("待办", [[PENDING, "复核材料和记录", PENDING, PENDING]]), 4, code + " 待办")
    scope = item.setdefault("范围", {})
    results = item.setdefault("核对", {})
    require(isinstance(scope, dict) and scope.keys() <= spec["scope"].keys(), code + " 适用条件名称不匹配")
    require(isinstance(results, dict) and results.keys() <= spec["checks"].keys(), code + " 核对项名称不匹配")
    for row in scope.values():
        require(
            isinstance(row, list) and len(row) == 2 and isinstance(row[0], str) and row[1] in refs,
            code + " 范围缺少对应依据",
        )
    require(all(isinstance(v, str) for v in results.values()), code + " 核对结果须为文字")
    return item


def sheets(code, payload, meta):
    tabs = {name: cols.split() for name, cols, _ in BOOKS[code][1]}
    require(isinstance(payload, dict) and payload and payload.keys() <= tabs.keys(), code + " 工作表名称不匹配")
    for name, rows in payload.items():
        require(
            isinstance(rows, list) and 0 < len(rows) <= LAST - 5, name + " 需要 1 至 20 行，超出时须按批次复核"
        )
        for row in rows:
            require(isinstance(row, dict) and row and set(row) <= set(tabs[name]), name + " 列名不匹配")
            if "项目" in tabs[name]:
                require(row.setdefault("项目", meta["项目"]) == meta["项目"], name + " 项目不一致")
            if name == "需求与验收":
                status = row.setdefault("状态", "PENDING")
                if status in ("PASS", "FAIL"):
                    require(
                        all(
                            str(row.get(k, "")).strip() not in ("", "待核", "待验证", "PENDING")
                            for k in ("验收方法", "通过门槛", "实测结果", "结果证据")
                        ),
                        "验收判定缺少条件、实测或证据",
                    )
            for field, value in row.items():
                col = chr(65 + tabs[name].index(field))
                require(formula(name, col, 6) is None, name + " 不能覆盖公式列")
                require(
                    not isinstance(value, str)
                    or not value.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")),
                    name + " 输入含公式前缀，负数请用数值",
                )
                require(field not in ENUMS or value in ENUMS[field], name + " 状态值不合法")
                scalar(value)


def consistency(books, docs, facts, campus):
    rows = books.get("W01", {}).get("需求与验收", [])
    ids = {r.get("需求编号") for r in rows}
    require(None not in ids and len(ids) == len(rows), "需求编号缺失或重复")
    if campus:
        approved = {r[0] for r in campus[4]}
        require(ids <= approved, "验收需求与园区方案不一致")
        ids = approved
    if ids:
        for code in ("A01", "C02"):
            for row in docs.get(code, {}).get("明细", []):
                require(row[0].split("/")[0].strip() in ids, code + " 引用了未知需求编号")
        for book, tab in (("W06", "安装与竣工"), ("W01", "验收用例")):
            for row in books.get(book, {}).get(tab, []):
                require(row.get("需求编号") in ids, tab + " 缺少有效需求编号")
    points = books.get("W03", {}).get("AP点位", [])
    if points:
        keys = [tuple(r.get(k) for k in ("站点", "楼栋", "楼层", "AP编号")) for r in points]
        require(all(None not in key for key in keys) and len(keys) == len(set(keys)), "AP 点位标识缺失或重复")
        require(facts.get("AP数", len(points)) == len(points), "AP 点位总数与共享数量不一致")
        if campus:
            require(
                all(key[:2] == (campus[0]["园区"], campus[0]["楼栋"]) for key in keys), "AP 点位与园区范围不一致"
            )
        budgets = books["W03"].get("交换机预算", [])
        if budgets:

            def device(r):
                return tuple(r.get(k) for k in ("站点", "楼栋", "交换机"))

            switches = {device(r) for r in budgets}
            require(
                len(switches) == len(budgets) and all(None not in k for k in switches), "交换机预算标识缺失或重复"
            )
            require(all(device(r) in switches for r in points), "有 AP 未匹配交换机预算")


def load(paths, campus=None):
    meta = {}
    facts = {}
    docs = {}
    books = {}
    if campus:
        p, b = campus[:2]
        meta = {k: p[k] for k in META + ["示例"]}
        facts.update(AP数=b["A"], 接入交换机数=b["S"], 有线点位数=b["N"])
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        require(
            isinstance(data, dict) and data.keys() <= set(("项目", "共享", "文档", "台账")), "专家记录格式不匹配"
        )
        info = data.get("项目")
        require(
            isinstance(info, dict) and info.keys() <= set(META + ["示例"]) and all(k in info for k in META[:4]),
            "需要项目、编号、版本和日期",
        )
        for k, v in info.items():
            if k == "示例":
                require(type(v) == bool, "示例标记须为布尔值")
            else:
                require(isinstance(scalar(v), str), k + " 应为文本")
            require(meta.setdefault(k, v) == v, "跨文档项目字段不一致 " + k)
        date.fromisoformat(info["日期"])
        for k, v in data.get("共享", {}).items():
            require(k not in META and facts.setdefault(k, scalar(v)) == v, "跨文档共享值冲突 " + k)
        for target, label, options in ((docs, "文档", CATALOG), (books, "台账", BOOKS)):
            values = data.get(label, {})
            require(
                isinstance(values, dict) and values.keys() <= options.keys() and "A05" not in values,
                "未知编号或 A05 未用项目输入",
            )
            require(not values.keys() & target.keys(), "同一文档或台账应由主会话汇总一次")
            target.update(values)
    require(docs or books, "未提供文档或台账内容")
    for k in META:
        meta.setdefault(k, PENDING)
    meta.setdefault("示例", False)
    facts.update({k: meta[k] for k in META})
    docs = expand(docs, facts)
    books = expand(books, facts)
    for k, v in docs.items():
        review(k, v)
    for k, v in books.items():
        sheets(k, v, meta)
    consistency(books, docs, facts, campus)
    return meta, docs, books
