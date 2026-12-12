---
name: huawei-network-topology
description: 从已授权的端口标签表或施工回填表生成园区物理网络拓扑、端口对照和待核清单。支持离线 SVG 与可编辑 draw.io。Draw reviewed physical links from LLD labels or verified as-built records.
license: MIT
compatibility: Python 3.8+ standard library. No browser, sign-in or device connection.
---

# 网络物理拓扑

[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

1. 先辨别设计图或竣工回填图，确认项目、期别、站点、楼层、图纸版本和完整设备代号。只使用获准的本地副本。缺少端口时标待核，不从命名、设备型号或截图猜线。
2. 首次或切换环境用 `python3 scripts/check_env.py` 预检。缺解释器时按已装 Stack 的 `scripts/setup_env.py` 说明核实可信来源，获准后再安装并复检。也可先人工核对两端。
3. 在技能目录运行 `python3 scripts/topology.py 连线.csv --out 新目录 --root 核心代号`，每个根节点重复 `--root`。设计可用 `huawei-lld-to-config` 生成的 `port-labels.csv`。竣工仅用 W06 回填 CSV 加 `--as-built`，保留来源版次与证据。按 README 缩小范围。
4. 阅读 `links.json`，逐条核对缺项、共享端口和两端标注。核对预览图、端口表和折叠的平行链路。布局根节点只用于排列，未核实的层级不代表设备职责。链路两端有不同标注时回查来源。不得据此推断在线状态、业务可达性或实际策略。
5. 交付可编辑 `topology.drawio`、`topology.svg` 和待核清单。需要竣工材料时在数通入口按 `--expert huawei-network-topology` 选择 C04、W06。原厂 Visio 及 LLD 继续随附原件，设计图不得标成实测。
