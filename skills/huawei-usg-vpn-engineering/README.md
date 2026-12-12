# 华为 USG VPN 工程

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

离线核对 IPsec、IKEv2 与 SSL VPN 的双端参数，分析协商、可达性和配置差异。

## 如何使用

首次使用本地脚本前，在本技能目录运行 `python3 scripts/check_env.py`（Windows 可用 `py -3`）。可加 `--format json`。预检只核对 Python 3.10+ 和随包脚本的可读性、语法，不读取客户资料。

在支持 Agent Skills 的客户端点名 `huawei-usg-vpn-engineering` 并说明本次要核对的范围。可以单独安装，也可通过 `huawei-security-stack` 选择它。离线脚本需要 Python 3.10+ 标准库，官方资料查询按实际任务与权限进行。

准备 双端厂商、型号和版本，IKE 与 IPsec 参数、业务网段、双方标识、路由及脱敏配置。密钥用占位符。

```sh
python3 scripts/vpn_validator.py --validate vpn-spec.json --json
```

需要给同事交接时，用[复核记录表](assets/review-record.md)标出来源、结果和待确认项。

## 使用案例

```text
用 huawei-usg-vpn-engineering 比较两个站点的脱敏 IKEv2 参数，两侧 IKE 能匹配，但业务选择器不一致。请给出差异和需要补的路由证据。
```

区分 IKE、IPsec 和业务可达性三层。交付双端参数表和待核项，保留密钥占位符。
