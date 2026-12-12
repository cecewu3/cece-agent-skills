# 华为设备只读运行态采集

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

`huawei-netops-collector` 可离线生成固定的巡检命令、验证清单，或把已经人工复核的设备运行记录整理为 ZIP 和校验清单。它也支持对单独列明且已授权的设备进行只读 SSH 采集，适用于工程师、运维人员或在授权终端工作的 Agent。

## 如何使用

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

给出要核对的运行指标、设备角色、资料范围和输出目录。只有聊天权限时，可先获得命令表，由操作人员在许可的堡垒机上完成；已有日志时可直接在本地处理。离线脚本使用 Python 3.8+ 标准库。实时采集另需 Netmiko、只读账户、受信任的逐台清单和管理员核对过的 SSH 主机密钥。没有实时授权时，直接交付离线成果。[命令与案例步骤](SKILL.md)

割接前后要按设备核对时，把两阶段的日志放入各自的目录，分别准备本地采集索引。每个入选的文件对应一行，`file` 填含扩展名的原文件名。为设备设置稳定的非敏感代号 `device_id`，同一设备在前后两批使用同一代号，每批内只出现一次。两批沿用同一变更代号 `change_id`，每批的 `phase` 统一为 `pre` 或 `post`。代号使用 1 至 64 个 ASCII 字母、数字、下划线或短横线，以字母或数字开头。`captured_at` 填实际采集时刻和时区。原文件名与代号的对照仅保存在本地输入索引。[采集索引示例](assets/capture-index-example.csv)

在技能目录运行下列命令。输出 `review-pre.zip` 的成员仍采用匿名文件名。旁边的 `review-pre_manifest.csv` 会多出设备、变更、阶段和采集时间四列，供获准的后续分析核对。省略 `--capture-index` 时，继续生成原有五列清单。

```sh
python scripts/collect_and_pack.py pack-o3 --input-dir reviewed-pre --capture-index pre-index.csv --output review-pre.zip
```

## 使用案例

```text
用 huawei-netops-collector 把 reviewed-captures 里两份已人工审阅的合成交换机运行状态日志打成 review.zip，返回文件数和校验清单。只处理这个目录，不连接设备或上传。
```

打开输出后应看到两个位于 ZIP 顶层的匿名 .txt 文件，另有单独的 CSV 记录每个内容摘要和脱敏行数。原始日志保留在提供者指定的位置。
