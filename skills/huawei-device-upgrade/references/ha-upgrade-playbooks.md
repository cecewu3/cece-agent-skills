# 华为 7 大典型拓扑版本升级与回退操作手册

本页用于编写方案和安排人工核验。文中的现场动作由有权人员按已审批的设备、窗口及回退计划执行，离线结论仅供复核。

> **通用前置动作（所有场景必做）**：
> 1. 执行 `save` 并将运行配置、License 与现网软件备份至异地；
> 2. 使用本地脚本取得初审建议，由负责人逐槽位核对 Flash、硬件与 HA 状态；
> 3. 核对上传后 `.cc` / `.pat` 的 SHA256 或系统数字签名；**严禁删除当前正在运行的旧 `.cc` 文件**。

---

## 1. 单机交换机 / 路由器（Standalone）
1. 通过 SFTP/FTP 上传目标 `<new.cc>`（及配套 `<new.pat>`）至 `flash:`；
2. 指定下次启动软件：`startup system-software <new.cc>`（补丁：`startup patch <new.pat>`）；
3. 执行 `display startup` 确认 `Next startup system software` 与 `Next startup saved-configuration` 正确；
4. 执行 `reboot`（提示是否保存配置时确认）；
5. **回退**：若升级后异常，立即 `startup system-software <old.cc>` + `startup saved-configuration <backup.cfg>` + `reboot`（若无法启动，通过 Console 进 BootROM 菜单指定旧 `.cc` 启动）。

## 2. 框式双主控平滑升级（Dual-MPU ISSU）
*（适用前提：在官方升级指导书中确认“当前版本 → 目标版本”支持 ISSU，否则退回传统整机重启方式。）*
1. `display device`、`display switchover state` 确认主备主控与业务板均 `Normal` / `Ready`；
2. 将 `<new.cc>` 同步拷贝至主备主控板存储；
3. 预检：`startup issu check system-software <new.cc>`（具体子命令以目标机型官方手册为准 `[待人工核对]`）；
4. 启动 ISSU 并等待备主控升级、状态同步与平滑倒换；
5. 验证业务无丢包后确认结束 ISSU；若倒换后发现异常，在提交前执行 ISSU 回退命令恢复旧版本。

## 3. 园区堆叠（iStack）与框式集群（CSS）
1. `display stack` / `display css status` 确认所有成员槽位正常且拓扑为环形/双链路冗余；
2. 上传 `<new.cc>` 至主设备，并复制到全部成员槽位（或使用支持自动同步的 `startup system-software <new.cc> all`）；
3. 逐槽位核对 `display startup` 中所有成员的 `Next startup system software` 均已更新；
4. 若官方手册支持 **堆叠/集群 ISSU 平滑升级**，按分批成员重启流程执行；否则在维护窗口执行协调重启 `reboot`；
5. 重启后确认成员角色、端口状态与业务恢复（`huawei-cutover-and-diff`）。

## 4. 数据中心双活（M-LAG Rolling Upgrade）
M-LAG 两台设备拥有独立控制面，天然支持**逐台滚动升级**（最小化业务中断）：
1. 确认 `display m-lag`、`display dfs-group 1 m-lag` 处于 `active-active`，Peer-Link 与 DAD 心跳正常，且关键服务器均为双归上联；
2. **先升级备节点（Node-B / 非 DFS 主设备）**：备份 → 上传 `<new.cc>` → `startup system-software <new.cc>` → `reboot`（单归接入 Node-B 的终端会短时中断，须在窗口前告知客户）；
3. 等待 Node-B 重启完成，确认 M-LAG **双活恢复（`display m-lag` 全部 `active`，Peer-Link `Up`，路由/ARP 同步完成，建议稳定观察 10–15 分钟）**；
4. **再升级主节点（Node-A）**：重复相同步骤，期间流量无缝经 Node-B 转发；
5. 双机版本一致后，核查 M-LAG 一致性检查（`display m-lag consistency-check`）与 Pre/Post Diff。

## 5. USG 防火墙双机热备（HRP Active/Standby Rolling Upgrade）
1. 核查 `display hrp state` 确认主备同步正常、会话备份正常；
2. 暂停自动同步或在**备墙（Standby）**上传 `<new.cc>`，配置 `startup system-software <new.cc>` 并重启备墙；
3. 待备墙以新版本启动并恢复 HRP 同步后，在主墙执行平滑主备倒换（如 `hrp switch standby` `[待人工核对具体型号命令]`），确认业务无缝切至新版本备墙；
4. 观察核心业务无异常后，再对原主墙执行相同升级与重启流程；
5. 视需要回切主备角色并核查特征库（IPS/AV/URL）版本同步。

## 6. 无线 AC + FIT AP 分批升级
1. **强制前置门禁**：先通过 `huawei-datacom-advisor` 的 **`AC-AP 配套关系查询`** 确认目标 AC 版本支持现网全部 AP 款型；
2. 预先将目标 AP 固件上传至 AC 或指定 FTP/SFTP/AC 内置更新模式（`ap-update mode`），采用**预先下载（`ap-update load`）**将固件静默推送至 AP，避免业务时段拉包拥塞；
3. 若为双机/HSB AC，先升级备 AC 再切主升级原主 AC；
4. 分楼栋/分 `ap-group` 分批重启 AP 生效，抽测终端关联、漫游与认证（802.1X / Portal）正常后再推进下一批。

## 7. OLT（EA5800）升级要点
- 核对主控板、PON 业务板及现网 ONU 兼容性；先备主控后主主控同步加载，必要时核查光猫批量升级策略避免全楼栋同时掉线。
