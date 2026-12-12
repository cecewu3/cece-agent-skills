# 华为设备升级评估与回退预案

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

基于 [Agent Skills 规范](https://agentskills.io/specification) 编写的**华为网络设备版本升级评估、就绪预检与平滑升级 SOP Skill**。内置零依赖 Python 升级就绪预检脚本（自动核查 Flash 剩余空间、启动配置一致性、单板/电源/风扇健康度与高可用同步状态），并覆盖单机、框式双主控 ISSU、iStack、CSS、M-LAG、USG HRP 及 AC+AP 7 大拓扑的标准化升级与回退方案。

## 如何使用

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

提供准确的型号、当前/目标版本、实际镜像大小、拓扑和已脱敏的本地采集副本。用 `--image-size-mb` 指定镜像大小，按实际情况使用 `--topology standalone` 或 `--topology ha`。离线工具只审阅日志，不连接设备。单机证据完整、已识别规则未发现异常时可给出 GO 建议；缺采集项、需要核对拓扑或存在告警时给 HOLD，发现硬件、空间或启动配置阻断项时给 NO-GO。HA 的成员完整性和同步状态须由工程师复核。退出 0 表示已覆盖的离线项目通过，3 表示 HOLD 或 NO-GO，1/2 表示输入或调用失败。

Agent 可给出缺项、版本核验清单及升级和回退草案。授权负责人核实发布说明、镜像签名、备份、回退窗口与业务验证后，另行决定正式放行；上传镜像、重启、倒换及回退由获授权人员执行。只有聊天功能时，可手工对照本文模板审阅脱敏摘录。

## 使用案例

```text
使用 huawei-device-upgrade 审阅合成的升级记录，只做离线评估。单台教学设备，镜像 100 MB，日志显示 Flash 总量 1024 MB，剩余 90 MB，其他状态未采集。
请列出空间门槛、阻断项与需补采的证据，输出升级建议。
```

按默认 1.2 倍余量，镜像至少需要 120 MB，90 MB 触发 NO-GO。报告还应要求补充当前及下次启动软件/配置、运行版本和设备健康记录。

---

## 目录结构

```text
huawei-device-upgrade/
├── SKILL.md                                     # Agent 技能主规范（YAML frontmatter + 4 阶段升级评估与安全门禁）
├── README.md                                    # 人类阅读版安装与使用说明
├── scripts/
│   ├── check_env.py                             # 零依赖 Python 本地环境与升级前采集包预检脚本
│   └── check_upgrade_readiness.py               # 零依赖 Python 升级前就绪度审查脚本（Go / No-Go 判定）
├── references/
│   ├── ha-upgrade-playbooks.md                  # 7 大拓扑（单机/ISSU/iStack/CSS/M-LAG/HRP/AC+AP）分步升级与回退手册
│   └── version-path-and-verification.md         # 推荐版本、过渡版本路径、补丁/BootROM 核查与数字签名校验指南
└── assets/
    ├── upgrade-intake-template.md               # Phase 0 升级需求与约束采集表
    └── upgrade-plan-template.md                 # 交付物模板：《华为网络设备版本升级实施方案与回退预案》
```

---

## 安装与部署

先在临时资料目录解包并完成审查，再用客户端支持的方式导入整个技能目录。下面的安装片段适用于支持相应路径与软链接的 Linux/macOS 客户端。Windows 也可用文件管理器解压，将已审的完整目录放入客户端约定位置。Python 命令可按本机安装替换为 `python` 或 `py -3`。

```bash
unzip huawei-device-upgrade.zip -d ~/.agents/skills/
ln -s ~/.agents/skills/huawei-device-upgrade ~/.claude/skills/huawei-device-upgrade
```

### 本地预检与升级就绪扫描

```bash
# 环境检查
python3 ~/.agents/skills/huawei-device-upgrade/scripts/check_env.py

# 对升级前采集日志执行 Go / No-Go 就绪审查（例如目标 .cc 镜像大小 280 MB）
python3 ~/.agents/skills/huawei-device-upgrade/scripts/check_upgrade_readiness.py /path/to/pre_upgrade_logs/ \
  --image-size-mb 280 \
  -o upgrade_readiness.md
```

---

## 核心安全红线

- **严禁编造推荐版本与过渡路径**：目标版本、补丁与跨版本跳级要求必须经 `huawei-datacom-advisor` 及华为官方 Release Notes / 升级指导书核实，无法核实时明确标注 `[待人工核对]`；
- **空间与配置硬门禁**：任一主控/成员槽位 Flash 剩余空间不足目标包 `1.2` 倍、或当前运行配置未保存/与下次启动配置不一致时，已识别的空间不足、启动配置为空或文件名不一致时建议 **NO-GO**，证据未取得时建议 **HOLD**；
- **升级后闭环**：升级完成后建议立即调用 `huawei-cutover-and-diff` 执行升级前后现网状态比对。
