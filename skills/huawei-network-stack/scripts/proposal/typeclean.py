from lxml import etree as E
import zipfile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def save(x):
    return E.tostring(x, encoding="utf-8", xml_declaration=True, standalone=True)


def portabilize(file):
    with zipfile.ZipFile(file) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    for name, raw in list(parts.items()):
        if not name.startswith("word/") or not name.endswith(".xml"):
            continue
        root = E.fromstring(raw)
        if name == "word/fontTable.xml":
            for f in list(root):
                root.remove(f)
            f = E.SubElement(root, W + "font", {W + "name": "Arial"})
            E.SubElement(f, W + "family", {W + "val": "swiss"})
            E.SubElement(f, W + "pitch", {W + "val": "variable"})
        elif name == "word/theme/theme1.xml":
            for f in list(root.iter(A + "font")):
                f.getparent().remove(f)
            for tag in ("latin", "ea", "cs"):
                for f in root.iter(A + tag):
                    f.set("typeface", "Arial" if tag == "latin" else "")
        elif name == "word/numbering.xml":
            for x in list(root):
                root.remove(x)
        else:
            for f in root.iter(W + "rFonts"):
                f.attrib.clear()
                f.set(W + "ascii", "Arial")
                f.set(W + "hAnsi", "Arial")
            for f in root.iter(W + "lang"):
                f.set(W + "eastAsia", "zh-CN")
            for f in root.iter(W + "themeFontLang"):
                f.set(W + "eastAsia", "zh-CN")
            if name == "word/settings.xml":
                for f in list(root.iter("{http://schemas.openxmlformats.org/officeDocument/2006/math}mathPr")):
                    f.getparent().remove(f)
                for f in root.iter(W + "compatSetting"):
                    if f.get(W + "name") == "compatibilityMode":
                        f.set(W + "val", "15")
            if name.startswith("word/styles"):
                for p in list(root.iter(W + "numPr")):
                    p.getparent().remove(p)
                for st in list(root.iter(W + "style")):
                    if st.get(W + "type") == "table" and st.get(W + "styleId") not in ("TableNormal", "TableGrid"):
                        st.getparent().remove(st)
            if name == "word/document.xml":
                for x in list(root.iter(W + "tblLook")):
                    for k, v in [
                        ("firstRow", "0"),
                        ("firstColumn", "0"),
                        ("lastRow", "0"),
                        ("lastColumn", "0"),
                        ("noHBand", "1"),
                        ("noVBand", "1"),
                        ("val", "0600"),
                    ]:
                        x.set(W + k, v)
                for x in root.iter(W + "tblPr"):
                    for element in ["tblBorders", "tblLayout", "tblCellMar", "tblLook"]:
                        t = x.find(W + element)
                        if t is not None:
                            x.remove(t)
                            x.append(t)
                for x in root.iter(W + "pPr"):
                    b = x.find(W + "pBdr")
                    if b is not None:
                        x.remove(b)
                        i = 0
                        for child in x:
                            if E.QName(child).localname not in [
                                "pStyle",
                                "keepNext",
                                "keepLines",
                                "pageBreakBefore",
                                "framePr",
                                "widowControl",
                                "numPr",
                                "suppressLineNumbers",
                            ]:
                                break
                            i += 1
                        x.insert(i, b)
        parts[name] = save(root)
    parts["word/stylesWithEffects.xml"] = parts["word/styles.xml"]
    with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in parts.items():
            z.writestr(n, b)
