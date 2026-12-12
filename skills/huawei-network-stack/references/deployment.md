# 华为 Stack 按需部署

在运行 Agent 的机器上，从已审核的数通或安全入口目录操作。两个入口各带一份相同的工具。普通问答、人工审阅和纯离线工作不强制安装浏览器。先按[本地预检](preflight.md)确定缺项，确认任务是否真的需要它。主会话统一处理两套 Stack 的同一批依赖。

## 用户怎样选择

| 选择 | Agent 的处理 |
| --- | --- |
| 只补本次所需，推荐 | 按任务预览，复用已经通过的工具。 |
| 准备整套本地工具 | 用 `--all` 预览全部本地任务，包括可选的采集库。系统软件须另加 `--system`。不包含安装其他技能、登录和在线操作。 |
| 自选几项 | 重复 `--task`，只保留用户想处理的任务，重新预览。 |
| 使用已有工具 | 用已核实的解释器、Writer 路径、现有 CAD、客户端浏览器或手工流程。说明哪些结果尚未验证。 |
| 跳过 | 暂停依赖缺项的步骤，先提供文字稿、清单或人工复核结果。 |

没有终端、禁止安装或只有网页客户端时，提供手工步骤。Cloud 只影响当前运行环境，临时目录可能在实例回收后消失。需要长期复用时选获准的持久目录，环境重建或迁移后重新检查。不要把客户资料、凭据或虚拟环境写进技能目录。

## 从预览到复检

例如要交付一份准入方案和一本台账。Windows 可用 `py -3` 代替 `python3`。

```sh
python3 scripts/setup_env.py --expert huawei-nac-zerotrust-security --task word --task excel
```

1. **预览。** 默认不安装。展示执行机器、缺项、已有替代方式、拟安装的包和来源、是否联网、目标路径、权限及影响范围。需要系统软件时用原参数加 `--system` 重新预览，将最终方案一次交给用户确认。不要把“检查一下”、选择浏览器或安装 Stack 当成同意部署。
2. **部署。** 仅在用户确认具体方案后，在同一条预览命令末尾加 `--apply 计划摘要`。将占位文字换成当次输出的完整摘要。不得自动认可刚生成的摘要。程序重新检查并比对计划，拒绝失效的摘要。范围、来源或路径变化时重新确认。不要提权或代替用户接受软件条款。
3. **复检。** 程序用实际解释器对同一批检查强制复测，安装未完成也会复查。后续运行专家脚本、交付工具和复检时使用输出的解释器路径。只信任已知来源的环境。重开终端或改过字体、PATH、依赖后，以该解释器运行 `scripts/check_env.py` 并带原任务参数和 `--refresh`。再按所选专家的说明做专项验证。
4. **报告。** 分别列出已通过项、失败与未测项、环境路径、替代路线和待人工操作。失败时保留已完成工作，勿覆盖现有路径、自动清理或反复重试。只在所需能力通过后继续对应环节。

加 `--format json` 可读取结构化结果。`READY` 退出码为 0，只说明所选本地检查通过。`PLANNED` 等待确认，`BLOCKED` 仍有缺项或执行失败，`REFUSED` 拒绝旧计划，三者退出码均为 1。检查 `before.checks`、`plan.manual`、`failures` 和 `after.checks`，勿把 `UNTESTED` 或 `DETECTED` 当作业务操作验证成功。

## 任务与工具

| 入口参数 | 需要什么 | 补齐后怎么验 |
| --- | --- | --- |
| `--task ip-xlsx` | 仅在地址规划选择 Excel 时使用 openpyxl | 用新解释器复查导出的地址表，CSV 和 JSON 无需第三方包 |
| `--task excel` | 同版数通入口和文档生成器的五个 Python 包 | 写入并读回中文台账样本，无需桌面 Office |
| `--task word` 或 `--task pdf` | 上述生成器、LibreOffice Writer、可用中文字体 | 临时中文样本转 PDF，读回文字和字形。正式文件另验分页 |
| `--task cjk` | 中文字体 | 核对系统字体库，实际文档另测 |
| `--task cad`、`issues`、`cad-fonts` | 分别为 ezdxf、Pillow、fonttools | WLAN 专项分别选 `cad`、`issues`、`fonts` |
| `--task dwg` | LibreDWG 读取或转换工具 | 用 WLAN 的 `dwg` 样本实测。也可请有权限的人员另存 DXF |
| `--task wlan-pdf` | ReportLab 和 Poppler | 用 WLAN 的 `pdf` 检查生成、渲染、提取和页数 |
| `--task export` | 旧 XLS 读取库 xlrd | WLAN 的 `export` 验证旧工作簿。已有可信 SheetJS 时可走专家的替代路径 |
| `--task collect` | 仅在选择实时采集路线时按需准备 Netmiko | 只测本地导入，不连接设备。离线整理可跳过 |
| `--mode ego` | 仅在选用 Ego Lite 时核验命令 | 复测版本，浏览器会话与项目权限另行核对 |

WLAN 要回到已审核的 WLAN 专家目录，运行 `python3 scripts/check_tools.py --task cad --task issues --python "新环境解释器路径" --format json`，按实际任务换参数。逐项检查 `groups[].checks[].status`，不能只看进程退出码。跨 Stack 查找现有技能可重复使用 `--expert` 和 `--skills-dir`。

## 部署范围和人工步骤

- **Python 本身。** 缺解释器时脚本无法运行。先找可用解释器。没有时说明安装位置和来源，获得同意后按系统软件中心或 [Python 官方指引](https://www.python.org/downloads/)准备含 venv 的 Python 3.10+，重开终端核实版本。入口基础检查仍支持 3.8+。系统限制安装时交管理员处理。
- **Python 库。** 默认在用户的 `~/.local/share/cece-agent-skills/` 下新建独立 venv，可用 `--venv "新的私人目录"` 指定。若需要新环境，按选中任务一次装齐直接依赖，避免混用多个解释器。通过 PyPI 安装固定版本的直接依赖和兼容的间接依赖，只接受 wheel。间接依赖版本由 pip 解析。使用已审核的本地包时加 `--wheels "仅含 whl 的目录"`，禁用包索引并把目录内文件摘要纳入计划。缺兼容包时停止，不改系统 Python。已存在的目录须核实后用其中的解释器复查，或换新路径。
- **系统软件。** 仅 `--system` 将适用命令列入计划。macOS 使用已有 Homebrew 处理 Writer、Poppler 或 LibreDWG。Windows 尝试已有 WinGet 的用户范围安装 Writer 或 Poppler。Linux 仅在当前已有系统权限时使用 apt-get 或 dnf 处理 Writer、中文字体和 Poppler。系统源可能安装附带依赖。缺包管理器、不支持用户安装、许可待确认或权限不足时，走人工部署或已有工具。可将 `SOFFICE` 指向已核实的 Writer。商业 CAD、字体和 SHX 文件须核实许可。
- **Ego Lite。** 只按团队批准的来源或受信 `ego-browser` 技能的 `references/install.md` 操作。核实发布方、版本、权限及安装位置，获准后再协助部署和复检。没有可信来源时不猜同名包，提供客户端浏览器、人工或离线选项。登录、验证码、平台条款由用户本人处理。
- **缺少技能或随包文件。** 先核对搜索路径和客户端加载状态。需补装时把同版候选放在自动发现目录外，按[仓库受控安装说明](https://github.com/cecewu3/cece-agent-skills/blob/main/INSTALL.md)用可信的 `scripts/review_install.py` 扫描。覆盖完整、语义复核通过且获准后，凭该快照的摘要安装，再核对加载和专项检查。扫描不全或失败时暂停补装。环境部署工具不会下载或执行候选技能。
