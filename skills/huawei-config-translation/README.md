# 华为网络配置翻译与割接差异审查

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

`huawei-config-translation` 适用于将旧设备或其他厂商的交换机、路由器、防火墙配置迁移到华为 VRP 或云杉平台。在线翻译使用华为 O3 的「企业网络配置翻译@eN Master」。如果手里已有导出包，也可以离线审查目标配置和对照表，找出未译命令、接口占位符和疑似改变业务行为的译文。源厂商、设备类型和版本共同决定支持范围。[厂商与特性支持矩阵](references/vendor-support-matrix.md)

## 如何使用

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py --offline`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。只有选用 Ego Lite 时才改用 `--skip-network` 检查版本。仅在获准检查华为站点连通性时才省略这两个参数。

1. 在对话中点名技能，说明希望「准备迁移」「在 O3 翻译」还是「只审已有译文」。给出源厂商、设备类型、源和目标系统版本，以及用户核准的脱敏配置副本。准备阶段可先用示例，端口映射未知时列作待确认项。[需求采集表](assets/translation-intake-template.md)
2. **在线翻译**需要有此工具运行权限的华为 Uniportal / O3 账号。普通浏览器可手动操作，客户端支持时也可以交给 Agent 操作已授权的步骤。先明确站点、项目、允许上传的文件及创建、启动、导出等具体操作。用户本人在官方页面完成登录、验证、数据声明与条款确认，按要求提交客户授权书，并确认上传提示。密码、验证码、导出口令与私钥只在其对应的官方界面或本地工具中处理。客户数据使用脱敏副本，清理云端项目需有单独、明确的删除指示及目标。[浏览器操作参考](references/browser-automation-pitfalls.md)
3. **离线初审**只需 Python 3.8 或以上及其标准库，已有译文可直接审查。在本技能目录中，用本机 Python 启动器运行下面的命令，将文件名换成已脱敏的本地副本。没有 Python 时可用文本编辑器和关闭宏的表格软件，按审查指南逐项核对。[导出后审查指南](references/post-translation-review-guide.md)

   ```sh
   python scripts/audit_translation.py "Target-demo.cfg"
   ```

审查器支持目标文本、对照 XLSM、翻译 ZIP 与解压目录。请选择来源和大小已知的文件，目录中仅放授权输入并移除符号链接。可用 `--json` 生成结构化输出，`-o` 请指定新的报告文件名。报告可能包含源配置、译文、工作表原文或本地路径，保存在获准位置，对外分享时只给脱敏摘要。退出码 0 表示脚本完成，应再核对覆盖的文件与工作表、解析提示、未译项和命中项。迁移交付包括配置草案、差异清单与待确认映射，最终由工程师比对源配置并在实验环境验证。[割接差异清单](assets/cutover-diff-report-template.md)

## 使用案例

```text
使用 huawei-config-translation 做一次离线初审。下面是教学用合成片段。
源配置在一个接入口上设置了 access VLAN 20。译后片段：
interface GigabitEthernet0/0/1
 port link-type access
#
请指出译文保留了什么、漏了什么，并给出待核对项和实验验证方法。
```

结果应指出译文保留了接入口模式，缺少源配置明确要求的 VLAN 20 归属。草案可以给出候选命令，同时要求核对目标型号与端口映射，并在实验环境检查端口的缺省 VLAN 和终端连通性。这段材料可直接在对话中检查。

## 目录结构

```text
huawei-config-translation/
├── SKILL.md                                  # Agent 技能主规范（YAML frontmatter + 端到端 5 阶段流程与红线）
├── README.md                                 # 人类阅读版安装、依赖与使用说明
├── UPSTREAM.md                               # 来源与本地改编说明
├── LICENSE                                   # 包内许可文本
├── scripts/
│   ├── check_env.py                          # 零依赖 Python 本地环境预检脚本
│   └── audit_translation.py                  # 零依赖 Python 导出包自动初审脚本（解析 .zip / .xlsm 色标 / 状态符 / 实测 VRP 缺陷）
├── references/
│   ├── vendor-support-matrix.md              # 17 厂商支持矩阵、64 条核心迁移路径、特性盲区、分品牌采集规范与并发上限
│   ├── browser-automation-pitfalls.md        # O3 / GT2021113007 实测 10 大自动化避坑记录与官方 FAQ
│   └── post-translation-review-guide.md      # Phase 4 AI 后处理审查规范：状态符词典、10 类实测缺陷修正与 7 大割接核查维度
└── assets/
    ├── translation-intake-template.md        # Phase 0 前置需求、脱敏与批次采集表
    └── cutover-diff-report-template.md       # 交付物模板：《割接配置翻译差异与人工补全清单》
```

## 安装与部署

### 1. 解压安装

先在普通资料目录中解开并审查单技能包。Windows、macOS 和 Linux 均可使用系统的解压功能；已安装 `unzip` 的环境也可在空资料目录执行下列命令。

```sh
unzip huawei-config-translation.zip
```

检查第一层文件夹为 `huawei-config-translation`，打开后直接可见 `SKILL.md`、`references/` 和 `scripts/`。审查完成后，从支持技能的客户端导入整包，或将这个目录复制到客户端支持的用户或项目技能目录。采用 `~/.agents/skills/` 的客户端可直接在该目录使用；Claude Code 或 Codex 也可按其配置从各自技能目录引用同一份已审副本，支持符号链接时可链接到完整目录。仅使用聊天窗口时，附上指令、对应参考资料和脱敏输入即可。

### 2. 本地环境预检

在本技能目录运行以下命令，只检查本地工具。Windows 可把 `python` 换成 `py -3`，macOS 或 Linux 可换成 `python3`。

```sh
python scripts/check_env.py --skip-network
```

需要核对华为站点的 HTTPS 连通性时，去掉 `--skip-network`。预检的 `REQ` 是配套自动化环境的要求；未安装 `ego-browser` 时可用普通浏览器按本文流程操作。收到 HTTP 响应只表明站点可达，账号权限要在官方页面核实。

| 使用方式 | 所需组件或资料 | 用途 |
| --- | --- | --- |
| 在线建项与翻译 | 支持 HTTPS 的浏览器、具备 eN Master 运行权限的华为账号 | 经本人完成 O3、Uniportal 及工作台所需确认后，在授权项目内翻译 |
| 已授权的浏览器自动化 | 具备 iframe、上传、下载及用户接管能力的客户端；配套预检检查 `ego-browser` | 操作非敏感步骤；用户自行处理登录、条款及数据声明 |
| 离线初审 | Python 3.8 或以上，使用标准库 | 读取合成或脱敏的目标文本、翻译 ZIP 或对照工作簿 |
| 访谈、人工复核和归档 | 技能内置四轮访谈；按需使用 Excel、WPS、LibreOffice、VS Code 或 Beyond Compare | 分析差异时保持工作簿宏关闭。项目需要归档二进制材料时，可在获准的受控位置使用 Git LFS |

## 整体 5 阶段工作流

1. **环境预检**。确认源文件、目标型号、软件版本以及本次采用的浏览器或本地审查方式。已有导出包可直接进入导出后审查。
2. **Phase 0 · 前置访谈、脱敏与分批**。按项目与数据授权、源和目标平台、文件与批次、导出与加固偏好四轮补齐缺项。核对文件编码、行数、分页符、客户标识及密钥脱敏；按工具所用引擎核对并发上限（上游记录 IPMaster 2.0 / UMC 1.0 为 9 个任务，GNEEC / 云杉为 10 个）。防火墙任务同时确认安全域与端口映射。记录获准的站点、项目、文件代号和操作。
3. **Phase 1–2 · 登录与建项**。用户在选定的华为 O3 站点登录、判断数据类别并亲自处理所需声明和条款，再进入「企业网络配置翻译@eN Master」（`GT2021113007`）工作台。检查新页签、业务 iframe 和浮层，确认正在已授权的目标项目内操作。
4. **Phase 3 · 翻译、比对与导出**。核对脱敏文件与实际目标，由用户确认官方上传警示。选择源厂商、设备类型、目标 VRP 或云杉版本，必要时导入已核准的防火墙映射。只启动指定任务。查看对比页的成功数、未识别项、暂不支持项及需确认项。上游流程中冷启动约 3–5 分钟，以实际状态为准。按选定保护方式，将指定 `Translation Result-<Timestamp>.zip` 另存到授权位置。
5. **Phase 4 · 初审、补译与验证**。核对目标 CLI 中的六类状态符、Compare 工作簿的色标、备注和专家提示，再按物理接口、二层、三层、安全策略、高可用、管理面和官方文档核验七个维度人工复核。重点检查网关接口状态是否反转、Access 口 VLAN 是否丢失、Trunk 与 Eth-Trunk 语法、ACL 方向及不可移植的密码密文。输出 `Target-<Hostname>-reviewed.cfg` 草案和《割接配置翻译差异与人工补全清单》，标出所有待确认决定并安排实验验证。

## 独立使用内置审查脚本

下面示例在本技能目录运行，使用已经脱敏、来源和大小已知的本地输入。每条示例独立使用，输出位置应选在获准保存报告的本地目录。

```sh
python scripts/audit_translation.py "Translation Result-demo.zip"
python scripts/audit_translation.py "Compare-demo_compareResult.xlsm" --json
python scripts/audit_translation.py "Target-demo.cfg" -o "demo-audit-new.md"
```

报告中先核对文件名和工作表是否齐全，特别留意「找不到转换结果工作表」等解析提示。随后核对 CLI 中的 `****`、`@@@@`、`====`、`@@==`、`===>` 和 `$$INPUT`，以及工作簿里黄、青、橘、紫和白底人工判断行。灰色忽略项也应抽检。无论是否有发现，脚本正常生成报告都可能返回 0。

## 关键安全与合规提醒

- 原始译文与已清理的配置均需结合源配置、具体设备版本及业务目标核对。正式割接另行审批，在实验环境验证端口映射、VLAN、路由与业务连通性。
- 客户数据分类由有权人员据实判断。授权文件、导出密码和生产凭据使用项目规定的受控渠道。在实验及交付草案中为实际密钥保留占位符，现场由管理员完成轮换；按目标设备能力验证 SNMPv3 与 SSH 管理设置。
- ZIP、XLSM、修订稿以及含源行的审查报告按客户资料管理。线上项目的停止或删除需明确指定目标；分享报告前先移除来源文件路径和敏感原文。
