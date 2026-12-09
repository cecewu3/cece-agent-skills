# 架构图与流程图

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

`arch-diagram` 把一段说明、设计文档或项目中指定的文件画成架构图或流程图。它适合解释组件如何交互、数据经过哪些环节，或几项工作怎样并行汇总。保留 JSON 图稿即可修改文字、布局或主题，也可以把图放进支持 Mermaid 的文档。

## 如何使用

在目标项目目录打开终端，执行命令并按提示选择客户端，再开新会话点名 `arch-diagram`。

```sh
npx skills add cecewu3/cece-agent-skills --skill arch-diagram
```

也可把受审查的整个 `arch-diagram/` 目录复制到客户端的技能目录，或在支持 ZIP 的客户端导入 `arch-diagram.zip`。[手动安装与 ZIP 导入](https://github.com/cecewu3/cece-agent-skills/blob/main/INSTALL.md#网页客户端和无需命令行的安装)

告诉 Agent 这张图给谁看、最想弄清哪件事，再提供材料和想要的格式。材料有限时可以先画已经核实的部分。在仅能聊天的环境中可取得 Mermaid 文本，有 Node.js 18+ 的环境可用随包脚本生成独立 HTML 文件，在本地浏览器打开。

从本仓库根目录可直接运行下面的示例。它读取[合成变更审查案例](examples/branch-review.json)，使用浅色文档主题，在当前目录生成新文件 `branch-review.html`。单独安装技能后，将命令里的两处 `skills/arch-diagram/` 换成技能所在路径。路径含空格时加双引号。

```sh
node skills/arch-diagram/scripts/build.mjs skills/arch-diagram/examples/branch-review.json branch-review.html --theme saas
```

需要其他格式时，选用对应的命令。Mermaid 仅需 Node.js。布局检查和 PNG 还需要 Python 3.8+ 和本机可启用沙箱的 Chromium 系浏览器。Windows 可将 `python` 换为 `py -3`。下面两条命令读取同一份 JSON 图稿。

```sh
node skills/arch-diagram/scripts/export.mjs skills/arch-diagram/examples/branch-review.json branch-review.mmd
python skills/arch-diagram/scripts/render.py skills/arch-diagram/examples/branch-review.json branch-review.png --scale 2 --theme saas
```

使用 `.md` 扩展名可得到含 Mermaid 代码块的 Markdown。需要修改时编辑 JSON，用新文件名输出。要录制动画，可在本地打开 HTML 后使用已有的录屏工具。[图稿字段](references/spec.md) · [八种主题](references/style.md)

## 使用案例

```text
用 arch-diagram 给新加入的同事画一张变更审查流程图。
材料：收到待审变更后，两项工作可同时开始。文档对照核对接口与使用说明，离线测试运行可验证用例。两项结果分别交给复核人，汇总成写有证据、待办和结论的复核意见。
请用浅色主题输出可在本地打开的 HTML，保留可编辑的 JSON 图稿。请核对两条分支都回到“复核意见”。
```

图中应有四个节点和四条箭头。从“待审变更”分别走到“文档对照”和“离线测试”，再从这两处各自进入“复核意见”。材料只说明怎样得出意见，上线状态仍待决定。
