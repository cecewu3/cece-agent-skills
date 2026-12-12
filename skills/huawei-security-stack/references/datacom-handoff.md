# 华为安全与数通的交接

从客户当前最想要的交付物选择入口。交接按可独立验证的子问题进行。主会话保留项目、需求或变更编号，给专家本次已获准的最少资料，收回结论、证据、版本、限制和待核项。

| 从安全到数通 | 调用与交接 |
| --- | --- |
| VPN 或防火墙业务需要核对广域网底层、园区接入或 DCN 转发 | 按项目类型交 `huawei-sdwan-network-planning`、`huawei-campus-network-planning`、`huawei-dcn-network-planning` 或 `huawei-cloudfabric-dcn-planning`。交付流量方向、预期路径、脱敏拓扑和已有回程证据。 |
| 准入分区需要补齐网段或核对接入点的实际端口 | 按范围交 `huawei-ip-planning` 复核地址边界，或交 `huawei-network-topology` 根据 W06 回填绘图。把地址草稿、设计图和现场证据分开，主会话收回结论。 |
| 防护清洗、内容检查或 NAC 结论牵涉路由、无线或上联 | 交相应的园区或 DCN 专家复核依赖。涉及无线覆盖、容量或射频规划时交 `huawei-wlan-planner`。给出观察窗和在安全侧已核实的边界。 |
| 型号或许可已核实，下一步是物料清单 | 交 `huawei-boq-review`。提供确认的型号、料号、计数单位和验证条件。 |
| 安全变更准备割接、升级或整改复验 | 依任务交 `huawei-cutover-and-diff`、`huawei-device-upgrade` 或 `huawei-network-inspection`。保留变更编号、稳定设备代号和待补的验收证据。 |

| 从数通到安全 | 调用与交接 |
| --- | --- |
| 防火墙 VPN 参数或 NAT、选路和主备问题 | 调用 `huawei-usg-vpn-engineering` 或 `huawei-usg-nat-routing-ha`，交双端版本、方向和最少配置摘录。 |
| 园区有准入或访客认证问题 | 调用 `huawei-nac-zerotrust-security`，交 WLAN／VLAN 范围、终端类别和授权失败表现。 |
| 项目涉及等保、清洗、内容策略、告警运营和产品安全规格 | 调用安全 Stack 中对应专家，附当前设计版本或证据来源。 |

待分派子问题清楚时，直接点名专家。还需对方判断子问题属于哪一阶段时，使用对方入口一次，并注明由谁汇总结论。同一子问题用同一个编号，专家发回结果或缺项后由主会话推进。只有新证据改变了问题范围时，才重新选择路径。
