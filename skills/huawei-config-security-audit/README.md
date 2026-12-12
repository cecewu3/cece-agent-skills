# 华为网络配置安全审计

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

在割接前或基线复核时，离线检查华为交换机、路由器、防火墙、AC 或 OLT 的已导出配置。输出包含规则编号、严重度、证据行号、修复建议和需要人工核实的例外。短配置只能回答片段内的问题，等保档位也需要结合组织控制和实际业务复核。

## 如何使用

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

向 Agent 提供获准处理的本地配置或去标识片段。普通聊天可按同一规则手工检查，有 Python 3.8+ 可在技能目录运行 `python scripts/audit_config.py sample.cfg --profile standard`。支持 UTF-8 的 .cfg、.txt、.conf、.log 或目录。可用 `--json` 或用 `-o` 指定新文件，`--emit-patch` 仅按需生成逐行注释的加固草案。Windows 可将 `python` 换成 `py -3`。

## 使用案例

```text
用 huawei-config-security-audit 复核下面这段合成配置，列出能定位的管理面风险与修复前要确认的事项。
sysname LAB
telnet server enable
#
```

报告应把明文管理服务定位到第 2 行，提出先验证替代管理通道的建议。片段中没有出现的全局设置应列为待核项。报告只包含匿名设备编号、行号和规则说明。
