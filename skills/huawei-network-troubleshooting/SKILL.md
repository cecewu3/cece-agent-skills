---
name: huawei-network-troubleshooting
description: "使用已提供的华为设备诊断日志离线定位资源、光链路、路由和高可用异常，产出带证据位置的故障分析。Analyze offline Huawei diagnostic logs for resource, physical, routing and HA issues, then prepare a scoped RCA."
compatibility: "Manual review in chat or offline CLI with Python 3.8+ and its standard library."
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-vrp-yunshan-diagnostics
license: MIT
---

# 华为网络日志排障 / Offline network troubleshooting

[使用指南](README.md) · [来源与改编说明](UPSTREAM.md)

## 1. 确定时间窗与材料

询问故障影响、发生时间、设备类型和当时是否有变更。先阅读已有日志、告警或脱敏片段，再列最小补充需求。用户可查看[采集项参考](references/diag-collection-commands.md)来定位已有输出。使用本地文件开展诊断，在普通聊天中手工检查脱敏片段。

## 2. 离线解析

在技能目录运行下列命令，可将文件名替换为本地日志。标准库即可处理 .txt、.log、.cfg、.diag、gzip 和 ZIP 内的文本日志，可选预检使用 `python scripts/check_env.py --diag sample.log`。

```text
python scripts/parse_diag.py sample.log --cpu-warn 70 --mem-warn 80 --top 20 --json
```

解析 CPU 和内存峰值、接口错误、收光功率、风扇/电源、重启信号、部分已知厂商告警及其出现时间。输出只保留匿名采集编号、行号、受控事件码、物理端口编号、读数和计数。未采集的峰值用空值表示。未收录的事件码汇总至 `UNLISTED`，用本地行号供人工查阅。多个输入按路径排序，ZIP 按成员顺序编号。限制为每批 128 个文本输入、总解压文本 64 MiB、20 万行、单行 32 KiB；超限时按设备或时间窗分批。退出码 0 表示完成解析。显式指定 `-o` 时创建新文件。

## 3. 建立和检验假设

参考[六类故障的排查路径](references/fault-isolation-playbooks.md)归类现象。将 CPU 或光功率异常对照设备、模块和业务基线；比较两个时点的计数才能推断是否仍在增长。同一时间出现的事件可作为核查线索。把事件本身、推断、其他解释和可区分它们的下一个证据分开写。需要核对厂商告警释义时可在本地手册检索公开告警码。

## 4. 交付事件报告

使用 [RCA 模板](assets/rca-report-template.md)整理影响范围、时间线、观察结果、待验证假设和可回退的处置建议。标明实际取得的证据、缺项和假设的验证条件。报告只放代号、行号、汇总与必要指标。若需交给其他人员，由负责人决定范围、接收者和去标识方式，序列号、拓扑、原始诊断包或凭据留在授权环境。本技能的产出为离线分析和建议。

## References, Scripts & Assets

- [scripts/check_env.py](scripts/check_env.py) — Zero-dependency Python pre-flight & diagnostic file readability checker.
- [scripts/parse_diag.py](scripts/parse_diag.py) — Zero-dependency streaming parser for `display diagnostic-information` / `logbuffer` / `trapbuffer` / `.zip` / `.gz` captures.
- [references/fault-isolation-playbooks.md](references/fault-isolation-playbooks.md) — L1→L7 troubleshooting decision trees across 6 high-frequency Huawei enterprise fault domains.
- [references/diag-collection-commands.md](references/diag-collection-commands.md) — Non-disruptive diagnostic command packs by fault category & Info-Finder linkage.
- [assets/rca-report-template.md](assets/rca-report-template.md) — Customer-ready《现网故障根因分析与处置报告 (RCA)》template.
