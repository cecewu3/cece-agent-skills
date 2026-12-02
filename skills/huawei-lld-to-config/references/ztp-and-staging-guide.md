# 华为 ZTP 开局、口令注入与上线前审计交接指南

此页供获授权的现场工程师准备独立变更。Agent 仅生成离线草案和核对清单，凭据在受控工具中处理，正式发布或下发须另行审批。

## 1. ZTP 批量开局流程（DHCP Option 148 / USB / iMaster NCE）
`scripts/lld_to_cfg.py` 生成的 `ztp-manifest.csv` 包含每台设备的 `Hostname`、`SN`、`MgmtIP`、`ConfigFile` 与 `ConfigSHA256`：
1. **口令与密钥注入（隔离环境完成）**：在安全内网 Staging 机上将 `<ROTATE_STRONG_PASSWORD>`、`<ROTATE_SNMP_AUTH_KEY>`、`<ROTATE_SNMP_PRIV_KEY>` 替换为客户正式强凭证，并重新计算 SHA256；
2. **文件服务器 / USB 介质准备**：将配置放入 SFTP/HTTPS/HTTP(仅隔离 staging 网) 服务器或 U 盘根目录，配置 DHCP Option 148（或 iMaster NCE-Campus ZTP 模板）按设备 ESN (`SN`) 自动映射对应 `.cfg`；
3. **物理跳线核对**：打印 `port-labels.csv` 粘贴至光纤/网线两端，避免上电后跨接错口。

## 2. 强制前置审计门禁（严禁跳过）
所有生成的 `.cfg` 投入开局前，**必须**执行：
```bash
python3 ~/.agents/skills/huawei-config-security-audit/scripts/audit_config.py \
  /path/to/generated_cfgs/ --profile pre-cutover
```
核对扫描器实际覆盖的项目，再由工程师验证下列结果：
- 零语法错误与零未清除 eN Master 标记；
- 仅在完成凭证替换与 VTY 管理源 ACL 绑定后交付现场；
- 至少抽选 1 台同型号备机或仿真环境验证整段脚本导入无报错。
