# 填写 PDF 表单 / PDF forms

本指南改编自 Anthropic 的 PDF 表单说明，加入了核对字段、另存副本和回读的示例。[上游版本与改动](../PROVENANCE.md)

## 有交互字段的表单

1. 用阅读器查看实际页上的标签和控件。用 pypdf 的 `reader.get_fields() or {}` 枚举完整字段名，核对字段类型（文本、复选、单选、列表或签名）、所在页、是否只读和现有值。可以用 `reader.get_pages_showing_field(field)` 定位该字段出现的各页；同一字段可能多处显示。按钮和下拉菜单按该文件定义的导出值填写。
2. 将用户给出的值逐个映射到目标字段，保留未涉及的字段。下面示例适用于单页设备确认单中已核对为可编辑文本框的 `ap_model`；换成实际字段、页码和值后运行。先在内存中读回，再写到全新的目标路径：

   ```python
   from io import BytesIO
   from pathlib import Path
   from pypdf import PdfReader, PdfWriter

   source = Path("待填确认单.pdf")
   destination = Path("已填确认单.pdf")
   value = "AP-100"
   field_name = "ap_model"
   with source.open("rb") as stream:
       reader = PdfReader(stream)
       field = (reader.get_fields() or {})[field_name]
       if field.get("/FT") != "/Tx" or int(field.get("/Ff", 0)) & 1:
           raise ValueError("选中的控件需要可编辑文本框")
       pages = [reader.get_page_number(page) for page in reader.get_pages_showing_field(field)]
       if not pages:
           raise ValueError("无法定位字段，请在阅读器中核对")
       writer = PdfWriter(clone_from=reader)
       for index in pages:
           writer.update_page_form_field_values(
               writer.pages[index], {field_name: value}, auto_regenerate=False)
       candidate = BytesIO()
       writer.write(candidate)
       writer.close()
   candidate.seek(0)
   if PdfReader(candidate).get_fields()[field_name].get("/V") != value:
       raise ValueError("字段读回与输入不一致")
   with destination.open("xb") as output:
       output.write(candidate.getvalue())
   ```

3. 打开派生副本，检查目标字段的显示、字号和换行、复选或单选状态，以及原有字段是否仍可编辑。填写中文时确认表单的实际字体能显示这些字形。若可读取正确的值但渲染为空或方框，在能正确生成字段外观的工具中修复并重验。动态 XFA、认证签名或专用控件使用兼容的原生查看器。

## 平面或扫描表单

没有交互字段时，先在目标页辨认标签、方框和填写区。可用 pdfplumber 提取位置和线段；纯图像页先渲染。用支持标注的 PDF 编辑器在副本中填写，按实际页面裁切框、旋转角和缩放校准位置。图像坐标通常从左上计，PDF 用户空间通常从左下计；先在一处已知框上试排。保持字段标签可见，勾选前核对问题和选项。

在输出文件上逐页检查文字是否与标签或相邻行重叠，若要求打印也检查打印预览中是否显示标注。需要后续编辑时保留交互或标注层；如用户要求固定版面，单独输出扁平化副本并重新检查。
