# 华为设备版本升级前置需求采集表（Phase 0）

本页用于编写方案和安排人工核验。文中的现场动作由有权人员按已审批的设备、窗口及回退计划执行，离线结论仅供复核。

仅确认尚未明确的决策项（已提供采集日志的可直接先运行 `scripts/check_upgrade_readiness.py`）：

- [ ] **Q1 — 设备清单与版本目标**：设备型号、数量、当前版本/补丁，以及期望升级的目标版本（或需调用 `huawei-datacom-advisor` 查官方推荐版本 ➡️ 默认先查官方推荐版本）。
- [ ] **Q2 — 高可用拓扑形态**：`单机` / `框式双主控 ISSU` / `iStack` / `CSS` / `M-LAG` / `USG HRP` / `AC+FIT AP` / `OLT`。
- [ ] **Q3 — 目标软件包大小与维护窗口**：目标 `.cc` 文件大小（MB，用于 Flash 1.2× 空间校验）、维护窗口时长、允许业务中断时间、带外 Console 准备情况。
- [ ] **Q4 — 升级前采集日志路径**：是否已有 `display version`/`display startup`/`dir`/`display device`/HA 状态日志（未采集时可按 `huawei-netops-collector --profile upgrade` 采集）。
- [ ] **Q5 — 周边联动约束**：是否受 iMaster NCE 纳管、是否涉及无线 AP 配套升级或防火墙特征库同步升级。
