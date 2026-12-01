---
name: docx
description: "Create, read, edit and verify Word documents (.docx) and templates (.dotx), including tables, headings, comments and tracked revisions. 适用于创建 Word 报告、套用模板、编辑表格、批注和修订，以及交付前回读核查。"
license: Apache-2.0
---

# Word 文档与模板 / Word documents and templates

Use the supplied content, template and target language. 先确认要审阅、创建、修订还是导出 Word 文档，并沿用用户提供的原件和版式。For example, “在客户模板里补充 WLAN 点位表” calls for editing a working copy of that template and retaining its other sections.

This edition adapts Anthropic's document workflow for use with different agents. [Source and changes](UPSTREAM.md)

## 中文使用流程

1. **选择交付方式。** 要审阅，就在回复中指出页、段落或表格位置和修改建议。要交付 Word，就用当前能保存或导出 DOCX 的编辑器或本地工具。只有聊天能力时，可以先交付正文和表格内容，注明 Word 文件仍待生成。
2. **保留原件和模板。** 修改客户 DOCX 时另存工作副本。收到 DOTX 时选“根据模板新建”，再保存为 DOCX。先检查页眉页脚、样式、分节和表格，按标题、房间号等内容定位，只改用户指定的部分。
3. **处理批注或修订。** 普通意见可留在回复里。需要带修订的文件时，打开“修订”后编辑，在“所有标记”视图检查增删，再对照原文与接受后的读法。批注应选中具体文字，已有批注和他人的修订一并保留。
4. **重新打开成品。** 核对改过的数字、单位、表头和客户自己的原文，再看长表是否断行、中文字体是否缺字、页眉页脚是否错位。能预览时逐页看版式。交付可编辑的 DOCX，并说明实际做过哪些检查。[WLAN 报告创建、局部修改与回读示例](references/word-workflows.md) · [比较原件与修订件的内部文件](scripts/compare_parts.py)

## Choose a route

| Task | Available capability | Result |
| --- | --- | --- |
| Read or review | Word-compatible editor, document connector, read-only converter or local library | Identify the sections, tables or comments actually read. A plain-text export may omit drawings, revision history and headers. |
| Create | An authorized document editor that can export DOCX, or an installed DOCX writer | Save a real DOCX file. Use Word headings, lists, captions and tables so recipients can navigate and edit it. |
| Edit or fill a template | Native Word editing, a suitable library or a targeted Open XML editor | Save a separate copy by default. Preserve existing styles, sections, fields, media and user edits. |
| Review changes and add comments | An editor that supports revisions/comments, or an implementation that can preserve and verify their markup | Return an annotated copy if authorized. A request for suggestions alone can be answered in chat. |
| Text-only access | Readable text supplied by the user | Deliver the draft, proposed edits or table cells in the conversation. Identify any requested binary file or layout check still pending. |

Use paths relative to the selected task directory for working files, and resolve bundled resources relative to this skill. Open or upload material to an external editor only within the user's authorization. Choose existing tools first; installing software is a separate action.

## Create and edit

1. Identify the requested deliverable, source version and target sections. For a template, inventory headers, footers, page/section breaks, styles, tables, links, media and any protected form controls or signatures before selecting a writer.
2. Create a separate output. For a real `.dotx`, use the editor's **New from template** or supported template-to-document conversion to produce a `.docx`. Renaming the extension alone leaves the template's internal content type unchanged. Edit an existing `.docx` in a working copy. For legacy `.doc`, convert a copy with an available compatible editor first.
3. Apply only the requested changes. Use a native table for AP locations and units, a real heading for each section, and the page settings appropriate to the template. Word can split a phrase across several runs. Match the surrounding paragraph, cell or bookmark before changing its text. Use a narrower route when a writer drops features the input needs.
4. For tracked edits, verify the initial and final wording in the original and accepted views. Preserve existing reviewer changes and threads. Add a new anchored comment for a comment request. Only accept revisions in a separate clean copy when requested. [Editing, revisions and worked example](references/word-workflows.md)

## Verify and hand over

Reopen the saved output with a DOCX reader. Compare edited values, units, heading levels, row order, hyperlinks and the specific user-owned passages that must survive. Verify header/footer content and images if they are in scope. For an edited file use the optional [package comparison tool](scripts/compare_parts.py) to identify additional parts worth inspecting.

When a compatible renderer is available, open the final file or render a copy to PDF and inspect the relevant pages, especially repeated headers, long rows, CJK font fallback and page breaks. Record whether you checked the document structure, the rendered pages, or both. Deliver the editable file or its authorized link and summarize any remaining limitations.
