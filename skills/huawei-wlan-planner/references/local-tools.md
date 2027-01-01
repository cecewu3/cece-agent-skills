# 本机工具检测

从解压后的 Skill 根目录运行。自检入口使用 Python 3.9+ 标准库，草图出图还需要与所选解释器兼容的 `ezdxf`。用较旧的入口也可通过 `--python` 测试另一解释器。各项探针在临时目录处理小样本，只测试选中的任务。报告打印到终端，需要结构化结果可追加 `--format json`。脚本的标准输出和错误信息使用 UTF-8，Agent 捕获管道时请按 UTF-8 解码。首次换电脑、切换 Python 环境、调整工具路径或出现依赖错误时重新检测相应步骤。原图与客户材料无需参与。

## 快速开始

macOS 或 Linux 运行：

```sh
python3 scripts/check_tools.py
python3 scripts/check_tools.py --task dwg --task cad --task issues
```

Windows PowerShell 有 Python 启动器时运行：

```powershell
py -3 scripts/check_tools.py
py -3 scripts/check_tools.py --task export --format json
```

也可在任一平台用已知的 Python 可执行文件运行脚本。默认探测执行脚本的解释器，以及活动虚拟环境中的解释器。用一个或多个 `--python` 可替换这个列表并逐个检查。选择报告里实际通过的解释器运行后续脚本；一个环境里的包未必能被另一个环境使用。

| 任务 | 检测内容 | 一项缺失时可以做什么 |
| --- | --- | --- |
| `dwg` | LibreDWG 的 DWG 读取、DWG→DXF、DXF→DWG；桌面 CAD／转换器的安装候选 | 原生 CAD 可开图、另存 DXF。工具目录不在 PATH 时可显式提供。每个转换方向单列，保存真实交付前仍要回读原图。 |
| `cad` | ezdxf、随包脚本生成及重新读取模型空间墙线 | 选择现有 CAD 工作流，或指定另一个已有 ezdxf 的 Python。 |
| `fonts` | 随包 SHX 样式工具、可选 fontTools | 查看原生 CAD 的 STYLE 和字体替代提示。目标 SHX、中文字体面、实际字形和换行要随图验证。 |
| `issues` | Pillow 和示例定位图、局部截图生成 | 用已有图片或 CAD 工具截取、标注，保留同一图号和版本。 |
| `pdf` | ReportLab 生成 PDF、Poppler 渲染、提取文字和查页数 | 生成、渲染、提取是独立能力。可用系统查看器核图或现有文档工具打印。 |
| `export` | 随包脚本读取 ZIP 和 DOCX；xlrd 或 Node.js + 指定的可信本地 SheetJS 读取旧 XLS | 先核对 ZIP、DOCX 和图像成员，射频 XLS 可用本地表格软件核对。 |
| `planner` | 在 PATH 查找可选 ego-browser 入口，标明在线会话待核验 | 按用户要求使用当前可用浏览器或连接器。进入获准工程时再检查会话及楼层操作权限。 |

## 非默认路径与已有环境

各选项只影响这次调用。从已知可信位置选工具目录、解释器或 JS 库。指向客户资料的路径仅用于正式任务，检测不需要扫描客户目录。Windows 路径含空格时同样加引号。以下示例中的路径需要换成本机实际路径。

```sh
python3 scripts/check_tools.py --task dwg --bin-dir "/opt/cad-tools/bin"
python3 scripts/check_tools.py --task cad --task issues --python "/path/to/venv/bin/python"
python3 scripts/check_tools.py --task export --sheetjs "/path/to/trusted/xlsx.full.min.js"
```

```powershell
py -3 scripts/check_tools.py --task cad --python "D:\CAD Tools\venv\Scripts\python.exe"
py -3 scripts/check_tools.py --task dwg --bin-dir "D:\CAD Tools\bin" --cad-app "D:\CAD Tools\AutoCAD\acad.exe"
```

使用已有 Codex 工作区运行时，可将其实际 Python 路径传给 `--python`。Release、便携软件和虚拟环境可能不在 PATH；指定工具目录只负责定位命令。若程序报告缺共享库或 DLL，应在已经配置好的可信运行环境中复测。图形 CAD 可通过 `--cad-app` 提供应用路径，检测不启动软件、不验证许可证。

随包的 `scripts/fixtures/toolcheck.dwg` 是合成的 R2000 图，仅有两层上的 12 m 和 8 m 测试线；`toolcheck.xls` 是带已知单元格的合成旧式工作簿。即使只有读取器，也能独立验证对应读取路径。DWG 写入另用临时生成的图做回读。保留解压后的目录结构，便于不同电脑用同一组输入复测。

## 解读结果

每个 Python 解释器的本地探测每轮限时 45 秒。超时后用同一解释器在新临时目录重试一次，只重跑未完成的任务组，保留已返回的结果。重试记录见 `python` 行。两轮都超时后，仍未完成的工具项显示 `UNTESTED`。缺少依赖、版本不符或进程异常退出本身不会触发重试。

- `PASS` 表示这项说明里列出的操作通过，如文字确实被提取或图片确实生成。先看该行验证范围，再判断是否满足当前任务。
- `DETECTED` 表示找到了工具、应用或接口，尚无对应业务操作的成功证据。
- `MISSING` 表示在本次指定解释器或工具搜索范围内未找到依赖。`FAILED` 表示探针已尝试但运行出错。`UNTESTED` 表示尚无条件验证，例如实际 Planner 登录或需要一份真实图纸。
- 进程退出码 0 表示检测完成。自动化应读取 JSON 内对应任务的 `groups[].checks[].status`，并保留该条目的解释器组和说明。不要把不同解释器的库合并成一个运行环境，也不要因某项未找到而停止所有交付。

如果机器没有可用的 Python，可先用 macOS/Linux 的 `command -v python3` 或 Windows 的 `Get-Command py,python -ErrorAction SilentlyContinue` 查入口，再用版本命令确认解释器能实际运行。此时可从现有桌面 CAD、截图工具、PDF 查看器或浏览器开始相应工作，并记录哪些自动化路径尚未验证。检测流程不安装依赖，不登录网站或修改工程。
