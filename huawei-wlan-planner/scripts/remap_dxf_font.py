"""为一个文本 DXF 的指定 STYLE 字段生成独立的 SHX 替换副本。"""

import argparse
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile


def records(data):
    """按 DXF 组码 0 分段，保留每个值在输入流中的字节位置。"""
    stream = BytesIO(data)
    fields = []
    while code_line := stream.readline():
        if stream.tell() == len(code_line):
            code_line = code_line.removeprefix(b"\xef\xbb\xbf")
        if not code_line.strip() and not data[stream.tell():].strip():
            break
        if not re.fullmatch(rb"[ \t]*\d{1,4}[ \t]*\r?\n", code_line):
            raise ValueError("组码行无效；需要 LF 或 CRLF 的文本 DXF")
        code = int(code_line)
        if code == 0 and fields:
            yield fields
            fields = []
        pos = stream.tell()
        line = stream.readline()
        if not line:
            raise ValueError("DXF 组码缺少值")
        fields.append((code, line.removesuffix(b"\n").removesuffix(b"\r"), pos))
    if fields:
        yield fields


def values(fields, code):
    return [(val, pos) for key, val, pos in fields if key == code]


def one(fields, code):
    matches = values(fields, code)
    if len(matches) != 1:
        raise ValueError(f"所选记录的组码 {code} 缺失或重复")
    return matches[0]


def header_encoding(section):
    variables = {value: section[i + 1][1] for i, (code, value, _) in enumerate(section[:-1])
                 if code == 9 and value in {b"$ACADVER", b"$DWGCODEPAGE"}}
    version = variables.get(b"$ACADVER", b"")
    if not re.fullmatch(rb"AC\d{4}", version):
        raise ValueError("HEADER 缺少可识别的 $ACADVER")
    if int(version[2:]) >= 1021:
        return "utf-8"
    codepage = variables.get(b"$DWGCODEPAGE", b"ANSI_1252")
    match = re.fullmatch(rb"ANSI_(874|932|936|949|950|125[0-8])", codepage)
    if match is None:
        raise ValueError("旧 DXF 的字符编码未经支持")
    return "cp" + match[1].decode("ascii")


def find_style(data, name):
    section = table = None
    encoding = None
    matches = []
    eof = False
    for fields in records(data):
        code, kind, _ = fields[0]
        if code != 0:  # 文件开头允许注释
            if not all(tag == 999 for tag, _, _ in fields):
                raise ValueError("DXF 开头不是记录或注释")
            continue
        if eof:
            raise ValueError("EOF 后还有其他记录")
        kind = kind.strip()
        if kind == b"SECTION":
            if section:
                raise ValueError("SECTION 嵌套异常")
            names = values(fields, 2)
            if not names:
                raise ValueError("SECTION 缺少名称")
            section = names[0][0].strip()  # HEADER 自身可能含有其他组码 2
            if section == b"HEADER":
                encoding = header_encoding(fields)
        elif kind == b"ENDSEC":
            if table or not section:
                raise ValueError("SECTION/TABLE 边界异常")
            section = None
        elif kind == b"TABLE" and section == b"TABLES":
            if table:
                raise ValueError("TABLE 嵌套异常")
            table = one(fields, 2)[0].strip()
        elif kind == b"ENDTAB":
            table = None
        elif kind == b"STYLE" and section == b"TABLES" and table == b"STYLE":
            if encoding is None:
                raise ValueError("STYLE 表之前未找到有效 HEADER")
            if one(fields, 2)[0].decode(encoding).casefold() == name.casefold():
                matches.append(fields)
        elif kind == b"EOF":
            if section or table:
                raise ValueError("DXF 未关闭 SECTION/TABLE")
            eof = True
    if not eof or len(matches) != 1:
        raise ValueError(f"要求完整 DXF 且恰好命中一个文字样式，实际命中 {len(matches)} 个")
    return matches[0], encoding


def filename(name):
    if (not name.strip() or name != name.strip() or not name.lower().endswith(".shx")
            or any(ord(c) < 32 or c in '<>:"/\\|?*' for c in name)):
        raise ValueError("字体字段须为非空 .shx 文件基本名")
    return name


def remap(source, output, style, slot, old, target):
    if not style.strip() or source.suffix.lower() != ".dxf" or output.suffix.lower() != ".dxf":
        raise ValueError("请指定非空样式名以及两个 .dxf 路径")
    if os.path.lexists(output):
        raise ValueError("输出已存在，请选用新文件名")
    filename(old)
    new = filename(target.name)
    if old.casefold() == new.casefold():
        raise ValueError("源与目标字体同名，没有可执行的替换")
    if not target.is_file():
        raise ValueError("找不到目标 SHX 文件")
    expected = b"AutoCAD-86 " + (b"bigfont" if slot == "bigfont" else b"unifont") + b" 1.0\r\n\x1a"
    with target.open("rb") as file:
        if file.read(len(expected)) != expected or not file.read(1):
            raise ValueError("目标 SHX 文件头或类型不匹配；主字体仅接受 unifont 1.0，大字体仅接受 bigfont 1.0")

    data = source.read_bytes()
    if b"\0" in data:
        raise ValueError("只支持文本 DXF")
    fields, encoding = find_style(data, style)
    if int(one(fields, 70)[0]) & (1 | 16 | 32):
        raise ValueError("选中的记录是形文件或外部参照样式")
    if any(tag == 1001 and val.strip().upper() == b"ACAD" for tag, val, _ in fields):
        raise ValueError("所选样式带 ACAD 扩展元数据，需要人工核对字体定义")
    filename(one(fields, 3)[0].decode(encoding))
    original, pos = one(fields, 4 if slot == "bigfont" else 3)
    if original.decode(encoding) != old:
        raise ValueError("所选字段与 --from-shx 不完全相同，未替换")
    replacement = new.encode(encoding)
    # 同目录校验后再发布；出现同名目标时保留对方文件。
    parts = memoryview(data)[:pos], replacement, memoryview(data)[pos + len(original):]
    digest = hashlib.sha256()
    staged = NamedTemporaryFile(dir=output.parent, prefix=".remap-font-", delete=False)
    staging = Path(staged.name)
    try:
        with staged:
            for part in parts:
                digest.update(part)
                staged.write(part)
        with staging.open("rb") as saved:
            actual = hashlib.sha256()
            while chunk := saved.read(1024 * 1024):
                actual.update(chunk)
        if actual.digest() != digest.digest():
            raise OSError("写后重读校验失败")
        if os.name == "nt":
            # Windows rename refuses an existing destination, including on exFAT.
            os.rename(staging, output)
        else:
            os.link(staging, output)
    finally:
        staging.unlink(missing_ok=True)
    return {"样式": style, "字段": slot, "原字体": old, "目标字体": new, "输出": str(output),
            "输出SHA256": digest.hexdigest(), "输入SHA256": hashlib.sha256(data).hexdigest(),
            "验证": "输出重读与仅替换所选字段的预期字节一致。字形显示、MTEXT 行内字体及排版需在 CAD 中验证。"}


def main():
    from cli_output import configure_output

    configure_output()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--style", required=True)
    parser.add_argument("--slot", choices=("primary", "bigfont"), required=True)
    parser.add_argument("--from-shx", required=True)
    parser.add_argument("--to-shx", type=Path, required=True, help="选择已有的本地 SHX 文件")
    args = parser.parse_args()
    try:
        result = remap(args.input, args.output, args.style, args.slot, args.from_shx, args.to_shx)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"无法替换：{exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
