# 华为 Stack 本地环境预检

在运行 Agent 的机器上，进入已审核的 `huawei-network-stack` 或 `huawei-security-stack` 目录。两套入口使用相同命令，均可单装。执行预检需要 Python 3.8+，Windows 可把 `python3` 换为 `py -3`。只做问答或人工复核时不依赖 Python。没有终端时列出待核项，不推断另一台电脑的环境。

## 选择本次要检查的能力

| 需要确认的内容 | 在入口目录运行 |
| --- | --- |
| 安装后查看两套 Stack 的文件和浏览器命令 | `python3 scripts/check_env.py --inventory --mode detect` |
| 园区规划需要准入专家 | `python3 scripts/check_env.py --expert huawei-nac-zerotrust-security` |
| 安全评审要复核分支回程 | `python3 scripts/check_env.py --expert huawei-sdwan-network-planning` |
| 选定 Ego Lite 后检查可信 CLI | `python3 scripts/check_env.py --mode ego` |
| 只做 Excel 台账 | `python3 scripts/check_env.py --task excel` |
| 仅导出 IP 规划 Excel | `python3 scripts/check_env.py --task ip-xlsx` |
| 准入方案和台账一起交付 | `python3 scripts/check_env.py --expert huawei-nac-zerotrust-security --task word --task excel` |
| 检查 PDF 导出并返回 JSON | `python3 scripts/check_env.py --task pdf --format json` |

**安装与调用。** 不带参数只检查入口的 Python 环境。安装器给出提示时按需检查。首次使用本地能力、切换运行环境或工具更新后，按任务加参数。只在已授权的执行环境中运行已审核工具。脚本不发起门户请求，不登录、不装软件、不读客户文件。

**浏览器。** 默认 `--mode offline`。选 `agent` 或 `manual` 时，按实际任务确认客户端能力或人工操作步骤。`detect` 只查找命令。`ego` 才会执行 `ego-browser --version`，版本命令失败时请检查 Ego Lite 和 PATH，或选其他方式。任何结果都不能替代账号本人核对在线权限。

**专家。** `--inventory` 盘点文件，未选专家缺失不阻断。`--expert` 可重复；对方入口也可用 `--skill huawei-security-stack` 等指定。先查同级技能、相邻整套插件和常见客户端目录。安装在其他位置时，追加 `--skills-dir "已核实的技能父目录"`，可重复，此时只查自身同级和指定目录。核对客户端实际加载情况。未找到时先确认路径，再决定是否补装。检测不执行另一包的代码。

**单个技能。** 在相应专家目录按其 SKILL.md 运行专项预检。数通工具一般需要 Python 3.8+。WLAN 使用 Python 3.9+ 和 `scripts/check_tools.py --task`，如只检查 PDF 可运行 `python3 scripts/check_tools.py --task pdf`。安全专家使用 Python 3.10+，`python3 scripts/check_env.py` 检查随包脚本。涉及华为在线工作台的七个数通专家，离线用 `--offline`，选 Ego Lite 用 `--skip-network` 验证 CLI。它们原有的无参模式会访问华为站点，只在获准时使用。

**客户文件。** 需同版数通入口、Python 3.10+ 和该入口 `scripts/proposal/requirements.txt` 所列模块。可先用 `python3 scripts/setup_env.py --task excel` 预览独立环境方案。Excel 用内存样本写入并读回，不需要安装 Office。Word 与 PDF 共用 Writer 转换，检查会用临时配置和合成中文样本验证导出、文字和字形。未通过时核对中文字体、LibreOffice Writer 和临时目录权限。也可通过 `SOFFICE` 指定已审核程序。最终文件仍需复核分页和字形。

**可选缓存。** Word 或 PDF 命令可加 `--cache-dir "个人缓存目录"`，选择仓库和技能以外的个人目录。默认不持久化。缓存只记录摘要和时间，最长 15 分钟，解释器、模块、预检脚本或 Writer 的路径或文件信息变化后重检。换字体或工具配置后加 `--refresh`。每次仍检查模块导入和所选专家，浏览器、会话与授权从不缓存。

## 缺项与按需部署

用 `python3 scripts/setup_env.py` 加同一组任务、专家、搜索路径和浏览器参数预览。只盘点时用 `check_env.py --inventory`，无需补齐未选专家。WLAN 的 DXF、截图、字体、旧 XLS 和 PDF 分别用 `--task cad`、`issues`、`cad-fonts`、`export` 和 `wlan-pdf`。另可选 `dwg`、`cjk` 和 `collect`。先确认方案才安装，之后用实际解释器复检。详见[按需部署与手工替代](deployment.md)。

## 看懂结果

`PASS` 表示该项已验证，`DETECTED` 只表示找到文件或命令，`CACHED` 是近期通过的样本，`INFO` 是提示，`UNTESTED` 表示尚需核实。`FAIL` 指出修复办法。所选本地检查通过返回 `READY` 和退出码 0，必需项失败返回 `BLOCKED` 和退出码 1。缺少一项时，只暂停依赖它的步骤。可先提供文字稿、沿用原厂输出或改为人工操作。
