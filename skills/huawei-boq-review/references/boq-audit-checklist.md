# 华为 SCT BOQ 8 大维度完整性与合规审核清单

本清单覆盖华为数通（园区、IP DCN、CloudFabric、SD-WAN、安全）及 F5G-A 全光园区（FTTO/POL）配单中最常见的漏配、错配与交付踩坑项。

---

## 1. 框式设备硬件闭环（Chassis / MPU / SFU / LPU / Power / Fan）
- **主控板（MPU/SRU）**：核心框式交换机（如 S12700E / CE16800）与 OLT（EA5800）生产环境须 **1+1 双主控**；注意核实 SCT 机框装配 BOM 是否已内含风扇框或单电源；
- **交换网板（SFU）**：高端正交框式机型需按实插业务板带宽与 N+1 冗余配齐交换网板；
- **业务板/子卡（LPU/PON 板）**：核对实配槽位数 ≤ 机框可用业务槽位数，避免进入 eN Master 时因板位不足导致机柜布局与连线渲染失败；
- **电源冗余与制式**：区分 AC 220V vs DC -48V，核对总功耗（含 PoE 负载）是否满足 1+1 或 N+1 冗余，避免电源线插头制式不符（国标 10A/16A vs C13/C19 PDU）。

## 2. 光模块、高速线缆与光纤配对（Optics & Cabling）
- **双端成对原则**：每条光纤链路两端光模块速率、波长（850nm 多模 / 1310nm 单模 / BiDi 收发波长互补）、封装（SFP+/SFP28/QSFP28/QSFP-DD）必须严格匹配；
- **堆叠与 M-LAG 专用线缆**：确认 iStack 堆叠卡/堆叠线、M-LAG Peer-Link 光模块及独立 DAD 心跳/逃生线缆是否已计入；
- **CloudEngine 接口拆分**：若计划 100GE→4×25GE 或 40GE→4×10GE，需配 **一分四分支 DAC/AOC 或 MPO-LC 扇出光纤 + 对应光模块**，并在 `huawei-datacom-advisor` 接口拆分工具中确认端口支持拆分。

## 3. License 与特征库订阅（RTU & Subscriptions）
- **WLAN 无线**：检查 AP 总数 vs 独立 AC / 随板 AC / NCE-Campus 的 **AP 管理资源 License**；
- **防火墙（USG）**：核对 IPS（入侵防御）、AV（反病毒）、URL 过滤、沙箱/威胁情报特征库年限（1 年/3 年/5 年），以及 SSL-VPN 并发用户数 License；
- **控制器与高级特性**：iMaster NCE-Campus / CampusInsight / NCE-Fabric 按设备纳管数量或站点类型核查 License；VxLAN / MPLS / SRv6 / NQA 等高级软件特性 RTU。

## 4. 高可用（HA）与单点风险
- 出口防火墙（USG）、核心交换机、无线 AC、SD-WAN HUB 网关若仅配 1 台，须在报告中明确警示单点故障风险（且 O3 园区/DCN eN Master 不直接支持单机 FW 场景）。

## 5. PoE 功率与远端拉远核验
- 含 Wi-Fi 6/7 AP、IP 摄像头、光 AP 或远端模块时，确认接入交换机具备 PoE+/PoE++ 供电能力，并使用 Info-Finder **PoE 功耗计算器**与**远端模块拉远距离计算工具**核验压降与总供电余量。

## 6. FTTO / 全光专项
- 核查 OLT 主控板、GPON/XG(S)-PON/Combo PON 业务板、光模块等级（B+/C+/N1/N2a）、分光器分光比与数量（Type B 双归需 `2:N` 分光器）、ONU/光 AP 及光电混合缆。

## 7. 生命周期（EOM / EOFS / EOS）
- 严禁采购已发布 EOM（停止销售）或临近 EOS（停止服务）的存量老型号，须通过 Info-Finder 生命周期查询核实。

## 8. 维保服务与备件
- 确认 Hi-Care / Co-Care 维保年限、响应级别（5×8 vs 7×24 / 备件先行）与项目合同要求一致。
