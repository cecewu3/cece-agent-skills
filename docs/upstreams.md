# 第三方原版与更新检查

从[来源索引](../SOURCES.md)打开中文指南，按[原版安装流程](../INSTALL.md#upstream)取回候选。仓库只保存来源、说明和独立审查工具。第三方指令、脚本、插件和许可证保留作者原样，不随本仓库打包。旧改编版保留在 [v1.7.0](https://github.com/cecewu3/cece-agent-skills/releases/tag/v1.7.0)。自研技能和华为 Stack 仍在本仓库维护。

## 固定版本

[清单](../upstreams.json)按 GitHub 仓库记录所有者、数字 ID、40 位提交、观察渠道和路径。固定提交是可复核的来源，不能单独证明内容安全。以 pstack 为例，观察 `pstack/` 和 `harness/pstack/`，按客户端选择其中一个原版。OpenAI check-skills 和 Cisco CLI 为外部工具，仅跟踪来源。部分技能还需要其他技能、授权或独立运行环境，详见各自中文说明。

<a id="holds"></a>

## 原版安装前复核

初筛 23 组原版均未命中当时的已知投毒特征。Cisco CLI 2.3.2（balanced）与本地检查器检查了 148 个技能目录，含重复依赖和两个客户端的同名技能。以下 9 个目录触发了 65 条高危或严重告警。逐项只读核对代码后，7 个目录的 61 条告警可在限定条件下接受，另外 2 个目录的 4 条告警仅在[受控隔离操作](../INSTALL.md#isolated)内放行。首次审查为只读静态分析，之后用合成材料在 Linux 容器中验证了这两项的指定操作。

| 原版目录 | Linux 目录 SHA-256 前缀 | 告警数 | 结论与使用条件 |
| --- | --- | ---: | --- |
| Cursor · poteto-mode | `0012cb06bcbd` | 6 | 条件放行。监视 PR 前核实 GitHub 权限、Bun 和依赖安装授权。 |
| Claude Code · poteto-mode | `e002f395a9f1` | 6 | 条件放行。另核对 Claude Code 适配说明及实际工具权限。 |
| Cursor · statechart | `7653bb48612e` | 15 | 条件放行。只处理可信规格、Lean 工程与已审视图模块。 |
| Claude Code · statechart | `7653bb48612e` | 15 | 条件放行。相同代码，单独绑定 Claude Code 整包。 |
| brainstorming | `4ce119fc4c92` | 1 | 条件放行。视觉助手需事先授权，仅使用默认启动器及本机回环地址。 |
| arch-diagram | `369853a9300f` | 3 | 条件放行。使用可信浏览器、ffmpeg 和已审本地 HTML，录制时独占本机调试环境。 |
| skill-scanner | `6e60ed367f78` | 15 | 条件放行。使用已审依赖。隔离待审材料，拒绝链接，检测样例只作为数据。 |
| skill-creator | `c48659384820` | 1 | **仅限隔离运行**。只校验入口和生成静态报告，关闭动态预览路径。 |
| docx | `37b372f597ce` | 3 | **仅限隔离运行**。文档校验、接受修订、导出 PDF 均使用独立临时目录。 |

### 复核依据

- **pstack**　[Cursor](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack) 和 [Claude Code](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/harness/pstack/claude-code) 的 `poteto-mode` 只有入口说明不同。`scripts/bootstrap.ts` 第 35、54 行按锁文件安装 Bun 依赖并重启工具。`scripts/watch-pr/github.ts` 用参数列表启动 GitHub CLI 查询 PR，另三处来自同目录的回归测试。依赖安装与持续监视须单独获准。
- **statechart**　两版目录摘要相同。每版 11 条动态求值告警对应 `scripts/pipeline.ts` 第 57 行的图表编译函数、调用方与测试辅助函数。另 4 条来自启动工具链、工作进程和清理进程组的模块。注意 `scripts/worker.ts` 第 22、41 行确实会导入可选的视图模块，`scripts/run.ts` 第 195 行可能安装工具，运行前必须确认来源和权限。
- **[brainstorming](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/brainstorming/scripts/server.cjs#L530-L548)**　可视化助手在用户选择打开后启动浏览器。默认启动器按参数传递 URL。自定义 `BRAINSTORM_OPEN_CMD` 会执行环境指定的命令，此用法不在放行范围。
- **[arch-diagram](https://github.com/bassnova42/arch-diagram-skill/blob/0fccfd4e4cf20a91a3041b53a8e5fd3a93d0bc0d/skills/arch-diagram/scripts/export.mjs#L57-L96)**　`export.mjs` 和 `lib.mjs` 用 Chrome 渲染、ffmpeg 比较画面和编码。录制通过本机回环地址连接浏览器调试端口。仅对用户指定的可信内容使用。
- **[skill-scanner](https://github.com/getsentry/skills/tree/a582c51ee29d0f35e6ac321340796f77d43da733/skills/skill-scanner)**　13 条出自提示注入检测样例。入口第 139 行是要求检查下载风险的文字。`scripts/scan_skill.py` 第 475 行遍历候选内 PNG 检查元数据。该处未见外发动作。运行时的 PyYAML 依赖须另行核实。
- **[skill-creator](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/skill-creator/eval-viewer/generate_review.py#L288-L304)**　动态预览在第 440 行调用端口清理函数，按端口查找进程后直接发送终止信号，没有核对进程归属。静态导出分支会提前返回，但安装整个技能无法保证只走该分支。
- **[docx](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/docx/scripts)**　入口第 47、53 行附近是编辑和解包说明。`accept_changes.py` 第 99 行启动 LibreOffice 初始化，符合正常用途。但同文件第 91–96 行可复用已有宏，`office/soffice.py` 第 38、146–154 行在受限环境可能复用临时动态库。固定包摘要不能覆盖这些运行时文件。隔离入口为每次操作新建空的临时文件系统，不能复用宿主或上一次任务的文件。

### 放行边界

[复核记录](../scripts/upstream-reviews.json)仅由可信副本读取。完整扫描时匹配固定仓库、提交、路径、目录摘要、Cisco 版本和每一条高危或严重告警的级别、规则、文件、行号与次数。Windows 单列不含 Unix 执行位的预期摘要。pstack 还需匹配对应客户端整包摘要，禁止用该记录单装子技能。原始告警仍保留在报告中。无匹配记录时执行常规阻断规则。已知投毒特征、扫描错误、覆盖缺口仍会阻断。

**仅限隔离运行** 的两个原版使用独立的 `isolated_only` 记录。通用安装入口不会读取它作为放行依据。`blocked` 仍阻止普通取回。专用命令在本机重取和全量扫描，要求目录摘要和原始高危告警完全匹配，随后才运行允许的操作。缺少隔离能力时拒绝执行。上游更新需重新审核、测试并同步隔离记录。

其余项目的条件放行允许进入[安装前复核](../INSTALL.md#upstream)。脚本不强制控制运行时的工具和权限，使用者需核实上述条件。不会自动安装，也不会代替用户批准联网、进程操作或外部写入。上游换版时移除过期记录，重新复核。暂停普通取回的项目仍会检查新版本。

## 检查更新

本地需 Python 3.9+ 和已登录的 GitHub CLI。以下命令只读 GitHub 元数据，不会下载并运行上游代码。

```sh
python3 -I -B scripts/check_upstreams.py
```

[GitHub Actions](../.github/workflows/check-upstreams.yml) 合入默认分支后每天北京时间 09:23 计划检查，实际启动时间可能延后。也可在 Actions → Check upstreams → Run workflow 选择 main。手动运行默认只读，勾选 `open_pr` 才请求草稿。

- 按路径比较文件对象、增删和模式变化，包含共享依赖及根目录许可文件。Cisco 跟踪正式 Release，其余来源跟踪 main。身份变化、固定路径失效、树不完整或接口失败时停止创建草稿，排查后重跑。
- 有变化时查看运行摘要。每个来源表格最多列 100 条，完整范围以两次提交的文件树为准。定时运行尝试创建一份草稿 PR，只写 `docs/upstream-review.md`。不会修改固定清单、安装技能、执行候选代码、合并或发版。
- 已有待审草稿时新变化显示在摘要里。关闭或合并后相同差异不会重复开 PR。仅合并报告不会升级版本。
- 自动建 PR 需要仓库允许 GitHub Actions 创建拉取请求。若权限受限，请保留检查结果，按日志中的比较链接核对报告分支，或在独立分支手工整理。无需向脚本提供个人令牌。

## 采用或拒绝一次更新

1. 核对作者、仓库 ID、候选提交、许可和变更文件，特别留意外部请求、自动启动、隐藏指令、依赖变化和新脚本。文件名及内容均视作不可信输入。仅审查一个仓库时也要覆盖该仓库共用固定提交的所有条目。
2. 在隔离的工作副本中只调整 `upstreams.json` 对应的 `base`、[来源索引](../SOURCES.md)与相关指南的提交链接。检查路径、客户端适配和依赖是否仍成立，必要时更新中文用法。不可自动信任来源迁移。
3. 通过可信的 [prepare_upstream.py](../scripts/prepare_upstream.py) 按新提交重取普通原版，隔离项在独立审查后用专用命令验证，pstack 两个客户端都要核对。对仅参考的工具独立核实官方分发版本。审查脚本、联网、读写、子代理、依赖及人工授权边界。扫描阻断或检查不完整时保留原固定版本并记录原因，等上游修复后重查。若旧版本也有风险，立即暂停使用。
4. 在 PR 记录复核结论、提交号、目录摘要和未覆盖项。运行 `python3 -m unittest discover -s tests -v` 和只读更新检查，核实 CI 后由维护者决定是否合并。已安装的副本需单独复核后更新。

## 安全边界

完整提交和 Git 对象校验用于防止内容漂移。已知投毒特征、Cisco 与本地静态检查仍可能漏报或误报，不能保证上游账号、安装依赖、运行时下载和外部服务安全。插件根目录的脚本、自动化和配置必须另外人工检查。第三方市场、在线安装器和手动复制不会自动强制执行本仓库的审查步骤。
