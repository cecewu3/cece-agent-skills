# Huawei LLD 批量配置输入表规范（示例）

可直接运行 `python3 scripts/lld_to_cfg.py --init-template <out_dir>` 一键生成以下 4 个标准 CSV 模板：

### 1. `Devices`（设备清单）
| Hostname | Role | Model | Platform | MgmtVLAN | MgmtIP | MgmtMask | MgmtGateway | SN | Site |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `SW-Core-01` | `switch` | `S6730-H48X6C` | `VRP5` | `99` | `192.0.2.1` | `24` | `192.0.2.254` | `DEMO-SN-01` | `HQ` |

### 2. `VLANs`（VLAN 与网关规划）
| Hostname | VlanID | Name | GatewayIP | Mask | Description | DHCPMode | DHCPRelayServer |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `SW-Core-01` | `10` | `Office_Users` | `198.51.100.1` | `24` | `Office-Gateway` | `relay` | `192.0.2.50` |

### 3. `Interfaces`（接口与互联规划）
| Hostname | Interface | Description | Mode | VlanID | IP | Mask | EthTrunkID | PeerDevice | PeerInterface | AdminState |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `SW-Core-01` | `XGigabitEthernet0/0/1` | `To-Acc01` | `trunk` | `10 20 99` | | | `1` | `SW-Acc-01` | `XGigabitEthernet0/0/1` | `up` |

### 4. `Routes`（静态路由规划）
| Hostname | Destination | Mask | NextHop | Preference | Description |
| --- | --- | --- | --- | --- | --- |
| `SW-Core-01` | `0.0.0.0` | `0` | `192.0.2.254` | `60` | `Default-To-FW` |
