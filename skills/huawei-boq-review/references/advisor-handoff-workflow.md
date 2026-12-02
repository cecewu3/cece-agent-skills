# `huawei-boq-review` 联动 `huawei-datacom-advisor` 官方真值核验指南

`scripts/review_boq.py` 完成离线结构审查后，会输出 **`advisor_verification_queue`**。如获准进行公开规格查询，仅使用可公开的型号、BOM 和版本；价格、客户名称、站点及原始配单保留在本地。无联网条件时标注待核。按以下映射表选择 **`huawei-datacom-advisor`** 的对应工具完成零幻觉官方参数实查：

| BOQ 核验项 | 目标 `huawei-datacom-advisor` 工具 | 需回填至审核报告的真值字段 |
| --- | --- | --- |
| 机框槽位、最大功耗(W)、散热(BTU/h)、重量(kg) | **硬件配置工具** (`hardware-configuration-tool`, 免登) | 单机最大功耗、散热、重量、整机柜总功耗与 U 位占用 |
| 光模块 BOM、波长、收发光功率、传输距离、单板配套 | **硬件中心** (`hardwarecenter`, 免登) + `compatQuery` (`lvl=4`) | 确认两端速率/单多模一致、距离余量充足、与目标单板兼容 |
| 交换机 iStack/CSS 混堆与堆叠线缆 | **交换机堆叠助手** (`virtual`, 免登) | 确认堆叠卡/高速口线缆数量及版本限制 |
| CloudEngine 100GE/40GE 拆分可行性 | **接口拆分工具** (`interface_split_tool`, 免登) | 确认动态/静态拆分规则与邻近端口互斥限制 |
| 无线 AC 与 FIT AP 版本配套 | **AC-AP 配套关系查询** (`ac-ap-mapping`, 免登) | 确认所选 AC 型号可纳管目标 Wi-Fi 6/7 AP 型号 |
| PoE 交换机功率余量与光电混合缆拉远距离 | **PoE 功耗计算** (`PoE`, 免登) / **远端模块拉远工具** (免登) | 确认 `802.3at`/`802.3bt` 满载后电源冗余充足 |
| 必选 RTU / 特性 License 编码 | **Info-Finder License 查询** (`license-control-items/query`, 免登) | 确认 AP 授权、VxLAN/安全特性 License 是否齐全 |
| EOM / EOFS / EOS 停售停服日期 | **生命周期查询** (`eom-eofs-and-eos-date`, 需登 `lvl=3`) | 若无法登录则标注 `[待人工核对]`，严禁凭记忆编造日期 |

---

## 下游规划交接要点
核验后将可共享的型号、数量、证据和待确认项交给对应规划人员。只有目标工具明确接受相应格式、用户已授权具体文件与项目时，才进行在线导入。商业报价和采购由项目负责人审批。
