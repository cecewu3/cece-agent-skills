"""Generate editable draw.io vertices/edges and matching print illustrations locally."""

from lxml import etree as E
import fitz
import shutil
from budget import require


def diagram(root, folder, key, label, names, edges):
    g = E.SubElement(
        E.SubElement(root, "diagram", id=key, name=label),
        "mxGraphModel",
        grid="1",
        page="1",
        pageWidth="1000",
        pageHeight="340",
        math="0",
    )
    tree = E.SubElement(g, "root")
    E.SubElement(tree, "mxCell", id="0")
    E.SubElement(tree, "mxCell", id="1", parent="0")
    doc = fitz.open()
    page = doc.new_page(width=1000, height=340)

    def rgb(hexcolor):
        return tuple(int(hexcolor[i : i + 2], 16) / 255 for i in (0, 2, 4))

    for i, (src, dst, color) in enumerate(edges):
        st = "endArrow=none;startArrow=none;strokeColor=#" + color + ";strokeWidth=2.4;rounded=0;"
        a = names[src]
        b = names[dst]
        if a[1] != b[1]:
            st += "exitX=0.5;exitY=1;entryX=0.5;entryY=0;"
        c = E.SubElement(tree, "mxCell", id=f"link{i}", edge="1", parent="1", source=src, target=dst, style=st)
        E.SubElement(c, "mxGeometry", {"relative": "1", "as": "geometry"})
        page.draw_line(a[:2], b[:2], width=2.6, color=rgb(color))
    for k, (x, y, w, name) in names.items():
        st = "rounded=0;whiteSpace=wrap;html=0;align=center;verticalAlign=middle;fillColor=#FFFFFF;strokeColor=#555B61;strokeWidth=2;fontSize=21;fontFamily=Arial;"
        c = E.SubElement(tree, "mxCell", id=k, vertex="1", parent="1", value=name, style=st)
        E.SubElement(
            c,
            "mxGeometry",
            {"x": str(x - w / 2), "y": str(y - 24), "width": str(w), "height": "48", "as": "geometry"},
        )
        rect = fitz.Rect(x - w / 2, y - 24, x + w / 2, y + 24)
        page.draw_rect(rect, color=rgb("555B61"), width=1.9, fill=(1, 1, 1))
        fs = min(22, (w - 14) / len(name))
        page.insert_text(
            (x - len(name) * fs / 2, y + fs * 0.34), name, fontname="china-s", fontsize=fs, color=rgb("1C2025")
        )
    page.get_pixmap(matrix=fitz.Matrix(2.2, 2.2)).save(folder / (key + ".png"))
    doc.close()


def generate(folder, wifi, source=None):
    if source:
        for fn in ["现网.png", "目标.png", "网络拓扑.drawio"]:
            f = source / fn
            require(f.is_file() and not f.is_symlink(), f"需配套提供 {fn}")
            shutil.copyfile(f, folder / fn)
        return
    root = E.Element("mxfile", host="app.diagrams.net", compressed="false")
    grey = "60676D"
    blue = "1568B3"
    green = "008574"
    bottom = "有线终端及无线接入点" if wifi else "有线业务终端"
    a = {
        "up": (500, 32, 342, "现有业务网络与出口"),
        "core": (500, 122, 222, "现网汇接设备"),
        "a": (270, 212, 222, "区域接入一"),
        "b": (730, 212, 222, "区域接入二"),
        "x": (270, 304, 286, bottom),
        "y": (730, 304, 286, bottom),
    }
    diagram(
        root,
        folder,
        "现网",
        "现网逻辑拓扑",
        a,
        [("up", "core", grey), ("core", "a", grey), ("core", "b", grey), ("a", "x", grey), ("b", "y", grey)],
    )
    del a["core"]
    a.update(c1=(270, 122, 222, "核心交换机一"), c2=(730, 122, 222, "核心交换机二"))
    diagram(
        root,
        folder,
        "目标",
        "目标逻辑拓扑",
        a,
        [
            ("up", "c1", grey),
            ("up", "c2", grey),
            ("c1", "c2", grey),
            ("c1", "a", blue),
            ("c2", "a", green),
            ("c1", "b", blue),
            ("c2", "b", green),
            ("a", "x", grey),
            ("b", "y", grey),
        ],
    )
    E.ElementTree(root).write(str(folder / "网络拓扑.drawio"), encoding="utf-8", xml_declaration=True)
