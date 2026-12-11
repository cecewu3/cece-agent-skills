"""Verify portable template inputs and the optional, locally installed document renderer."""

import ast
import json
from importlib.util import find_spec
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/huawei-network-stack"
ASSETS = SKILL / "assets/proposal"
CODE = SKILL / "scripts/proposal"


def literal(file, name):
    tree = ast.parse((CODE / file).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == name:
            return ast.literal_eval(node.value)
    raise AssertionError(name)


class DeliveryControls(unittest.TestCase):
    def test_templates_have_existing_experts_and_usable_profiles(self):
        docs = json.loads((ASSETS / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(len(docs), 42)
        self.assertEqual(set(literal("library.py", "GRIDS")), set(docs) - {"A05"})
        books = literal("registers.py", "BOOKS")
        self.assertEqual(len(books), 12)
        guide = (SKILL / "references/proposal-catalog.md").read_text(encoding="utf-8")
        for key, item in docs.items():
            self.assertTrue((ROOT / "skills" / item["skill"] / "SKILL.md").is_file())
            self.assertIn(key + " " + item["title"], guide)
            if key != "A05":
                self.assertEqual(len(item["columns"]), 5)
                self.assertEqual(len(item["checks"]), 4)
        for key, (title, _) in books.items():
            self.assertIn(key + " " + title, guide)
        presets = json.loads((ASSETS / "profiles.json").read_text(encoding="utf-8"))
        self.assertEqual(set(presets["场景"]), {"投标", "建设实施", "技术交流"})
        for entry in presets["场景"].values():
            for scope in ("数通", "安全"):
                self.assertTrue(set(entry[scope]) <= set(docs) | set(books))
                self.assertNotIn("W12", entry[scope])
        self.assertFalse(any(json.loads((ASSETS / "交付设置示例.json").read_text(encoding="utf-8")).values()))

    @unittest.skipUnless(
        all(find_spec(x) for x in ("docx", "fitz", "openpyxl", "xlsxwriter")), "optional renderer"
    )
    def test_fail_closed_and_keep_hand_off_columns(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            destination = root / "artifacts"

            def run(*args):
                return subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        "-X",
                        "utf8",
                        str(CODE / "delivery.py"),
                        "--out",
                        str(destination),
                        *args,
                    ],
                    cwd=root,
                    capture_output=True,
                    encoding="utf-8",
                    timeout=45,
                )

            config = root / "approval.json"
            config.write_text('{"允许使用品牌":true,"品牌色":"002266"}', encoding="utf-8")
            for args in (
                ("--pick", "W12"),
                ("--mode", "投标", "--config", str(config), "--pick", "W11"),
                ("--mode", "投标", "--project", str(root)),
                ("--pick", "../W03"),
            ):
                self.assertNotEqual(run(*args).returncode, 0)
                self.assertFalse(destination.exists())
            config.write_text('{"允许商务分册":true}', encoding="utf-8")
            result = run(
                "--config", str(config), "--mode", "投标", "--pick", "W01", "W03", "W06", "W07", "W11", "W12"
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(list((destination / "商务分册").glob("W12*.xlsx"))), 1)
            tech = destination / "技术分册"
            self.assertFalse(list(tech.glob("W12*")))
            for name, baseline in {
                "requirements-acceptance": "network-stack/assets/requirements-acceptance",
                "installation-as-built": "network-stack/assets/installation-as-built",
                "remediation-ledger": "network-inspection/assets/remediation-ledger",
                "ap-handoff": "wlan-planner/assets/ap-handoff-example",
                "poe-budget": "wlan-planner/assets/poe-budget-example",
            }.items():
                src = SKILL.parent / ("huawei-" + baseline + ".csv")
                self.assertEqual(
                    (destination / "可编辑源文件" / "W 配套台账" / (name + ".csv"))
                    .read_text(encoding="utf-8-sig")
                    .strip(),
                    src.read_text(encoding="utf-8-sig").splitlines()[0],
                )
            self.assertNotEqual(run("--pick", "W01").returncode, 0)

    def test_every_expert_routes_to_its_own_document(self):
        routes = json.loads((ASSETS / "experts.json").read_text(encoding="utf-8"))
        docs = json.loads((ASSETS / "catalog.json").read_text(encoding="utf-8"))
        experts = set()
        for stack in ("huawei", "huawei-security"):
            experts.update(json.loads((ROOT / "plugins" / stack / "stack.json").read_text(encoding="utf-8")))
        experts -= {"huawei-network-stack", "huawei-security-stack"}
        self.assertEqual(set(routes), experts)
        books = literal("registers.py", "BOOKS")
        for name, keys in routes.items():
            with self.subTest(expert=name):
                self.assertTrue(set(keys) <= docs.keys() | books.keys())
                self.assertIn(name, [docs[keys[0]]["skill"], *docs[keys[0]].get("also", [])])
                text = (SKILL.parent / name / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("--expert " + name, text)
                self.assertTrue(all(k in text for k in keys))

    @unittest.skipUnless(
        all(find_spec(x) for x in ("docx", "fitz", "openpyxl", "xlsxwriter")), "optional renderer"
    )
    def test_expert_records(self):
        # Isolate the standalone skill's imports from other packages discovered during the test suite.
        code = """
import csv,json,sys,copy
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import records,delivery,openpyxl
base=Path(sys.argv[2])
source=json.loads((delivery.ASSETS/'records-example.json').read_text(encoding='utf-8'))
source.pop('文档')
def store(name,obj):
    path=base/name
    path.write_text(json.dumps(obj),encoding='utf-8')
    return path
dest=base/'ok'
delivery.deliver(dest,'技术交流','酒店','联合',inputs=[store('data.json',source)])
ws=openpyxl.load_workbook(next(dest.rglob('*.xlsx')))['AP点位']
assert ws['D7'].value=='AP-02' and ws['G6'].value=='SW-01' and ws['H6'].value==30
assert 'AP-02' in next(dest.rglob('ap-handoff.csv')).read_text(encoding='utf-8-sig')
for case in ('点位重复','共享数量','覆盖公式','输入公式','跨版本','未核验','未知需求','未知引用','价格泄漏'):
    bad=copy.deepcopy(source)
    data=bad['台账']['W03']
    files=[]
    if case=='点位重复': data['AP点位'][1]['AP编号']='AP-01'
    if case=='共享数量':bad['共享']['AP数']=3
    if case=='覆盖公式':data['交换机预算'][0]['已用端口']=99
    if case=='输入公式':data['AP点位'][1]['型号']='=1+1'
    if case=='未知引用':data['AP点位'][1]['型号']='{{不存在}}'
    if case=='价格泄漏':data['AP点位'][0]['来源']='费用 2,010 元'
    if case=='跨版本':
        bad['项目']['版本']='V2.0'
        files.append(base/'data.json')
    if case in ('未核验','未知需求'):
        bad['台账']['W01']={'需求与验收':[{'需求编号':'R01','状态':'PASS' if case=='未核验' else 'PENDING'}]}
        if case=='未知需求':bad['台账']['W01']['验收用例']=[{'需求编号':'R02'}]
    files.append(store('case.json',bad))
    target=base/'invalid'
    try:delivery.deliver(target,'技术交流','酒店','联合',inputs=files)
    except ValueError: pass
    else:raise AssertionError(case)
    assert not target.exists()
"""
        with tempfile.TemporaryDirectory() as temp:
            result = subprocess.run(
                [sys.executable, "-B", "-X", "utf8", "-c", code, str(CODE), temp],
                capture_output=True,
                encoding="utf-8",
                timeout=45,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
