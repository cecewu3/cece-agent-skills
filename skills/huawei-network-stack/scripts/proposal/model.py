from pathlib import Path
import re, json, hashlib, datetime
from budget import read, compute, require, money, write
import tempfile, shutil


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as inp:
        for block in iter(lambda: inp.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


SAMPLE = Path(__file__).resolve().parents[2] / "assets" / "proposal" / "project"


def starter(folder):
    require(not folder.exists() and not folder.is_symlink(), "项目副本必须使用新目录")
    require(not folder.resolve().is_relative_to(SAMPLE.parents[2]), "项目副本应保存在技能目录外")
    folder.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        src = Path(tmp) / "input"
        src.mkdir()
        shutil.copyfile(SAMPLE / "项目.json", src / "项目.json")
        values = json.loads((SAMPLE / "示例数量与单价.json").read_text(encoding="utf-8"))
        values["prices"] = [money(n) for n in values["prices"]]
        write(dict(compute(values), demo=True), src / "设备清单.xlsx")
        src.rename(folder)


def init(folder, profile=None):
    if folder.resolve() == SAMPLE:
        with tempfile.TemporaryDirectory() as tmp:
            example = Path(tmp) / "sample"
            starter(example)
            return init(example, profile)
    p = json.loads((folder / "项目.json").read_text(encoding="utf-8-sig"))
    p.pop("_profile", None)
    p["_withheld"] = []
    if profile is not None:
        p["_profile"] = profile
        p["章节"]["投资"] = False
        if profile["mode"] == "技术交流":
            p["章节"]["实施"] = False
        if not profile["originals"]:
            p["_withheld"] = [k for k, v in p["附件"].items() if v]
            p["附件"] = {"LLD": "", "无线成果": ""}
    opt = p["章节"]
    require(
        set(opt) == {"无线", "安全", "投资", "实施"}
        and all(type(a) is bool for a in list(opt.values()) + [p["示例"], p["使用自备图纸"]]),
        "章节及开关须为 JSON 布尔值",
    )
    for k in [
        "项目",
        "客户",
        "编制",
        "复核",
        "版本",
        "园区",
        "楼栋",
        "分发",
        "编号",
        "日期",
        "试点",
        "建设边界",
        "修订说明",
        "本次决策",
        "现网说明",
        "推荐路径",
        "客户配合",
        "运行维护",
    ] + (["价格依据", "费用边界"] if opt["投资"] else []):
        require(isinstance(p[k], str) and p[k].strip(), k + " 不能为空")
    datetime.date.fromisoformat(p["日期"])
    if not p["示例"]:
        raw = json.dumps({k: v for k, v in p.items() if k != "_profile"}, ensure_ascii=False)
        require(
            not any(
                w in raw for w in ["示例科技园", "示例网络工程项目组", "虚构", "NET-A-001", "演示单价", "〔", "〕"]
            ),
            "真实项目中仍有示例或占位内容",
        )
    b = compute(read(folder / "设备清单.xlsx", opt["无线"], opt["投资"]))
    b["demo"] = p["示例"]
    require(min(t[3] for t in b["zones"]) >= 1 and b["N"] >= 1, "此模型适合有线园区接入")
    metrics = p["技术指标"]
    win = metrics["窗口分钟"]
    require(
        isinstance(win, list) and len(win) == 4 and all(type(q) == int and q > 0 for q in win),
        "窗口须包含四段正整数分钟",
    )
    for k in ["会议并发", "办公并发", "会议下行", "办公下行", "上联速率", "恢复秒", "观察秒", "实施周"]:
        require(type(metrics[k]) == int and metrics[k] > 0, "请提供正整数指标 " + k)
    codes = {
        "摘要": "建设建议与项目收益",
        "依据": "设计依据与建设范围",
        "拓扑": "现网与目标架构",
        "选型": "技术路线与设备选型",
        "接入": "接入容量与可靠性",
        "无线": "无线覆盖与业务容量",
        "安全": "安全分区与运行维护",
        "投资": "设备清单与投资估算",
        "实施": "实施计划与风险控制",
    }
    codes = {k: v for k, v in codes.items() if opt.get(k, True)}
    require(len(p["补充章节"]) <= 4, "最多插入四个专题")
    for i, item in enumerate(p["补充章节"]):
        require(
            isinstance(item["标题"], str) and 1 <= len(item["标题"]) <= 16 and item["标题"] not in codes.values(),
            "专题标题须简短且不重复",
        )
        require(
            item["说明"] and item["小节"] and all(len(r) == 2 and all(r) for r in item["小节"]),
            "专题须包含说明和小节",
        )
        codes["专题" + str(i)] = item["标题"]
    codes.update(验收="验收方法与判定标准", 交付="交付清单与评审确认")
    require(len(set(codes.values())) == len(codes), "章节名称不可重复")
    no = {k: i for i, k in enumerate(codes, 1)}
    req = []
    for row in p["收益与验收"]:
        require(len(row) == 9 and all(isinstance(v, str) and v.strip() for v in row), "验收行须有九个非空字段")
        require(row[1] in ["接入", "安全", "无线"], "需求归属须为接入、安全或无线")
        if row[1] not in codes:
            continue
        require(re.fullmatch(r"R[0-9]{2,4}", row[0]), "请使用 R 加数字的需求编号")
        vs = dict(有线=b["N"], **metrics)
        req.append([re.sub(r"\{([^{}]+)\}", lambda m: str(vs[m[1]]), v) for v in row])
    require(
        len({r[0] for r in req}) == len(req) and {r[1] for r in req} == {"接入", "安全", "无线"} & codes.keys(),
        "需求编号重复或启用模块缺少验收目标",
    )
    require(
        {"N1", "S1"} <= {r[0] for r in p["设计依据"]} and all(len(r) == 4 and all(r) for r in p["设计依据"]),
        "设计依据需包含 N1、S1 及版本定位",
    )
    files = {}
    for k in ["LLD"] + (["无线成果"] if opt["无线"] else []):
        fn = p["附件"][k]
        if not fn:
            continue
        f = folder / "附件" / fn
        require(
            f.name == fn
            and f.is_file()
            and not f.is_symlink()
            and f.resolve().parent == folder.resolve() / "附件",
            "缺少附件或路径不正确 " + fn,
        )
        require(
            f.suffix.lower() in [".pdf", ".xlsx", ".xls", ".docx", ".zip", ".png", ".jpg", ".pptx"],
            "不支持的附件类型",
        )
        require(f not in files.values(), "请分别指定两份附件")
        files[k] = f
    return p, b, codes, no, req, files
