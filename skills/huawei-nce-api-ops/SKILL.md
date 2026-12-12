---
name: huawei-nce-api-ops
description: "Review Huawei iMaster NCE-Campus site and device inventories. Summarize an authorized local JSON export or read approved inventory using a scoped account and verified TLS. 离线汇总华为控制器资产，或在获准租户范围内读取站点与设备清单。"
compatibility: "Python 3.8+ standard library; offline summaries and previews require no account. Live inventory needs an approved NCE-Campus endpoint, a tenant-scoped read-only account, and a trusted TLS certificate."
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-imaster-nce-openapi
license: MIT
---

# iMaster NCE 北向只读资产核查 / NCE-Campus inventory review

[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

缺环境时先找已有解释器。获准后从可信来源补齐 Python，缺随包文件则复核同版技能后补装。完成后重跑本项检查。需要文档依赖时可从已装的华为 Stack 入口用 `scripts/setup_env.py` 预览。

Use the supplied export for an offline task. For a live request, establish the exact controller, port, tenant, approved site/device scope and purpose. The two catalog APIs return the inventory visible to the account. Use an existing account whose visible scope is no wider than the approved scope. If only a subset of its visible inventory is authorized, ask the operator for a scoped export and work locally.

## Phase 0 · 确认输入与授权

1. 先从已指定材料识别任务。离线需一份站点或设备 JSON；在线还需确认该版本支持对应接口、目标控制器来源和授权范围。记录输入、数据时间、许可范围及输出目标。[范围确认表](assets/nce-ops-intake-template.md)
2. 在线读取使用可验证的 HTTPS，私有 CA 由管理员提供。账号和口令由操作人员在可信终端本机输入，或使用现有凭据提供机制向进程注入 NCE_USERNAME / NCE_PASSWORD。认证令牌只在进程内用于同一控制器。遇到 401、403、证书错误或跳转时，停止并交由管理员核对。[权限与传输说明](references/api-safety-and-rbac-guide.md)
3. 用户只提供网页/聊天环境时，可以手工核对脱敏导出中字段的含义、计数和缺项。[本地环境检查](scripts/check_env.py)核对 Python、TLS 库与已安装的相关技能。它不探测服务端。

## Phase 1 · 预览、读取或离线汇总

从技能目录运行[配套工具](scripts/nce_client.py)。以下采用保留示例域名。省略输出路径会输出到当前终端，指定输出应选择获准目录中的新文件。在线预览不会打开连接或读取凭据。

```sh
python scripts/nce_client.py sites --host controller.example.org --dry-run
python scripts/nce_client.py summarize-json --input devices.json --kind devices --format markdown
```

只有明确要求真实读取且已核对目标、租户和可见资产范围时才使用以下形式。将示例域名、CA 路径换成实际获准值。使用可信环境中安装的脚本。

```sh
python scripts/nce_client.py devices --host controller.example.org --ca-bundle approved-ca.pem --live --paginate --page-size 50 --max-pages 5 --format csv -o devices-reviewed.csv
```

程序仅在同一目标完成认证和读取，业务路径固定为站点或设备清单。对其他版本或 Fabric 资产，先获取有权人员提供的站点或设备导出并核对字段。[接口与分页](references/nce-campus-openapi-reference.md)

## Phases 2–3 · 解读与交接

按站点或设备数量、状态分布、型号、版本整理。分页上限、账号可见范围和导出时间会影响数量；出现空页或可能截断时说明依据。导出固定业务字段，不复制原始响应、口令、令牌、地址或序列号。报告仍可能有客户资产代称和版本信息，仅发送至用户明确允许的位置。[资产核查报告模板](assets/nce-inventory-report-template.md)

- 资产清单与 BOQ 存在差异时，可用用户许可的脱敏字段交给 BOQ 复核。版本/维保问题可交给设备升级或数通资料核对。异常状态仅表示需后续核实。
- English handoff: record the authorized scope, inventory kind, number of returned rows, pagination limit, versions and outstanding questions. Keep the original export restricted to the approved operator.

## 客户文件选用

资产与运行状态用 D05 和 W08。注明授权范围、采集时点、分页完整性与重复记录处理。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-nce-api-ops`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
