# 华为安全专项交接

数通 Stack 负责工程规划、配置与变更核对。项目涉及安全专项时，主会话从 `huawei-security-stack` 选择相应的已安装专家，交接必要的脱敏输入。

| 场景 | 专家与输入 |
| --- | --- |
| 分支有 USG，双端 VPN 参数或协商需要核查 | `huawei-usg-vpn-engineering`。给双方版本、参数、选择器和已核实的路由。 |
| 防火墙 NAT、多出口或主备切换 | `huawei-usg-nat-routing-ha`。给业务方向、脱敏配置、接口和前后证据。 |
| 园区或无线设计需要认证和访客隔离 | `huawei-nac-zerotrust-security`。给 VLAN、终端类别和认证范围。 |
| 要核查安全设备指标或许可证 | `huawei-security-advisor`。给公开型号、版本和查询字段。 |
| 项目涉及等保架构、清洗、内容策略或现有告警 | 分别调用 `huawei-mlps-security-architecture`、`huawei-antiddos-deployment`、`huawei-nip-asg-content-security`、`huawei-hisec-threat-ops`。 |

使用本次任务授权，保留项目、需求或变更编号与证据版本。专家给出已核实项、证据和下一步。数通主会话将安全结论用回园区设计、BOQ 或验收，记录未覆盖项。如果目标和所需专家已经明确，直接调用专家；只有专家归类不清楚时才转给安全入口。接收安全入口交来的数通子问题时也按此做法，保留主会话的总交付责任。
