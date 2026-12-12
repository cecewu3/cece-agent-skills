"""Standalone, offline preflight. Never load the business script or open project data."""

import argparse
import ast
import json
from pathlib import Path
import sys


TOOL = "nac_config_auditor.py"


def main():
    parser = argparse.ArgumentParser(description="检查本机 Python 和随包安全工具，不访问网络。")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()
    checks = []
    if sys.version_info < (3, 10):
        checks.append(("FAIL", "Python", "请使用 Python 3.10+，也可先按材料人工复核。"))
    else:
        checks.append(("PASS", "Python", sys.version.split()[0]))
        try:
            ast.parse(Path(__file__).with_name(TOOL).read_bytes())
        except (OSError, SyntaxError, ValueError):
            checks.append(("FAIL", TOOL, "缺少脚本或无法解析，请重新解压已审核的完整技能包。"))
        else:
            checks.append(("PASS", TOOL, "随包脚本可读，语法检查通过。"))
    blocked = any(row[0] == "FAIL" for row in checks)
    result = "BLOCKED" if blocked else "READY"
    if args.format == "json":
        print(json.dumps({"status": result, "checks": [
            {"status": state, "item": key, "detail": note} for state, key, note in checks
        ]}, ensure_ascii=False))
    else:
        for state, key, note in checks:
            print(f"[{state}] {key}  {note}")
        print(result)
    return int(blocked)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
