import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import openpyxl as xl, fitz
import tempfile, graphs

from model import starter
import build, checks

root = None


def project(name):
    base = root / name
    src = base / "input"
    dest = base / "result"
    starter(src)
    jf = src / "项目.json"
    cfg = json.loads(jf.read_text(encoding="utf-8-sig"))
    xls = src / "设备清单.xlsx"

    def put(s, cell, v):
        wb = xl.load_workbook(xls)
        wb[s][cell] = v
        wb.save(xls)
        wb.close()

    if name in ["增加点位", "换税项"]:
        put("区域规划", "C6", 7)
    if name == "换税项":
        put("设备清单", "B3", "未税")
        put("设备清单", "E8", 1688.88)
        put("区域规划", "H20", 2)
    if name == "删减章节":
        for k in cfg["章节"]:
            cfg["章节"][k] = False
    if name == "新增专题":
        cfg["章节"]["安全"] = False
        cfg["补充章节"] = [
            {
                "标题": "机房供电与配线",
                "说明": "现场复测供电余量并核对已有线缆。",
                "小节": [["配电条件", "以客户机房核实记录为准。"], ["布线要求", "按区域确认路径与长度。"]],
            }
        ]
    if name == "原样附件":
        cfg["附件"] = {"LLD": "LLD-test.pdf", "无线成果": "WLAN-test.pdf"}
        (src / "附件").mkdir()
        for x in cfg["附件"].values():
            g = fitz.open()
            g.new_page().insert_text((40, 84), "Required fixture only, not a Huawei export.")
            g.save(src / "附件" / x)
            g.close()
        cfg["使用自备图纸"] = True
        (src / "图纸").mkdir()
        graphs.generate(src / "图纸", True)
    fail = {
        "容量不足": "预留后需",
        "附件缺失": "缺少附件",
        "重复编号": "需求编号",
        "无效税项": "税务口径",
        "许可多扣": "复用许可",
        "残留示例": "示例",
        "缺少依据": "依据",
        "错误单价": "单价",
        "公式输入": "录入区",
        "拓扑缺图": "配套",
        "未填字段": "未填写字段",
    }
    if name == "容量不足":
        put("区域规划", "B6", 102)
    if name == "附件缺失":
        cfg["附件"]["LLD"] = "absent.pdf"
    if name == "重复编号":
        cfg["收益与验收"][1][0] = "R01"
    if name == "无效税项":
        put("设备清单", "B3", "不确定")
    if name == "许可多扣":
        put("区域规划", "H20", 19)
    if name == "残留示例":
        cfg["示例"] = False
    if name == "缺少依据":
        cfg["设计依据"].pop(0)
    if name == "错误单价":
        put("设备清单", "E7", -4.55)
    if name == "公式输入":
        put("设备清单", "E7", "=2+2")
    if name == "拓扑缺图":
        cfg["使用自备图纸"] = True
    if name == "未填字段":
        cfg["本次决策"] = "〔待确认〕"
    jf.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    try:
        build.run(src, dest)
    except Exception as e:
        assert name in fail and fail[name] in str(e) and not dest.exists(), (name, repr(e))
        print("BLOCK OK", name, flush=True)
        return
    assert name not in fail, name
    doc = fitz.open(dest / "网络建设技术方案书.pdf")
    text = "".join(checks.squash(p.get_text()) for p in doc)
    wb = xl.load_workbook(dest / "设备清单.xlsx", data_only=True)
    if name == "增加点位":
        assert (
            wb["设备清单"]["F13"].value == 154030
            and "154,030.00" in text
            and "19台AP" in text
            and "15.40万元" in text
        )
        assert wb["区域规划"]["H6"].value == 150
    if name == "换税项":
        assert "未税估算" in text and "含税" not in text
        assert abs(wb["设备清单"]["F13"].value - (152140 - 29700 - 4320 + 19 * 1688.88 + 17 * 240)) < 0.01
    if name == "删减章节":
        assert len(doc) == 9 and not any(
            t in text
            for t in [
                "无线",
                "安全分区",
                "价格",
                "投资估算",
                "AP",
                "R02",
                "R03",
                "R05",
                "D03",
                "D05",
                "会议体验",
                "控制器",
            ]
        )
        assert "第6章验收" in text and wb["设备清单"].max_column == 4
    if name == "新增专题":
        assert "第9章机房供电与配线" in text and "R03" not in text
    if name == "原样附件":
        assert "待导出" not in text and "待勘测与仿真" not in text
    print("OK", name, len(doc), "pages", flush=True)
    wb.close()
    doc.close()


cases = [
    "增加点位",
    "换税项",
    "删减章节",
    "新增专题",
    "原样附件",
    "容量不足",
    "附件缺失",
    "重复编号",
    "无效税项",
    "许可多扣",
    "残留示例",
    "缺少依据",
    "错误单价",
    "公式输入",
    "拓扑缺图",
    "未填字段",
]
if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("测试不可在 -O 模式执行")
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(project, cases))
    print("通过", len(cases), "项变体与异常测试")
