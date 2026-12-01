# 创建、套用模板和验收

本指南改编自 Anthropic 的演示创建、模板编辑和验收流程，新增了中文操作说明、WLAN 合成示例及定点文本替换命令。[来源、版本与改编说明](../UPSTREAM.md)

## 先确认可用工具

PowerPoint 或兼容编辑器可完成新建、另存、演讲者备注和导出。能在本机执行代码时，已有的 Node.js 和 PptxGenJS 可用于新建，Python 3.9+ 和 python-pptx 可运行随包的读回和定点编辑脚本。没有相应依赖时可改用现有编辑器。以下 Python 命令从技能根目录运行，输入输出路径指向用户的工作区。将 `python` 换成本机已验证的解释器，例如 `py -3` 或 `python3`。

## 新建可编辑的演示

先决定页幅和主题，整个文件沿用相同的标题、正文字体和页边距。页面需要更新数字时，使用带单位的原生图表或表格。检查用户平台上是否有相应字体，中文、数字和单位组合尤其容易换行。

下面是一个可运行的两页 WLAN 示例。所有内容均为演示用合成材料。将代码保存为工作目录中的 `build.cjs`，在能加载 `pptxgenjs` 的 Node.js 项目中运行 `node build.cjs`，输出为该目录的 `survey-template.pptx`。已有同名文件时应另选名称。

```javascript
const fs = require("node:fs/promises");
const pptxgen = require("pptxgenjs");

async function build() {
  const deck = new pptxgen();
  deck.layout = "LAYOUT_WIDE";
  deck.defineSlideMaster({
    title: "SURVEY",
    background: { color: "FFFFFF" },
    objects: [{ placeholder: {
      options: { name: "title", type: "title", x: 0.7, y: 0.4, w: 12, h: 0.9, fontSize: 30 }
    } }]
  });
  const intro = deck.addSlide({ masterName: "SURVEY" });
  intro.addText("WLAN 现场复核", { placeholder: "title" });
  intro.addText("示例楼层", {
    objectName: "SiteLabel", isTextBox: true, x: 0.7, y: 2, w: 9, h: 1, fontSize: 24
  });
  intro.addNotes("合成示例。现场人员需确认楼层名称。");
  const work = deck.addSlide({ masterName: "SURVEY" });
  work.addText("复测前确认输入", { placeholder: "title" });
  work.addTable([["输入", "状态"], ["墙体材质", "待现场核对"]], {
    x: 0.7, y: 2, w: 9, h: 1.2, border: { pt: 1, color: "77838A" }
  });
  work.addNotes("请工程人员在原始测量记录中填写核对结果。");
  const content = await deck.write({ outputType: "nodebuffer" });
  await fs.writeFile("survey-template.pptx", content, { flag: "wx" });
}

build().catch(error => { console.error(error.message); process.exitCode = 1; });
```

## 复用模板和编辑

从 POTX 开始时，在支持模板的演示编辑器中从该模板新建并另存为 PPTX。PPTX 品牌样稿可以另存副本后复用。先检查几张代表页和选定版式的占位符。改已有稿时优先改占位符或原有文本片段，使字号、强调、超链接和动画保持关联。跨文件复制页面后重新检查母版、嵌入字体、图表数据和链接目标。

如果只需替换示例中第一页的楼层名，以下命令把结果保存到新文件。页码从 1 开始，形状名可以在演示编辑器的选择窗格找到。请将示例路径改为实际项目路径。

```text
python scripts/edit_text.py "survey-template.pptx" "survey-revised.pptx" --slide 1 --shape "SiteLabel" --old "示例楼层" --new "三层办公区"
python scripts/slide_text.py "survey-revised.pptx"
```

编辑脚本定位单个顶层文本形状和其中一个完整且唯一匹配的文本片段，保留片段格式并复制其他文件成员。同页有重名形状、文字跨多个格式片段、需重排图表或带数字签名时，使用编辑器处理。批注和讲者备注可能包含面向内部听众的内容，面向客户导出前按约定检查。

## 验收交付

- **内容。** 对照来源逐页读回页序、标题、表格、图表和备注。核对比例、分母、单位和出处。散点图、气泡图、SmartArt、图片内文字等需要人工或视觉复核。读回中的 `not readable` 标记指出具体待复核项目。
- **模板。** 对照写前副本查看母版、页脚、隐藏页、动画、媒体和有效链接。检查图表数据是否仍能编辑，已替换的占位文字是否还有残留。
- **可视效果。** 打开最终 PPTX，逐页检查标题换行、文字溢出、图例遮挡、表格跨页和图片裁切。需要图片时，用已有编辑器导出到新目录。具备 LibreOffice 和 Poppler 的环境，也可将最终稿另存为 PDF，再用 `pdftoppm -png -r 120 survey-revised.pdf preview/slide` 生成预览，先为这次输出准备新目录 `preview`。修稿后从新文件重新渲染。
- **反馈。** 标明实际打开或渲染的工具、已检查的页面以及仍需验证的交互效果。缺少渲染器时仍可交付 PPTX 和内容回读结果，注明视觉核验待完成。
