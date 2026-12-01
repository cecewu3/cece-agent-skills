---
name: pptx
description: "创建、阅读和修改可编辑 PowerPoint 演示文稿，沿用客户模板、整理图表和讲者备注，并回读检查幻灯片。Use for creating, inspecting or editing PowerPoint presentations (.pptx), preparing slides from a template (.potx), speaker notes and slide QA."
license: Apache-2.0
---

# PowerPoint 演示文稿

改编自 Anthropic 的 `anthropics/skills`。[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

先确认这份演示要让谁作出什么决定，是现场讲解还是会后独立阅读。沿用已指定的语言、品牌模板、页数和交付格式。用户只要审阅、提取或讲稿时，可直接交付相应内容。

## 选择工作方式

| 任务 | 做法 |
| --- | --- |
| 阅读现有文件 | 用可用的演示编辑器或 [slide_text.py](scripts/slide_text.py) 按页读出正文、表格和演讲者备注。图中像素、动画和部分图表需在页面中查看。 |
| 创建可编辑的 PPTX | 使用 PowerPoint、兼容编辑器或已有的 PptxGenJS。先定主题、版式和页幅，把需要修改的数字放在可编辑图表或表格中。见[创建、套用模板和验收](references/author-and-review.md)。 |
| 修改演示或套用品牌模板 | 用原始文件的副本保留主题、母版和原有备注。只替换指定文本可用 [edit_text.py](scripts/edit_text.py)。从 POTX 新建、合并页面或变更复杂对象时优先用支持该功能的编辑器。 |
| 当前只能输出文字 | 给出逐页标题、正文、图表所需数据与讲者备注，说明哪些页面、文件或预览尚待生成。如果只请求提纲，这份提纲即可交付。 |

## 从资料到页面

1. 用结论或待决定事项组织页面，再列证据、条件和下一步。把工程读数、预测、目标和仍缺的数据标清来源和单位。
2. 将素材映射到实际版式。保留母版页脚、标题层级和品牌字体。地图、照片和热力图保留图例与适用范围，提供有意义的替代文本。
3. 为有讲解需求的页面填写真正的演讲者备注，记录依据、讲解线索和不确定项。修订已有文件时，保留用户原有的备注、批注及关联对象。
4. 保存为用户工作区里的新文件，按页回读内容和备注，再打开或渲染最终文件检查换行、遮挡、图片裁切和中文字体。交付文件时指出已验证的部分以及需要收件方环境确认的项目。

## 直接在演示编辑器中操作

1. 收到客户模板时，用“从模板新建”；收到旧演示时，用“另存为”创建工作副本。在普通视图查看原页，选择适合的“新建幻灯片／版式”，把标题、说明和数据填进各自的占位符。
2. 在“备注”面板写每页讲稿。合并其他演示的页面时，用编辑器的“重用幻灯片”或复制整页，按约定选择沿用来源格式或目标主题。拆分演示时，把指定页面复制到新文件，并检查相关链接和备注。
3. 以 PPTX 保存并重新打开。在“幻灯片放映”中按顺序复核，再按交付需要导出 PDF。收到方需要可编辑数字时，把原生 PPTX 一起交付。

## Working in English

For a new deck, start with the audience and the decision. For an existing deck, inspect slide order, layouts, editable objects and notes before editing a copy. Check the saved file and rendered slides. Text-only agents can deliver a slide-by-slide storyboard and notes in the requested language. The examples and commands are in the [authoring guide](references/author-and-review.md).
