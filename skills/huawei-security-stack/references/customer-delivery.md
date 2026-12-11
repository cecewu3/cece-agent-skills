# 安全专项客户文档

按本次范围选用。保留核对依据、适用版本、尚缺材料与责任人。若未安装数通入口，使用下表、已安装专家的复核记录及项目材料整理文字草稿，说明文件尚未生成。

| 编号 | 报告 | 专家来源 | 复核重点 |
| --- | --- | --- |
| S01 | 网络安全建设方案书 | `huawei-security-stack` | 边界划分、访问控制、连续运营、成效验证 |
| S02 | 配置安全基线审计报告 | `huawei-config-security-audit` | 管理权限、记录留存、业务约束、改进顺序 |
| S03 | 安全产品参数与许可核验报告 | `huawei-security-advisor` | 处理能力、会话规模、特性许可、版本支持 |
| S04 | 安全分区与等保差距分析报告 | `huawei-mlps-security-architecture` | 区域边界、访问授权、审计留存、持续保障 |
| S05 | 身份准入与访问授权方案 | `huawei-nac-zerotrust-security` | 身份可信度、资源权限、异常情形、生命周期 |
| S06 | 安全互联与远程接入评审报告 | `huawei-usg-vpn-engineering` | 身份与授权、协商条件、业务可达、稳定运行 |
| S07 | 出口安全与高可用评审报告 | `huawei-usg-nat-routing-ha` | 业务映射、路径对称、状态同步、服务恢复 |
| S08 | 业务防护容量与服务保障方案 | `huawei-antiddos-deployment` | 业务基线、服务能力、服务连续性、事件交接 |
| S09 | 应用与内容安全策略评审报告 | `huawei-nip-asg-content-security` | 规则适用、影响复核、隐私保护、例外管理 |
| S10 | 安全运营事件分析与处置报告 | `huawei-hisec-threat-ops` | 事件归并、事实与推断、处置复核、恢复跟踪 |

所有专业可选 W09 业务访问、控制差距和例外登记，整改复验配 W07，正式移交配 W10。示例为“只做安全分区差距梳理，保留证据定位和待确认项”，对应 S04 和 W09，不代填定级或测评结论。

若已安装 huawei-network-stack，从其目录读取 references/proposal-delivery.md。需要脱机文件时在该目录可运行以下命令。

```sh
python3 scripts/proposal/delivery.py --scope 安全 --mode 建设实施 --industry 制造 --pick S04 W09 --out ../review-s04
```

共用同一套技术交流、投标、实施与品牌规则。禁止在技术册附带未授权报价、账号、凭据或配置原文。敏感原件保留在获准渠道。涉及数通时沿用同一需求编号，只交回必要摘要。仅生成草案，不替用户发送或签收。

主会话在需要成稿时汇总各安全专家的授权记录，按数通入口说明使用 `--records` 交接。分开保存技术评审稿、商务分册、原件和内部记录。只需常用模板组合时，可选 `--expert huawei-mlps-security-architecture` 等已安装的专业名称。
