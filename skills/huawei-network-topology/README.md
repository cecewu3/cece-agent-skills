# 园区物理拓扑图

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

把已审核的端口对照表变成可编辑的 draw.io 图和便于插入文档的 SVG，附带原始行号索引。不扫描网络，不登录 O3。可单独使用，Python 3.8+ 即可。

## 如何使用

从本技能目录执行，Windows 可用 `py -3`。每次选择新输出目录。

```sh
python3 scripts/check_env.py
python3 scripts/topology.py assets/links.csv --root CORE-A --root CORE-B --out campus-review
```

- 设计使用[样例](assets/links.csv)或从 LLD 生成的 `port-labels.csv`。前四列是 `LocalDevice,LocalPort,PeerDevice,PeerPort`，可附 `Mode,VLAN_or_IP`。每份输入只含同一项目和版次。设备标识在选中范围内须唯一。
- 竣工使用数通入口 W06 的 `installation-as-built.csv`，加 `--as-built`。只画 `MATCHED` 或 `UPDATED` 且四个实际端点字段、物理证据、竣工版次、复核人齐全的行。竣工图不沿用设计 VLAN。程序只核对字段和一致性，证据真实性由复核人确认。
- 可按原表列增加 `--site`、`--building`、`--floor` 精确筛选。例如 `python3 scripts/topology.py installation-as-built.csv --as-built --floor 2F --root SW-2 --out floor2`。多楼层重复编号需分图或先建立全局唯一代号。
- 缺少根节点时按连接数选排版起点，实际角色以设计为准。反向重复记录合并，平行链路在主图按设备对合并，端口表逐条列出。`L03 +1` 表示该设备对有两条实线记录。链路编号只在本次图中有效。复杂网络可按楼分图，在本地 draw.io 调整布局。
- `links.json` 记录端点、记录序号和未绘行。退出码 0 表示已绘完所选记录，1 表示有图但仍有待核行，2 表示输入或输出异常。复用端口冲突、无有效链路和覆盖已有目录都会中止。只用本地工具打开客户资料。

## 使用案例

```text
用 huawei-network-topology 根据端口标签表生成双核心设计图，保留两条上联的物理端口。按楼层另出竣工图，并把没有现场证据的记录列出来。
```
