# 华为 NIP／ASG 内容安全

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

审查 NIP／IPS 与 ASG 的部署、策略偏差、误报、检查范围和日志要求。

## 如何使用

首次使用本地脚本前，在本技能目录运行 `python3 scripts/check_env.py`（Windows 可用 `py -3`）。可加 `--format json`。预检只核对 Python 3.10+ 和随包脚本的可读性、语法，不读取客户资料。

在支持 Agent Skills 的客户端点名 `huawei-nip-asg-content-security` 并说明本次要核对的范围。可以单独安装，也可通过 `huawei-security-stack` 选择它。离线脚本需要 Python 3.10+ 标准库，官方资料查询按实际任务与权限进行。

准备 经过确认的链路与部署模式、IPS 策略和动作、ASG 应用规则、TLS 检查豁免依据和日志要求。

```sh
python3 scripts/dpi_policy_helper.py --spec content-security.json --json
```

需要给同事交接时，用[复核记录表](assets/review-record.md)标出来源、结果和待确认项。

## 使用案例

```text
用 huawei-nip-asg-content-security 审一份 IPS 策略和 TLS 检查的脱敏方案。财务应用已有批准的豁免，医疗应用记录缺少审批依据，请列出要核验的事项。
```

交付受影响业务、用途、规则及待补依据，由负责人确认实际策略变更。
