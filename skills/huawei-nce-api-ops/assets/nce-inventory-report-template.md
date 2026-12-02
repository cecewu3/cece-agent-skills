# 《iMaster NCE 纳管站点与设备资产核查报告》

- **控制器地址**：`<脱敏 NCE 地址>` | **核查日期**：`YYYY-MM-DD`
- **纳管站点总数**：`<M>` | **纳管设备总数**：`<N>`

---

## 1. 纳管健康与版本分布摘要
*(粘贴 `scripts/nce_client.py` 生成的状态分布、型号分布与版本分布统计)*

- **离线 / 未注册异常设备数**：`<K>` 台（需重点排查）
- **版本碎片化情况**：共 `<V>` 个软件版本（高风险老旧版本交由 `huawei-device-upgrade` / `huawei-datacom-advisor` 评估）

---

## 2. 站点与设备明细清单
*(粘贴核心资产表或附带生成的 CSV 路径)*

---

## 3. 下一步联动建议
1. 对 `offline` / 异常设备：调用 **`huawei-network-troubleshooting`** 定位连通性或 CAPWAP/NETCONF 断连原因；
2. 对资产与采购清单差异：联动 **`huawei-boq-review`** 对账；
3. 对老旧版本设备：联动 **`huawei-device-upgrade`** 制定平滑升级窗口计划。
