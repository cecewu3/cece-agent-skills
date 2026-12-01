---
name: pdf
description: 读取、提取或制作 PDF，按页整理课件和规格书的文字与表格，合并拆分、填写表单、对扫描件进行 OCR 并复核。Use for PDF extraction, creation, forms, merging, splitting, rotation and OCR, including scanned Chinese documents.
license: Apache-2.0 (see LICENSE.txt)
---

# PDF 文档处理 / PDF processing

改编自 Anthropic 的 `anthropics/skills`。[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

先确定文件、页序、所需操作和交付格式。抽查首页、目标页和含表格或扫描图的一页，区分可选文字、只有图像、混合页以及有交互字段的表单。文中的页码默认指阅读器从 1 开始的物理页；需要引用印刷页码时一并标明。长文档按页段处理。保留原件，所有派生文件使用新的输出路径。

| 任务 | 做法与验收 |
| --- | --- |
| 读课件、规格书或提取表格 | 有 Python 和 pypdf 时，从技能目录运行 `python scripts/read_pdf.py "规格书.pdf" --first 2 --last 5`，输出带页号的 UTF-8 JSON。追加 `--tables` 可用 pdfplumber 提取行列。对照原页检查阅读顺序、表头、跨页续表、单位和关键数值。没有 Python 时可用已连接的 PDF 工具或阅读器。 |
| 合并、拆分和旋转 | 用页面管理器，或运行 `python scripts/compose_pages.py "合订本.pdf" "第一课.pdf" "第二课.pdf"`；提取第 2–4 页用 `python scripts/compose_pages.py "节选.pdf" "讲义.pdf" --range 2 4`。脚本适用于普通页面文档。用阅读器核对页数、分段首尾、方向和书签。[其他页面操作](references/processing.md) |
| 填表 | 先检查交互字段的完整名称、页码、类型及可选值，再填用户提供的内容。没有字段时，在实际页面定位填写区。另存副本，读回字段并渲染抽查；电子签名、印章或认证字段交由其实际签署流程处理。[交互表单与平面表单](references/forms.md) |
| 扫描件 OCR | 先看原页是否已有可用文字层。按实际语言选择简体、繁体和英文模型；按页核对 OCR 结果。可交付可搜索 PDF、带页号文本或待确认区域，取决于用户要求与工具能力。[OCR、表格与版面验证](references/processing.md) |
| 制作或导出 PDF | 从现有文档编辑器导出，或用 ReportLab 等工具分页排版。中文需选系统中可用、准许嵌入且覆盖目标字形的字体。生成后重开检查文字是否能提取，同时查看渲染效果。[制作和抽查](references/processing.md) |

命令中的 `python` 可替换为实际解释器，例如 `python3` 或 Windows `py -3`。只读客户端可交付带页码的摘录、表格草稿或拟填写字段清单；无法读取时说明具体缺哪份文件或哪些页的可读图像。写入、OCR 或渲染尚未执行时，在交付中标明。文件和处理位置沿用用户授权，受保护文档使用获准的打开方式。涉及签名、活动内容或复杂表单的文件，优先使用能保留对应功能的 PDF 编辑器。

交付时给出文件或可直接使用的内容、覆盖页段、关键核查结果，以及仍不清楚的字符或版面。
