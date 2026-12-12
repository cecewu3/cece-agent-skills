# 华为 LLD 表格校验与配置草案生成

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

基于 [Agent Skills 规范](https://agentskills.io/specification) 编写的**华为 Excel LLD 冲突校验与批量 VRP / 云杉（YunShan）配置及 ZTP 开局脚本生成 Skill**。纯标准库 Python 实现，无需安装 `openpyxl`/`pandas` 或重新跑一遍云端 eN Master 向导，即可将客户二次修改后的 `.xlsx` 或 CSV LLD 表格直接转换为加固后的每设备 `.cfg`、`ztp-manifest.csv`（含 SHA256）与物理跳线标签表 `port-labels.csv`。

## 如何使用

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

提供脱敏且仅含值的 .xlsx 工作簿或 CSV 目录，说明平台、管理 VLAN、地址与端口映射。先运行 `--validate-only`，再指定尚不存在的新目录生成草案；已有目录和文件不会覆盖。无需设备账号、线上会话或第三方 Python 包。仅能聊天时，按下文的四张表逐项检查，标记还需工具验证的字段。

每台设备产生本地配置草案，另有带 SHA256 的 ZTP 映射、跳线标签和生成报告。核对设备总数、每个主机名与 SN 对应的草案、哈希与接口映射。生成和校验不赋予上线许可。授权工程师核对平台版本、隔离验证并据变更审批处理凭据、发布或设备下发。

### 地址与图纸交接

地址规划工具给出的 `VLANs.csv` 只含网关行。先将核实后的变更合入完整 LLD 副本，保留设备、二层 VLAN 和中继等信息，再用 `python3 scripts/lld_to_cfg.py 副本目录 --validate-only`。同一设备下不同 VLAN 网关网段重叠、常规子网网关占用网络或广播地址时停止。同一输入未区分 VRF，独立路由域分开核查。已有 `port-labels.csv` 可交 `huawei-network-topology` 绘制设计图，无须为画图重新生成配置。

## 使用案例

```text
使用 huawei-lld-to-config 检查一个课堂 LLD。Devices 表的主机名分别为 SW-DEMO-A 和 SW-DEMO-B，二者管理 VLAN 都是 99，管理 IP 都填了 192.0.2.10/24。
这次只核查冲突，给出修正建议，不生成也不下发配置。
```

结果应指出两行管理地址重复，并给出核对地址分配表的方法。修改成已确认的唯一地址、重新通过校验后，才适合另行生成本地草案。

---

## 目录结构

```text
huawei-lld-to-config/
├── SKILL.md                                     # Agent 技能主规范（冲突门禁、默认安全加固与批量渲染流程）
├── README.md                                    # 人类阅读版安装与使用说明
├── scripts/
│   ├── check_env.py                             # 零依赖 Python 本地环境与 LLD 文件预检脚本
│   └── lld_to_cfg.py                            # 零依赖 .xlsx/CSV LLD 冲突校验与批量 VRP5/VRP8/云杉配置生成引擎
├── references/
│   ├── lld-schema-and-mapping.md                # 标准工作表与中英文列名映射、O3 LLD 转换及 VRP5/VRP8 语法差异
│   └── ztp-and-staging-guide.md                 # DHCP Option 148 / USB ZTP 开局流程与安全审计门禁
└── assets/
    └── lld-input-spec-template.md               # LLD 输入表格规范与示例行
```

---

## 安装与部署

先在临时资料目录解包并完成审查，再用客户端支持的方式导入整个技能目录。下面的安装片段适用于支持相应路径与软链接的 Linux/macOS 客户端。Windows 也可用文件管理器解压，将已审的完整目录放入客户端约定位置。Python 命令可按本机安装替换为 `python` 或 `py -3`。

```bash
unzip huawei-lld-to-config.zip -d ~/.agents/skills/
ln -s ~/.agents/skills/huawei-lld-to-config ~/.claude/skills/huawei-lld-to-config
```

### 常用命令示例

```bash
# 1. 一键生成标准 CSV 模板供填写
python3 ~/.agents/skills/huawei-lld-to-config/scripts/lld_to_cfg.py --init-template /tmp/my_lld/

# 2. 仅校验 Excel/CSV LLD 是否存在 IP 冲突、非法 VLAN 或端口重复
python3 ~/.agents/skills/huawei-lld-to-config/scripts/lld_to_cfg.py /path/to/Project_LLD.xlsx --validate-only

# 3. 批量生成加固配置、ZTP 清单与跳线标签表
python3 ~/.agents/skills/huawei-lld-to-config/scripts/lld_to_cfg.py /path/to/Project_LLD.xlsx \
  --out-dir /path/to/99_Temp/generated_cfgs/ \
  --ntp-server 192.0.2.100 --syslog-server 192.0.2.101
```
