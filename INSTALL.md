# 安装与调用

从[首页分类表](README.md#按用途查找技能)选择技能。链接指向 `skills/` 的是本仓库技能，按下文审查同一版本的源码或 Release 包。链接指向 `docs/upstream/` 的是[第三方原版](#upstream)，包括 [pstack](#pstack)，只提供中文用法与固定来源。历史版本 [v1.7.0](https://github.com/cecewu3/cece-agent-skills/releases/tag/v1.7.0) 的第三方 ZIP 是旧改编版。已有安装不会被自动替换，迁移时先备份，避免同时启用同名版本。

## 先审查再安装

**固定来源和版本。** 确认仓库所有者和版本，把下载内容放到所有客户端的自动发现目录之外。以 [v1.7.0 的 study-notion-skill.zip](https://github.com/cecewu3/cece-agent-skills/releases/download/v1.7.0/study-notion-skill.zip) 为例，在下载目录对比以下两行命令输出的 SHA-256。第一行用 GitHub CLI 读取发布记录，第二行计算本地文件摘要。摘要缺失或不一致时暂停安装，先核实来源。摘要一致仅能确认文件与发布记录相符。

```sh
gh api repos/cecewu3/cece-agent-skills/releases/tags/v1.7.0 --jq '.assets[] | select(.name=="study-notion-skill.zip") | .digest'
python3 -I -c "import hashlib, pathlib; print('sha256:' + hashlib.sha256(pathlib.Path('study-notion-skill.zip').read_bytes()).hexdigest())"
```

**离线初筛。** 用安全的解压工具解开 ZIP。让 Agent 从另一个可信项目开始审查，使用独立取得并核对过的[审查脚本](scripts/review_install.py)。示例中的 v1.7.0 仅用作待审包，旧版脚本不含此选项。请替换路径，Windows 可将 `python3` 换为 `py -3`。单技能传入包含 `SKILL.md` 的目录，整套插件传入解压根目录，覆盖隐藏文件和技能目录之外的辅助脚本。

```sh
python3 -I /trusted/cece-agent-skills/scripts/review_install.py /staging/study-notion-skill --supply-chain-only
```

此模式仅使用 Python 标准库，不联网、不执行候选代码、不安装。规则参考 [JFrog 的 LeaderboardCoup 调查](https://github.com/jfrog/research/blob/1b7570a43458d278bd25b74214512b0b795c983b/post/leaderboardcoup-skills-sh-campaign-windows-infostealer.md#iocs)，检查已知文件哈希、主机、加载指令和脚本特征。按仓库策略，随包附带的 `node_modules` 文件和 npm 的 `preinstall`、`install`、`postinstall`、`prepare` 钩子也会阻断，命中策略不等于确认恶意。

| 结果 | 下一步 |
| --- | --- |
| `NO_INDICATORS`（0） | 未命中当前规则。继续检查技能权限与行为，整套插件还要复核插件配置、命令和每个子技能。 |
| `BLOCKED`（1） | 停止安装，隔离候选，按报告中的规则和相对路径核实来源。 |
| `ERROR`（2） | 检查未完成。解决文件格式、链接、大小等问题后重新检查。 |

以下单技能审查和受控安装都会自动执行初筛，已有审批摘要也不能跳过。整套插件没有自动安装入口。

**第一次准备工具。** 从你信任的版本取得本仓库的完整副本，核对[审查脚本](scripts/review_install.py)和随附的[静态检查器](scripts/local_review/)。这份副本与待审技能分别存放。在独立 Python 环境安装 Cisco CLI，下面以已配置的 pipx 为例。安装依赖需要网络，基础扫描在本地进行。受控安装还需要支持 `gh skill install --from-local` 的 GitHub CLI。

```sh
pipx install --python python3.12 "cisco-ai-skill-scanner==2.3.2"
```

**检查候选。** 在准备安装技能的目标项目中执行下面的命令。将脚本和候选路径换成本机的路径。在 Windows 可用 `py -3` 运行脚本，并为 pipx 指定本机已有的 Python 3.12 解释器路径；Linux 和 macOS 可使用 `python3`。扫描器位于 PATH 之外时，用 `--scanner` 指定可信 CLI 的绝对路径。

```sh
python -I /trusted/cece-agent-skills/scripts/review_install.py /staging/example-skill
```

先看静态检查列出的文件和位置，再让审查者结合授权范围给出结论。可使用[中文复核指南](docs/upstream/check-skills-zh.md)或已启用的 OpenAI 官方 `check-skills`。例如，查询用的 Skill 要写全局配置，就应说明具体用途、改动位置和原因。权限超出需求时停止使用，等待作者提供合适版本。缺失文件、未检查的内容及扫描失败要单列。云端 Agent 复核时，提交给模型的文件内容受该客户端的数据设置约束。

**安装已复核的版本。** 确认复核结论为 `PASS` 后，把该次审查的目录摘要填入下方命令。这个摘要绑定技能内容，和下载 ZIP 本身的哈希有区别。安装入口会再次检查临时快照，并使用同一份快照调用 GitHub CLI。以后更新时重新审查新版本。

```sh
python -I /trusted/cece-agent-skills/scripts/review_install.py /staging/example-skill --install --agent codex --scope project --reviewed-sha256 REVIEWED_SHA256
```

本仓库只能阻断经受控入口发起的安装。手动复制、网页上传、插件市场、`npx skills add` 和直接执行 `gh skill install` 都不会自动调用此脚本。需要确保内容与审查时一致时，使用受控入口或导入同一份已审材料，避免再次在线拉取。

通过受控入口安装 `huawei-network-stack` 后，`INSTALLED` 报告中的 `browser_setup` 会给出浏览器选择指引。[浏览器设置](skills/huawei-network-stack/references/browser-setup.md)

自动检查与语义复核有不同的覆盖范围。例如，含 DWG 或 XLS 二进制夹具的技能可能通过 Cisco 的高危阈值，但本地文本检查仍会将夹具列为未覆盖，受控入口此时会暂停。先取得能独立核实的材料，或由维护者提供可完整检查的变体，再为新快照复核。仅持有摘要不能消除覆盖缺口。

<a id="upstream"></a>

## 第三方原版

**docx 和 skill-creator** 请直接使用[隔离运行入口](#isolated)。其他第三方原版按下列流程复核。

准备 Git、Python 3.9+ 和[上文的 Cisco CLI](#先审查再安装)，确认可信的 `skill-scanner` 在 PATH 中，系统临时目录位于客户端自动发现范围之外。在可信的本仓库副本根目录运行，Windows 可以用 `py -3`。示例会取回 grill-me 和配套的 grilling。

```sh
python3 -I scripts/prepare_upstream.py grill-me
```

1. 从[固定清单](upstreams.json)指定的 GitHub 仓库和完整提交取出原始文件，核验 Git 对象和文件路径。不会检出工作树、运行作者脚本、自动安装或更改原版。
2. 对完整目录初筛，再逐个扫描其中的 Skill。遇到未获复核放行的高危告警、覆盖不全或检查出错时停止并清理本次暂存，整组暂停。不要删文件、改指令或改用在线安装绕过检查。
3. 成功仅表示 `REVIEW_REQUIRED`。在命令最后给出的临时目录**只读复核**所有指令、脚本、联网、依赖及授权。单独检查自动运行、动态下载和涉及凭据的操作。依赖或权限无法核实时暂停。复核通过后，按[受控安装](#先审查再安装)分别使用各自的目录与摘要，保留原始结构。完成后清理临时副本。

**报告中出现 `conditional_review` 时**，先核对[逐项条件](docs/upstreams.md#holds)。准备脚本自动使用 `--upstream` 匹配可信记录。单独复扫和受控安装有条件放行的独立技能时也要加该参数。普通扫描和 CI 保留原始高危结论。只有在条件满足、人工复核通过后，才能执行下例第二条命令。将示例路径和摘要替换为实际值。

```sh
python3 -I /trusted/cece-agent-skills/scripts/review_install.py /staging/brainstorming --upstream
python3 -I /trusted/cece-agent-skills/scripts/review_install.py /staging/brainstorming --upstream --install --agent codex --scope project --reviewed-sha256 REVIEWED_SHA256
```

[OpenAI check-skills](docs/upstream/check-skills-zh.md) 和 [Cisco CLI](docs/upstream/cisco-skill-scanner.md) 使用各自官方渠道，清单中的版本用于对照。检查实际版本和权限后再使用，不通过本脚本安装。其他工具和额外依赖也须单独确认来源与版本。

<a id="isolated"></a>

## docx 和 skill-creator 的隔离运行

这两个原版只通过 [run_isolated.py](scripts/run_isolated.py) 调用。无需把原版放入 Agent 技能目录。普通取回、受控安装和原始扫描仍会阻断。若客户端只支持上传 Skill ZIP，无法提供这里的隔离保证。已安装的旧副本不受此工具控制。

### 准备环境

在可信副本的仓库根目录运行，准备 Git、Python 3.9+、[Cisco CLI 2.3.2](#先审查再安装) 和本机 Docker Engine 或 Docker Desktop。切换至 Linux 容器和本机 Docker context，清除 `DOCKER_HOST` 覆盖。Windows 可用 `py -3` 替代 `python3`。没有本机容器服务时停止，不回退到宿主机执行。

首次准备镜像需要联网下载固定摘要的 Debian 基础镜像和 Debian 签名仓库中的 Python、LibreOffice、字体等软件包。系统软件包按构建时的软件源解析，Docker 会保留镜像缓存。每次任务都需要联网取回固定的官方 Git 提交并在本机扫描，不上传工作文档。构建时只传 [Dockerfile](scripts/isolated/Dockerfile)。

### 选择一项操作

下列示例使用相对路径，请换成实际文件。目标文件须为新文件，父目录须已存在。

```sh
python3 -I scripts/run_isolated.py docx validate proposal.docx validation.txt
python3 -I scripts/run_isolated.py docx pdf proposal.docx preview.pdf
python3 -I scripts/run_isolated.py docx accept-changes draft.docx accepted.docx
python3 -I scripts/run_isolated.py skill-creator validate my-skill/SKILL.md skill-check.txt
python3 -I scripts/run_isolated.py skill-creator static eval-workspace review.html
```

- **Word**　接受修订会生成新副本，使用前请核实所有修订都应被接受。导出后核对中文字体、分页和批注。只接收普通 DOCX，不接受启用宏的格式。文档校验失败时查看文本报告。
- **技能**　校验只读取指定的 `SKILL.md`。静态报告请用独立评估目录，例如 `eval-workspace/case-1/outputs/answer.md`，可在同一级案例目录放 `eval_metadata.json`、`grading.json` 或 `transcript.md`。目录仅放已脱敏的评估材料，勿指向整个仓库。只导出提示、评分和文本结果。外层从官方 `--static` 产物提取数据并生成无脚本的只读 HTML，不含交互反馈、远程资源及二进制附件。不会启动网页服务、清理端口或调用模型。
- **失败处理**　两项 `validate` 正常通过时返回 0。校验不通过时返回非零，报告以 `FAIL` 开头。扫描、运行或环境异常也会返回非零。先核对终端提示，不要把存在输出文件视为通过。

### 安全边界

[固定版本复核](docs/upstreams.md#holds)通过后，每次只给新容器传入本次核验的原版字节和指定输入。容器以非 root 用户运行，禁用外部网络，根文件系统只读，使用独立进程空间和空的内存临时目录。没有宿主目录挂载。容器退出后自动移除。脚本只接受上表操作，不接受任意命令、端口、脚本或附加参数。

运行入口不提供通用的宿主机安装，也不限制手工下载、其他安装器或其他 Agent 的直接执行。请勿把任意客户材料交给未获授权的系统。

<a id="pstack"></a>

## pstack 工程插件

> **两个客户端固定版均有条件放行**。仅在整包及命中记录完全匹配时生效。首次使用前核实工具安装、PR 监视、可信工程和视图模块的授权。[查看检查结果](docs/upstreams.md#holds)

从 [pstack 中文目录](docs/upstream/pstack.md)查找 60 个主技能和 3 个 Benny 自动化技能。按客户端二选一，两个目录都直接来自 Cursor 的固定提交。

```sh
python3 -I scripts/prepare_upstream.py pstack
python3 -I scripts/prepare_upstream.py pstack --claude
```

按[第三方原版](#upstream)复核整组。逐项检查插件清单、代理、辅助脚本、工作流及 Benny 的外部操作。子技能扫描不能覆盖插件的所有行为。仅在整组通过后，用 `review_install.py <插件路径> --supply-chain-only` 重新核对整包摘要，使用同一份完整目录。以下 `./pstack` 指已审查的暂存目录中的插件文件夹。

| 客户端 | 已审原版的加载方式 | 调用示例 |
| --- | --- | --- |
| Cursor | 将完整 `pstack/` 复制到 `~/.cursor/plugins/local/` 后重载窗口 | `/poteto-help 我应该怎样读懂一个新仓库？` |
| Claude Code | `claude --plugin-dir ./pstack` | `/pstack:poteto-mode 只读解释这个项目如何打包。` |

插件内的 [pstack/teach](docs/pstack/teach.md) 讲解实现与设计取舍，[独立 teach](docs/upstream/teach.md) 用于分课学习。不要把插件子目录逐项平铺到同一目录。

<a id="huawei-plugins"></a>

## 华为网络 Stack 整组安装

如果只做一个阶段，例如审计配置，可直接安装 `huawei-config-security-audit.zip`。需要统一入口和全部 19 项专家能力时，在提供整组包的 GitHub Release 的 **Assets** 里下载当前客户端对应的文件。试用 PR 时，下载对应提交的 Actions 产物 `huawei-stack-plugins`，先解开外层 ZIP，再选客户端包。同次安装只需一个客户端包。[正式版本](https://github.com/cecewu3/cece-agent-skills/releases)

解压客户端包，在文件管理器中确认顶层为 `huawei/`，其 `skills/` 下有 20 个同版技能目录。安装前逐项复核技能和宿主配置。从解压目录的上一级操作，下文的 `./huawei` 表示这份已审目录。只支持单技能导入的客户端，可在同版 Release 或 Actions 的 `skill-zips` 中选取单独 ZIP。独立的 `huawei-network-stack.zip` 只安装调度入口。

| 客户端与下载文件 | 从本地加载或安装 | 在客户端核对 |
| --- | --- | --- |
| Claude Code · `huawei-network-stack-claude-plugin.zip` | 依次执行 `claude plugin marketplace add ./huawei` 和 `claude plugin install huawei@cece-huawei`。仅在一次会话中试用时，可从终端执行 `claude --plugin-dir ./huawei`。 | 重新打开会话，输入 `/huawei:skills`，也可直接输入 `/huawei:huawei-network-stack`。[Claude Code 本地市场](https://code.claude.com/docs/en/plugins/create-marketplace) |
| Codex · `huawei-network-stack-codex-plugin.zip` | 使用提供 `codex plugin add` 的版本，依次执行 `codex plugin marketplace add ./huawei` 和 `codex plugin add huawei@cece-huawei-local`。没有相应子命令的版本可按技能安装。 | `codex plugin list` 列出本地市场条目，新会话中点名插件的 `huawei-network-stack`。[Codex 本地插件市场](https://developers.openai.com/plugins/build/plugins) |
| Cursor · `huawei-network-stack-cursor-plugin.zip` | 将解压出的 `huawei/` 整个复制到个人目录 `~/.cursor/plugins/local/`，最终应有 `~/.cursor/plugins/local/huawei/.cursor-plugin/plugin.json`。团队环境须允许本地插件。 | 重启或运行 `Developer: Reload Window`，在插件和技能列表中查找华为入口。[Cursor 插件文档](https://cursor.com/docs/plugins) |
| Gemini CLI · `huawei-network-stack-gemini-plugin.zip` | 终端执行 `gemini extensions install ./huawei`。 | 用 `gemini extensions list` 核对扩展，重启会话后输入 `/huawei:skills`。[Gemini CLI 扩展文档](https://geminicli.com/docs/extensions/reference/) |
| Antigravity CLI · `huawei-network-stack-antigravity-plugin.zip` | 在终端执行 `agy plugin install ./huawei`。 | 用 `agy plugin list` 检查安装结果，在新会话中点名 `huawei-network-stack`。[Antigravity CLI 插件文档](https://antigravity.google/docs/plugins?tab=cli) |
| Pi · `huawei-network-stack-pi-plugin.zip` | 将解压目录放在准备长期保留的位置，从其上级目录运行 `pi install ./huawei`。仅在一个项目启用时，从该项目运行 `pi install --local /path/to/huawei`。 | 用 `pi list` 检查包，再开会话输入 `/skill:huawei-network-stack`。[Pi 包安装文档](https://docs.pi.dev/latest/packages) |
| OpenCode · `huawei-network-stack-opencode-bundle.zip` | 此包是 OpenCode 配置目录，包含 `opencode.json`、命令和技能目录。通过 `OPENCODE_CONFIG_DIR` 指定解压出的 `huawei/` 绝对路径，启动命令见下方。 | 在新会话输入 `/huawei 帮我核对这份配单`，或点名 `huawei-network-stack`。希望沿用已有自定义配置目录时，也可以按技能安装。[OpenCode 技能文档](https://opencode.ai/docs/skills/) |

在要开展工作的项目里启动 OpenCode，把下方路径替换为实际的解压目录。这个变量为本次启动选用配置目录。Windows 示例在新的 PowerShell 窗口中执行，关闭该窗口即可结束这次设置。

```sh
OPENCODE_CONFIG_DIR="/path/to/huawei" opencode
```

```powershell
$env:OPENCODE_CONFIG_DIR = "C:\path\to\huawei"
opencode
```

旧版 18 项整组包曾用 Claude Code 2.1.334、Codex CLI 0.173.0、Gemini CLI 0.72.0、Antigravity CLI 1.5.22、Pi 1.7.0 和 OpenCode 1.19.6 核对整组安装或加载，均识别到当时的全部技能。新版请核对入口和 19 个专家，旧版结果不代表新版桌面实测。Cursor 已校验宿主清单格式，仍待桌面端实测。

### 单独安装园区离线工具

只需要分配网段或绘制物理拓扑时，可以分别安装 `huawei-ip-planning` 和 `huawei-network-topology`。合入默认分支后可以运行下面的命令，单装时仅保留对应名称。

```sh
npx skills add cecewu3/cece-agent-skills --skill huawei-ip-planning huawei-network-topology
```

在 PR 期间可先下载本次 Actions 的 `skill-zips`，复核同名 ZIP 后按客户端方式导入。两项基础操作需要 Python 3.8+，无需 O3。地址表可选 Excel 输出，缺少 openpyxl 时仍可使用 CSV。详见[地址规划](skills/huawei-ip-planning/README.md)及[拓扑绘图](skills/huawei-network-topology/README.md)。

### 选择浏览器方式

客户端识别到 Stack 后，在对话中输入「使用 `huawei-network-stack` 配置浏览器方式」。可以选 `ego-browser`、客户端获准的浏览器、由本人操作官方网页，或仅离线。整套插件、`npx skills add`、手动复制和网页上传都可用这条对话指令。已明确好方式时可以直接说明，首次真正需要在线操作时也能再选。 [四种方式及前置条件](skills/huawei-network-stack/references/browser-setup.md)

从解压目录的上一级操作时，也可以运行已复核的包内向导。Windows 可将 `python3` 换为 `py -3`。它会查找当前环境的 `ego-browser` 命令入口，并提供可以发给 Agent 的提示词。

```sh
python3 ./huawei/skills/huawei-network-stack/scripts/setup_browser.py
```

从单技能 ZIP 或 `npx` 安装时，等客户端的安装命令完成后，在实际的 `huawei-network-stack` 技能目录手动运行 `python3 scripts/setup_browser.py`。

在新会话中可以用这句做离线核对：“请用 huawei-network-stack 说明，手里只有一张华为设备采购清单，应该先调用哪个技能，需要哪些列？”应先指向配单审核 `huawei-boq-review`，并说明需要料号、数量等输入。若只有入口能找到，检查是否误装了单独的调度技能。WLAN Planner 随附合成 DWG 和 XLS 样本，单技能文本检查会把这些样本列为覆盖缺口。受控安装会暂停该成员，整组复核也需记录并处理这项缺口。

<a id="huawei-security-plugins"></a>

## 华为安全 Stack 整组安装

从所选 Release 的 **Assets** 选取 `huawei-security-stack-<客户端>-plugin.zip`，OpenCode 对应 `huawei-security-stack-opencode-bundle.zip`。所选版本还没有安全插件时，下载 [main 对应提交的成功构建](https://github.com/cecewu3/cece-agent-skills/actions/workflows/check-skills.yml?query=branch%3Amain)中的 `huawei-stack-plugins`，解开外层 ZIP 后再选客户端包。解压客户端包后，顶层 `huawei-security/` 中有一个入口与八个同版专家。按仓库的[审查步骤](#先审查再安装)检查技能与插件配置，再从解压目录的上一级操作。

| 客户端 | 安装或加载 | 入口 |
| --- | --- | --- |
| Claude Code | `claude plugin marketplace add ./huawei-security`，然后 `claude plugin install huawei-security@cece-huawei-security` | `/huawei-security:skills` |
| Codex | `codex plugin marketplace add ./huawei-security`，然后 `codex plugin add huawei-security@cece-huawei-security-local` | 从技能列表选择 `huawei-security-stack` |
| Cursor | 将整个 `huawei-security/` 放入 `~/.cursor/plugins/local/`，重载客户端 | `/huawei-security` |
| Gemini CLI | `gemini extensions install ./huawei-security`，新开会话 | `/huawei-security:skills` |
| Antigravity CLI | `agy plugin install ./huawei-security` | 从技能列表选择 `huawei-security-stack` |
| Pi | `pi install ./huawei-security` | `/skill:huawei-security-stack <任务>` |
| OpenCode | 将 `OPENCODE_CONFIG_DIR` 指向解压后的 `huawei-security/` 绝对路径启动 | `/huawei-security <任务>` |

在工作项目里启动 OpenCode，将下面的示例路径换成实际的解压路径。

```sh
OPENCODE_CONFIG_DIR="/path/to/huawei-security" opencode
```

Windows 用户可在新的 PowerShell 窗口执行。

```powershell
$env:OPENCODE_CONFIG_DIR = "C:\path\to\huawei-security"
opencode
```

也可按 [Skills CLI 命令](skills/huawei-security-stack/README.md#如何使用)安装全组或单项技能。用 OpenCode 同时使用两组技能时，可将两组按技能安装到同一个客户端项目，再分别点名两个入口。单独导入 `huawei-security-stack.zip` 时只会装入口。

双向调用需要把相关专家也安装进当前客户端。数通入口遇到准入、USG VPN 等问题时按影响范围调用安全专家。安全入口需要查上联、分支路由、配单或割接时，按需调用数通专家。两边都保留当前任务授权和统一的交接编号。[跨 Stack 交接](skills/huawei-security-stack/references/datacom-handoff.md)

## 华为环境预检

使用本仓库的受控安装器时，成功安装后查看 `environment_check` 中的命令。安装器只给提示，不运行候选包的脚本。通过插件、Skills CLI 或手工复制安装时，没有通用的安装钩子。安装含预检工具的版本后，可以直接告诉 Agent「检查当前华为 Stack 的本地环境，按本次任务列出缺项和可选方案」。在实际的 Agent 运行环境检查，Cloud 与个人电脑需分别确认。

从对应入口的技能目录执行。Windows 可用 `py -3`。以下命令只检查本地文件、Python 和浏览器命令入口，不访问华为站点。

```sh
python3 scripts/check_env.py --inventory --mode detect
```

按实际任务再核对所选专家、浏览器或客户文件生成条件。独立技能可直接按各自 README 预检。旧版本若没有入口预检脚本，按其随包说明操作。[数通预检指南](skills/huawei-network-stack/references/preflight.md) · [安全预检指南](skills/huawei-security-stack/references/preflight.md)

### 环境检查未通过时

两个华为入口使用相同命令。先确认当前任务需要哪部分。在已审核的入口目录选一条预览，Windows 可把 `python3` 换成 `py -3`。

```sh
python3 scripts/setup_env.py --task word --task excel
python3 scripts/setup_env.py --task cad --task issues
python3 scripts/setup_env.py --all --system
```

前两条分别检查客户方案与台账、WLAN 图纸与截图。最后一条预览整套本地工具和适用的系统安装。**预览不会安装软件。** 核对软件源、下载范围和位置后，如同意，在原命令后追加 `--apply 计划摘要`。Python 依赖装进新建的个人虚拟环境，复检后沿用输出的解释器。缺 Python、Ego Lite 或专家技能时先看人工处理项。旧版本请按随包说明处理。

[数通部署指南](skills/huawei-network-stack/references/deployment.md) · [安全部署指南](skills/huawei-security-stack/references/deployment.md)

## 网页客户端和无需命令行的安装

1. **下载一个技能包。** 打开[最新正式版](https://github.com/cecewu3/cece-agent-skills/releases/latest)，在 **Assets** 中下载与分类表里技能同名的 ZIP，例如 `study-notion-skill.zip`，即可单独导入。试用尚未发布的 PR 时，在对应提交的 GitHub Actions 成功运行中下载 `skill-zips`，先解开外层 ZIP，再选择所需的技能包。
2. **也可以自己压缩。** 解压[默认分支源码 ZIP](https://github.com/cecewu3/cece-agent-skills/archive/refs/heads/main.zip)，或打开已有本地副本。从所选版本的分类表定位技能目录。在本版中进入 `skills/`，选中需要的**单个技能文件夹**，使用系统文件管理器的“压缩为 ZIP”。打开包检查，第一层应为技能名文件夹，下一层能看到 `SKILL.md` 和随附资源。
3. **导入并验证。** 例如在 Claude 网页版打开 **Customize → Skills**，上传选好的单技能 ZIP 并启用。开启新对话，明确点名该技能并尝试该技能使用指南里的案例。其他支持 ZIP 导入的客户端按其技能管理页的提示操作。[Claude 技能包说明](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills)

客户端只能聊天、没有技能安装入口时，可以将选定的 `SKILL.md` 和本次步骤链接的参考文件作为对话附件，再提供任务输入。也可以由人阅读相同步骤，手动核对或导入结果。这种方式在当前对话生效，后续对话需要重新提供材料。

## 复制提示词安装

将下面整段复制到你正在使用的 Agent 对话中。默认把本仓库 skills/ 下的全部 Skill 安装到当前项目。没有项目时，安装到客户端的个人技能目录。可以在末尾限定范围，例如 `只安装 study-notion-skill` 或 `只安装“资料检索与调研”分类`。

```text
请从 https://github.com/cecewu3/cece-agent-skills 为我当前使用的 Agent 安装 Skill。

若我给了本地仓库、分支或 PR，使用指定副本或提交。否则读取默认分支并记录提交。默认仅安装本仓库 skills/ 目录里的技能。若我指定了名称或分类，只安装所选项。第三方项按中文指南和 INSTALL.md 的第三方原版流程取固定版本，保留作者文件原样。不要用同名搜索结果、旧改编包或浮动版本代替。插件和依赖须整组复核。docx 和 skill-creator 只使用 INSTALL.md 的隔离运行入口，不要把这两个原版直接安装或复制到自动发现目录。

先把候选放在不会被客户端加载的地方，按可信副本 INSTALL.md 的「先审查再安装」逐个扫描并复核。高危告警无匹配复核记录、复核未通过、扫描出错、覆盖不全时暂停该技能，列出原因和修复建议。对通过项安装同一已审快照；手动导入时告诉我该选哪一个包。

识别当前客户端，按它支持的方式安装完整的 Skill 目录。默认安装到当前项目。没有当前项目时，使用该客户端的个人技能目录。已有同名 Skill 时，保留现有版本并告诉我。

请直接完成安装，用客户端的技能列表确认识别状态，并告诉我安装位置。客户端没有技能列表时，请核对已安装的目录和 SKILL.md 并说明核对结果。如果客户端需要我手动导入或授权，请告诉我具体需要做哪一步。

安装或更新华为技能后，请提示本次可用的本地预检方式。安装任一华为 Stack 时，可以从已审核的入口目录运行 python3 scripts/check_env.py --inventory --mode detect，两个入口装在一起时只需检查一次。若缺少该脚本，请说明当前版本不支持，按随包说明处理。单个专家按其 README 选择离线检查方式。不要在安装时运行可能联网的专家无参检查。

如果安装范围包含 huawei-network-stack 或 huawei-security-stack，并且它已安装或已存在，请在本次安装对话中提示我选择浏览器方式。有终端时检查 Agent 实际运行环境是否能找到 ego-browser；没有终端就注明未检测，不要推断我电脑的安装情况。若我尚未选，请问我一次，让我在部署或使用 ego-browser、用客户端已获准的浏览器、由我手工操作官方网页及只用离线中选择。浏览器选择可以跳过，不影响技能安装。选定后说明怎么开始，无需代我安装外部工具、登录或批准平台条款。
```

## 手动安装

从本版源码取 `skills/<技能名>/`，从单技能 ZIP 取解压后的 `<技能名>/`。把这个包含 `SKILL.md` 的**完整文件夹**复制到客户端的技能目录。以 Codex 项目为例，最终应看到 `.agents/skills/study-notion-skill/SKILL.md`。下表的 `~/` 表示当前用户主目录，Windows 文件资源管理器可在地址栏输入 `%USERPROFILE%` 打开该目录。

| 客户端 | 个人技能目录 | 项目或工作区技能目录 |
| --- | --- | --- |
| [Codex](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) | `~/.agents/skills/` | `.agents/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills#skill-locations) | `~/.claude/skills/` | `.claude/skills/` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `~/.gemini/skills/` | `.gemini/skills/` |
| [VS Code（GitHub Copilot）](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference#_skill-locations) | `~/.copilot/skills/` | `.github/skills/` |
| [Grok Build 桌面端（原 Cursor）](https://docs.grok.com/build/agents-window/skills) | `~/.cursor/skills/` | `.cursor/skills/` |
| [Grok Build TUI](https://docs.grok.com/build/agents-window/skills#where-each-surface-looks-for-skills) | `~/.grok/skills/` | `.grok/skills/` |
| [OpenCode](https://opencode.ai/docs/skills/) | `~/.config/opencode/skills/` | `.opencode/skills/` |
| [OpenClaw](https://docs.openclaw.ai/tools/skills) | `~/.openclaw/skills/`（默认配置） | `<workspace>/skills/` |
| [Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md#add-it-to-pi) | `~/.agents/skills/` | `.agents/skills/` |

Codex、Gemini CLI、OpenCode 和 Pi 都可以从 `~/.agents/skills/` 读取同一份技能目录。其他客户端可查阅 [Agent Skills 客户端目录](https://agentskills.io/clients)及其安装文档。

安装后可以在对话里直接说「使用 study-notion-skill」或「使用 huawei-wlan-planner」。也可以使用客户端提供的命令，例如 Codex 的 `$study-notion-skill` 和 Claude Code 的 `/study-notion-skill`。

| 当前条件 | 可以完成的工作 | 完成后如何核实 |
| --- | --- | --- |
| 有一份待润色的中文或英文草稿 | 将原文贴到对话中，按正文语言调用对应的 Humanizer | 对照原稿检查数字、引文和限定条件，按需采用修改 |
| 有待讨论的方案和读者问题 | 用 doc-coauthoring 在对话或 Markdown 里起草、请读者试读 | 让读者指出要做的决定、依据和下一步，记录仍答不出的问题 |
| 有想法、方案草稿或需要客户确认的信息 | 用 grill-me 分轮讨论。需要别人补充事实时用 to-questionnaire 生成问卷。要选定做法时用 brainstorming 比较方案并整理设计说明 | 确认建议、已决定事项和待回答问题各自有据可查，设计说明里能找到验收条件 |
| 需要为团队项目保留术语和长期决策 | 用 grill-with-docs 对照现有仓库访谈，再按授权更新术语表或架构决策记录。仅能聊天时可先拟出文档草稿 | 对照代码与原文核对术语，并确认决策记录写明选择、替代方案和理由 |
| Agent 或本机软件能编辑 Office 文件 | 用 xlsx、pptx 处理表格和演示，Word 校验、接受修订与导出 PDF 使用 [隔离入口](#isolated) | 重新打开输出，核对公式结果、演示备注或 Word 段落。排版检查需打开文件查看或渲染页面 |
| 有可读学习材料 | 生成 Markdown 学习笔记，自行导入或交给拥有 Notion 权限的同事 | 对照来源核对章节、示例及习题，注明草稿状态 |
| 想跨多次对话学习同一主题 | 用 teach 在独立目录保存目标、资料、短课和学习记录。仅能聊天时可保存进度摘要，在下一次对话中提供 | 核对课程引用，完成一题新情境练习，并确认下次能从记录里继续 |
| 客户端能读写指定 Notion 页面 | 写入笔记并保留原有学习记录 | 重新读取保存后的页面，核对正文和个人记录 |
| 能查看图纸或已有图片 | 由本机 CAD 工具、桌面查看器或人工识图，整理带位置的客户问题 | 对照原图检查楼层、尺寸和截图位置，记录无法辨认的部分 |
| 有可操作的浏览器及获授权的华为工程 | 保存点位、运行仿真，或由有权限的工程师按步骤操作 | 重新打开目标工程，核对点位、热力图和导出结果 |
| 要核对华为数通参数，或已有待审的项目资料 | 用 huawei-datacom-advisor 查规格和适用版本，再选相应的规划、翻译或巡检技能核对脱敏材料 | 核对查询结果的型号、版本和出处。需要在线建项或上传时，先核对实际账号权限、目标项目和文件范围 |
| 不确定该用哪个华为网络技能，或任务涉及多个生命周期阶段 | 点名 huawei-network-stack，给出问题和已有材料，由入口判断从审单、规划、配置、变更或运维的哪一步开始 | 核对已调用技能、证据和待确认项。整组安装后，列表应有一个入口和 19 项能力。[Stack 安装指南](skills/huawei-network-stack/README.md) |

## 使用 GitHub CLI 安装

在目标 Git 项目内运行下面的示例。第一个参数指向本地仓库根目录，第二个参数填本仓库 skills/ 下已审查的技能名。本地安装使用当前检出的版本，需要支持 `gh skill install --from-local` 的 GitHub CLI。[GitHub CLI 安装手册](https://cli.github.com/manual/gh_skill_install)

```sh
gh skill install "../cece-agent-skills" study-notion-skill --from-local --agent codex --scope project
```

已逐一审查本地副本中的全部技能且确需整批安装时，用 `--all` 替换上例的 `study-notion-skill`。安装后可在 `.agents/skills/<技能名>/README.md` 阅读对应案例。

**复现历史版本**时才使用下列两条固定版本命令。如果 `gh` 提示需要登录，先运行 `gh auth login`。

**Notion 学习笔记**

```sh
gh skill install cecewu3/cece-agent-skills study-notion-skill/SKILL.md --agent codex --scope project --pin a1e2fe9b2eea014612a3d6d2c12093363dcbb85d
```

**华为 WLAN 网规**

```sh
gh skill install cecewu3/cece-agent-skills huawei-wlan-planner/SKILL.md --agent codex --scope project --pin huawei-wlan-planner-v12
```

使用其他客户端时，将命令的 `--agent` 换成对应值，例如 `claude-code`、`gemini-cli`、`github-copilot`、`opencode` 或 `pi`。运行 `gh skill install --help` 可查看当前版本支持的客户端。要安装到个人目录，将 `--scope project` 改为 `--scope user`。安装后按客户端提示刷新技能列表或重新打开会话。
