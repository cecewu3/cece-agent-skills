# 华为 Excel / CSV LLD 工作表规范、别名映射与 VRP5/VRP8 语法差异

## 1. 标准 4 张工作表（支持中英文工作表与列名自动识别）

1. **`Devices`（别名：`设备清单` / `设备信息` / `设备命名`）**
   - 列：`Hostname`（无空格 ASCII）、`Role`（`switch`/`router`）、`Model`、`Platform`（`VRP5`/`VRP8`/`YunShan`）、`MgmtVLAN`、`MgmtIP`、`MgmtMask`（支持 `24` 或 `255.255.255.0`）、`MgmtGateway`、`SN`、`Site`。
2. **`VLANs`（别名：`VLAN规划` / `业务VLAN`）**
   - 列：`Hostname`（填 `*` 代表全网下发）、`VlanID`（1–4094）、`Name`、`GatewayIP`、`Mask`、`Description`、`DHCPMode`（`none`/`relay`/`global`）、`DHCPRelayServer`。
3. **`Interfaces`（别名：`接口规划` / `端口规划` / `设备连线`）**
   - 列：`Hostname`、`Interface`、`Description`、`Mode`（`access`/`trunk`/`routed`）、`VlanID`（Trunk 支持空格或 `10-20` 范围，逗号分隔将自动转为 VRP 空格语法）、`IP`、`Mask`、`EthTrunkID`、`PeerDevice`、`PeerInterface`、`AdminState`（`up`/`down`）。
4. **`Routes`（别名：`路由规划` / `静态路由`）**
   - 列：`Hostname`、`Destination`、`Mask`、`NextHop`、`Preference`、`Description`。

---

## 2. 从 O3 eN Master 导出 Excel LLD 迁移至本工具的要点
若客户修改了 O3 `园区网规划设计@eN Master`（24 页）或 `IP DCN`（21 页）导出的 Excel：
- 将修订后的设备命名、VLAN/网关、物理连线与路由页按上述 4 张标准表整理（或由 Agent 提取为 4 个 CSV）；
- 先执行 `scripts/lld_to_cfg.py <input> --validate-only` 拦截人工改表引入的 IP 重复、掩码笔误或端口冲突，再批量生成新 `.cfg`。

---

## 3. VRP5 与 VRP8 / 云杉（YunShan）渲染差异

| 维度 | VRP5（S5700/S6700/S12700 等） | VRP8 / 云杉（CloudEngine CE / NetEngine） |
| --- | --- | --- |
| 生效方式 | 实时生效（退出后 `save`） | 候选配置模式，必须显式 **`commit`**（建议试运行 `commit trial 300`） |
| 管理员默认级别 | `privilege level 3`（或 `15`） | `privilege level 15` |
| 三层电/光口 | 视型号执行 `undo portswitch` | 执行 `undo portswitch` 后配置 `ip address` |
| LACP 聚合 | `interface Eth-Trunk<N>` 下配置 `mode lacp-static`，物理口仅配 `eth-trunk <N>` | 同左，注意确认 CE 端口拆分命令单独在系统视图完成 `[待人工核对]` |
