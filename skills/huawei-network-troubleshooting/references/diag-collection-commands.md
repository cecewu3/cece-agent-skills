# 华为分故障域无中断只读采集命令集与 TAC 升级包清单

> **安全提醒**：以下均为只读 `display` 命令，不修改现网配置。**严禁**在高 CPU 设备上执行无 ACL 过滤的 `debugging` 命令！

---

## 1. 通用基础与资源排查
```text
display version
display device
display health
display cpu-usage
display memory-usage
display reboot-info
display trapbuffer
display logbuffer
```

## 2. L1 物理/光模块与二层环路排查
```text
display interface brief
display transceiver diagnosis interface <Interface>
display mac-address flapping record
display stp brief
display stp tc-bpdu statistics
display cpu-defend statistics all
```

## 3. L3 路由与高可用排查
```text
display ip routing-table statistics
display ospf peer brief
display ospf error
display bgp peer
display eth-trunk
display m-lag
display m-lag consistency-check
display hrp state verbose
```

## 4. 联动 `huawei-datacom-advisor` 与华为 TAC 升级打包清单
- 授权后可用 `scripts/parse_diag.py` 输出的已知公开告警码在本地手册或 **`huawei-datacom-advisor`**（Info-Finder `告警查询` / `日志查询` / `故障启示录`）核验官方释义；
- 疑似硬件缺陷或 VRP 软件 Bug 由负责人确认是否提单。如已授权，可在本地登记资料需求、去标识及交付范围：
  1. 设备序列号（`display esn`）与当前精确版本号/补丁号；
  2. 一键诊断信息（`display diagnostic-information <file.txt>`）；
  3. 日志与黑匣子文件（`flash:/logfile/log.dblg`、`blackbox`）；
  4. 故障发生精确时间轴、现网拓扑简图与故障前变更记录。
