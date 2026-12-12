# 华为 AntiDDoS 防护方案

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

离线复核防护拓扑、清洗容量、引流与回注、路由传播范围和回退证据。

## 如何使用

首次使用本地脚本前，在本技能目录运行 `python3 scripts/check_env.py`（Windows 可用 `py -3`）。可加 `--format json`。预检只核对 Python 3.10+ 和随包脚本的可读性、语法，不读取客户资料。

在支持 Agent Skills 的客户端点名 `huawei-antiddos-deployment` 并说明本次要核对的范围。可以单独安装，也可通过 `huawei-security-stack` 选择它。离线脚本需要 Python 3.10+ 标准库，官方资料查询按实际任务与权限进行。

准备 防护拓扑、设备和容量、上联关系、回注接口、路由传播范围、已取得的告警和业务记录。

```sh
python3 scripts/antiddos_check.py --spec antiddos-design.json --json
```

需要给同事交接时，用[复核记录表](assets/review-record.md)标出来源、结果和待确认项。

## 使用案例

```text
用 huawei-antiddos-deployment 评审一份脱敏旁路清洗方案。回注出口已列出，缺少路由传播范围和恢复快照，请列出待核证据。
```

记录引流、回注、恢复及正常业务的证据缺口。结论始终针对收到的静态材料。
