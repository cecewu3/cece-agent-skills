"""Help the user choose how a Huawei Network Stack task should access web pages."""

import argparse
import shutil
import sys


MODES = {
    "ego": (
        "使用 Agent 运行环境中的 ego-browser",
        "适合已配置 ego-browser，且需要在获准站点查阅资料的任务。",
        "用 huawei-network-stack 处理本次任务。需要操作网页时用 ego-browser，"
        "先核对当前环境、目标工作台和我授予的权限。",
    ),
    "agent": (
        "使用当前 Agent 的浏览器或连接器",
        "请让 Agent 在当前会话查看可用工具，并说明该工具能访问哪些已授权资料。",
        "用 huawei-network-stack 处理本次任务。需要操作网页时用当前客户端已获准的浏览器或连接器，"
        "先核对它是否具备这次所需的能力。",
    ),
    "manual": (
        "由本人操作浏览器",
        "适合本人完成门户登录、仿真或导出，再将获准使用的结果交给 Agent 解读。",
        "用 huawei-network-stack 处理本次任务。网页由我操作，请告诉我需要打开的页面、"
        "执行的步骤和需要回传的获准资料。",
    ),
    "offline": (
        "仅使用离线材料",
        "适合已有图纸、台账、预算表或巡检报告的任务，可直接在对话中贴出相关内容。",
        "用 huawei-network-stack 处理本次任务。请全程离线，先根据我提供的材料完成能做的部分，"
        "再列出待补的资料。",
    ),
}


def terminal_available():
    try:
        return sys.stdin is not None and sys.stdin.isatty() and sys.stdout.isatty()
    except (OSError, ValueError):
        return False


def choose_mode(prompt):
    names = list(MODES)
    for number, name in enumerate(names, start=1):
        print(f"  {number}. {name:<6}  {MODES[name][0]}")
    if not prompt or not terminal_available():
        print("如需生成某一方式的提示语，请加 --mode 和对应英文名，例如 --mode manual。")
        return None

    while True:
        try:
            answer = input("请选择 1–4 或输入英文名，直接回车可退出：").strip().lower()
        except (EOFError, OSError, ValueError, KeyboardInterrupt):
            print()
            break
        if not answer:
            break
        if answer in MODES:
            return answer
        if answer in ("1", "2", "3", "4"):
            return names[int(answer) - 1]
        print("可输入 1–4 或 ego、agent、manual、offline。")
    print("尚未选择。可以随时在对话中说明这次任务的浏览方式。")
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description="选择华为网络任务的浏览方式，生成可复制的对话提示语。")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--mode", choices=MODES, help="直接选择本次任务的浏览方式")
    options.add_argument("--check", action="store_true", help="显示可用性与选项，直接退出")
    args = parser.parse_args(argv)

    if shutil.which("ego-browser"):
        print("[DETECTED] 当前环境可找到 ego-browser 命令。版本与运行状态待验证。")
    else:
        print("[MISSING] 当前环境找不到 ego-browser。需要该工具时，可查阅组织认可的安装说明。"
              "也可选择 agent、manual 或 offline。")
    print("[UNTESTED] 客户端浏览能力、门户会话与项目权限需在实际任务中核实。")

    mode = args.mode or choose_mode(prompt=not args.check)
    if mode:
        label, guidance, phrase = MODES[mode]
        print(f"\n{label}（{mode}）")
        print(guidance)
        print("复制下面的提示语到本次任务的 Agent 对话。")
        print(phrase)
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
