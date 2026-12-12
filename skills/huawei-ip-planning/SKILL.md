---
name: huawei-ip-planning
description: 离线规划园区、分支、DCN 的 IPv4 VLSM 地址池、网关、VLAN 和 DHCP 候选范围，可选 IPv6 双栈。核对固定网段、预留及扩容，交接 LLD。Plan offline LAN addressing and export review tables.
license: MIT
compatibility: Python 3.8+ standard library. Optional openpyxl for XLSX.
---

# IP 地址与 VLAN 规划

[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

1. 从获准材料提取路由域、地址池、现网占用、固定网段、站点、业务、VLAN、网关设备、动态终端数和扩容要求。不同 VRF 分开规划。只问会改变结果的缺项。原件保持只读，缺少实际地址池时可提供明确标注的假设稿。
2. 首次或环境变化后运行 `python3 scripts/check_env.py`。要 Excel 时加 `--xlsx`。缺库可交付 CSV，或在受信 Stack 用 `scripts/setup_env.py --task ip-xlsx` 预览，用户确认后再补装并复检。纯问答无需终端。
3. 用[样例](assets/office.json)的字段生成获准的项目副本。在本技能目录运行 `python3 scripts/plan_ip.py 输入.json --out 新目录`。按 README 确认首地址网关和静态保留约定适用。网关地址必须保留且不符合该约定时，保留原规划，单列人工评审。不可擅自改变既有网段或挤占预留。
4. 核对 `plan.json` 和 `address-plan.csv` 的主机容量、余量和分配范围。地址不足或重叠时报告受影响 VLAN 和可选调整，不自动扩大地址池。跨站点汇总还需核对路由边界和下一跳。安全侧只交接必要的业务、网段与准入边界。
5. `VLANs.csv` 只包含网关行。先核对设备名、网关冗余、二层成员、DHCP 服务及保留项，合入受审 LLD 副本再交 `huawei-lld-to-config` 做 `--validate-only`。本技能不下发配置。需要交付评审材料时，在数通入口按 `--expert huawei-ip-planning` 选 B01、W02，附地址表并保留原厂原件。
