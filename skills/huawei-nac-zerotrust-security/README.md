# 华为 NAC 与零信任准入

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

核对 802.1X、MAB、Portal、RADIUS、业务随行、准入失败策略和零信任接入设计。

## 如何使用

在支持 Agent Skills 的客户端点名 `huawei-nac-zerotrust-security` 并说明本次要核对的范围。可以单独安装，也可通过 `huawei-security-stack` 选择它。离线脚本需要 Python 3.10+ 标准库，官方资料查询按实际任务与权限进行。

准备 脱敏交换机或 AC 配置、终端类别、认证方式、RADIUS 依赖、VLAN／UCL 与业务验证证据。

```sh
python3 scripts/nac_config_auditor.py campus-access.cfg
```

需要给同事交接时，用[复核记录表](assets/review-record.md)标出来源、结果和待确认项。

## 使用案例

```text
用 huawei-nac-zerotrust-security 复核一个合成访客 Wi‑Fi 方案。确认访客走独立 VLAN，RADIUS 不可用时的行为还没有验收记录。
```

分别汇总准入配置发现、网络路径和仍待测试的故障情境。
