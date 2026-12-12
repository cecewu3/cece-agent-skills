# 华为安全官方核参

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

核对安全产品规格、特征库、许可、公告、推荐版本和生命周期，整理带出处的核验报告。

## 如何使用

首次使用本地脚本前，在本技能目录运行 `python3 scripts/check_env.py`（Windows 可用 `py -3`）。可加 `--format json`。预检只核对 Python 3.10+ 和随包脚本的可读性、语法，不读取客户资料。

在支持 Agent Skills 的客户端点名 `huawei-security-advisor` 并说明本次要核对的范围。可以单独安装，也可通过 `huawei-security-stack` 选择它。离线脚本需要 Python 3.10+ 标准库，官方资料查询按实际任务与权限进行。

准备产品线、型号、软件版本和待确认的问题。已有官方摘录时，提供查询日期、适用范围和来源链接。导出的报告会保留官方 HTTPS 地址的主机和路径，查询参数及锚点留在本地核对。

```sh
python3 scripts/format_sec_dossier.py --input findings.json --strict
```

需要给同事交接时，用[复核记录表](assets/review-record.md)标出来源、结果和待确认项。

## 使用案例

```text
用 huawei-security-advisor 核对一份脱敏防火墙规格摘录。它只写了整机吞吐，请列出启用 IPS 后仍待核实的吞吐条件、许可和版本。
```

交付只用有出处的规格，指出当前缺少测试条件，术语和数值沿用官方材料。可将型号和料号交给数通 BOQ 审查。
