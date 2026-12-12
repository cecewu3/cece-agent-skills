# 华为等保安全架构

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

按项目约定梳理安全域和控制项，估算安全设备吞吐、日志容量及冗余需求。

## 如何使用

首次使用本地脚本前，在本技能目录运行 `python3 scripts/check_env.py`（Windows 可用 `py -3`）。可加 `--format json`。预检只核对 Python 3.10+ 和随包脚本的可读性、语法，不读取客户资料。

在支持 Agent Skills 的客户端点名 `huawei-mlps-security-architecture` 并说明本次要核对的范围。可以单独安装，也可通过 `huawei-security-stack` 选择它。离线脚本需要 Python 3.10+ 标准库，官方资料查询按实际任务与权限进行。

准备 用户确认的等保级别或技术基线、业务与安全域、峰值吞吐、日志速率、留存目标、可用性与产品限制。

```sh
python3 scripts/mlps_sizer.py --level 3 --egress-gbps 2 --east-west-gbps 4 --endpoints 500 --servers 100 --retention-days 180 --json
```

需要给同事交接时，用[复核记录表](assets/review-record.md)标出来源、结果和待确认项。

## 使用案例

```text
用 huawei-mlps-security-architecture 做合成园区初步容量估算。项目示例要求留存 180 天，出口峰值 2 Gbps、跨区峰值 4 Gbps，列出结果和仍需的实际日志频率。
```

交付可追溯的计算和假设。示例中的 180 天是该项目的输入，合规性依项目适用要求和测评证据判断。
