# 华为 HiSec 威胁运营

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

对已有 HiSec、NDR、FireHunter 和乾坤告警导出做离线归并、优先级和处置候选复核。

## 如何使用

首次使用本地脚本前，在本技能目录运行 `python3 scripts/check_env.py`（Windows 可用 `py -3`）。可加 `--format json`。预检只核对 Python 3.10+ 和随包脚本的可读性、语法，不读取客户资料。

在支持 Agent Skills 的客户端点名 `huawei-hisec-threat-ops` 并说明本次要核对的范围。可以单独安装，也可通过 `huawei-security-stack` 选择它。离线脚本需要 Python 3.10+ 标准库，官方资料查询按实际任务与权限进行。

准备 明确选中的脱敏日志或告警导出、时区与观察窗、设备代号、已阻断动作和关键资产范围。每文件解码后最多 2 MiB。

```sh
python3 scripts/secops_log_triage.py alerts.json --json
```

需要给同事交接时，用[复核记录表](assets/review-record.md)标出来源、结果和待确认项。

## 使用案例

```text
用 huawei-hisec-threat-ops 汇总三条脱敏告警，一条已阻断、两条只有告警。请区分重复事件、要补的时间窗及应由谁复核。
```

聚合结果带观察范围和证据，给出候选调查项和回填复验方法。
