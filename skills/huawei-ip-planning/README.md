# IP 地址与 VLAN 规划

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

在一个路由域内给不同规模的业务分配 IPv4 子网，保留已有地址与扩容空间。可同时规划每个 LAN 的 IPv6 /64。单独安装即可使用，无需 O3 和网络连接。

## 如何使用

在已审核的本技能目录运行，Windows 可用 `py -3`。输出目录须为新路径。

```sh
python3 scripts/check_env.py
python3 scripts/plan_ip.py assets/office.json --out office-draft
```

复制[合成样例](assets/office.json)再修改。`198.18.0.0/15` 与 `2001:db8::/32` 在此仅作示例，部署时使用获准的地址池。

| 输入 | 约定 |
| --- | --- |
| `pool`、`pool6` | 一个 IPv4 CIDR 和可选的 IPv6 地址池。填写网络起始地址。 |
| `reserved` | 必须排除的 CIDR 数组，含已占用、暂不启用和管理范围。不要和固定分配重复。 |
| `segments` | 每项包括 `site`、`service`、`device`、`vlan` 和 `hosts`。网关设备沿用 LLD 主机名。同一次规划 VLAN 唯一，范围 1–4094。 |
| `hosts`、`growth_pct`、`static` | 现有动态终端数至少 1，增长率为整数百分数，额外静态地址数不含网关。后两项缺省为 0。 |
| `fixed`、`fixed6` | 可选固定网段，先于自动分配占用。IPv6 固定前缀须为 /64。 |

动态容量按增长后向上取整。IPv4 另加 1 个网关、静态地址、网络及广播地址。按网段从大到小、同规格按 VLAN 号从小到大分配，首个可用地址作网关，随后预留静态区，其余为 DHCP 候选范围。IPv6 仅给出 /64 和首个网关候选。多网关、点到点链路、跨 VRF、SLAAC 与 DHCPv6 须单独核实。

- `address-plan.csv` 可由 Excel、WPS 或 Numbers 导入。需要工作簿时先用 `scripts/check_env.py --xlsx` 确认 openpyxl，再为规划命令加 `--xlsx`，生成 `address-plan.xlsx`。
- `plan.json` 另含各站点准确覆盖已分配子网的前缀集合及全池空闲段，不能直接当作路由公告。
- `VLANs.csv` 是 LLD 对照行，仅含 IPv4 网关。复核后合入项目副本，保留原有 DHCP、设备、接口和路由资料。禁止整表覆盖原厂数据。

## 使用案例

```text
用 huawei-ip-planning 复核办公楼地址。办公网有 85 个动态终端，增长 20%，另留 8 个静态地址。保留 AP 管理网段，列出可分配范围、剩余地址及需核实的网关。
```

按样例，办公网需容纳 102 个动态终端，分配 /25 后仍有 15 个动态地址余量。
