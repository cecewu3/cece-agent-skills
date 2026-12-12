# 华为 USG NAT、选路与高可用

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

复核 Huawei USG 的 NAT、PBR、多出口路径、HRP 对称性和虚拟系统边界。

## 如何使用

首次使用本地脚本前，在本技能目录运行 `python3 scripts/check_env.py`（Windows 可用 `py -3`）。可加 `--format json`。预检只核对 Python 3.10+ 和随包脚本的可读性、语法，不读取客户资料。

在支持 Agent Skills 的客户端点名 `huawei-usg-nat-routing-ha` 并说明本次要核对的范围。可以单独安装，也可通过 `huawei-security-stack` 选择它。离线脚本需要 Python 3.10+ 标准库，官方资料查询按实际任务与权限进行。

准备 脱敏主备配置、软件版本、源／目区域、命中顺序、上联与回程路由、业务验证结果。

```sh
python3 scripts/usg_flow_checker.py primary.cfg --peer standby.cfg
```

需要给同事交接时，用[复核记录表](assets/review-record.md)标出来源、结果和待确认项。

## 使用案例

```text
用 huawei-usg-nat-routing-ha 看一组脱敏双出口 USG 主备配置。正向走主链路，回程证据尚未提供。请指出需要补核的 NAT、策略路由和主备行为。
```

列出来自配置的发现和缺少的回程证据，保留最终业务验收待核。
