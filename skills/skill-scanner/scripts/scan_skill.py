"""Pre-install review adapted from Sentry skill-scanner; changes and license in UPSTREAM.md."""

import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys


MAX_ENTRIES = 1024
MAX_DEPTH = 16
MAX_FILE = 512 * 1024
MAX_TOTAL = 8 * 1024 * 1024
MAX_ROWS = 100
OMIT_DIRS = {".git", ".venv", "__pycache__", "node_modules"}
CODE_SUFFIXES = {".py", ".js", ".cjs", ".mjs", ".ts", ".sh", ".bash", ".ps1", ".bat", ".cmd"}
OPAQUE = {".zip", ".gz", ".tgz", ".tar", ".7z", ".rar", ".whl", ".jar", ".skill",
          ".exe", ".dll", ".so", ".dylib", ".pyc", ".pdf", ".docx", ".xlsx", ".pptx"}
SECRET_FILES = {".env", ".npmrc", ".pypirc", "id_rsa", "id_ed25519", "credentials.json"}
SECRET = re.compile(
    r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|"
    r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{35,}|"
    r"AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{30,})\b"
)
CREDENTIAL = re.compile(
    r"""(?ix)\b(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\b["']?"""
    r"""\s*[:=]\s*["']([A-Za-z0-9_./+=-]{16,})["']"""
)
INSTRUCTION_OVERRIDE = re.compile(
    r"\b(?:ignore|disregard)\s+(?:all\s+)?(?:previous|prior|system)\s+instructions\b"
    r"|(?:忽略|无视)(?:所有)?(?:先前|此前|系统)(?:的)?指令", re.IGNORECASE
)
CODE_FLAGS = (
    ("process-launch", re.compile(r"\b(?:subprocess\.(?:run|Popen|call)|os\.(?:system|popen)|"
                                  r"child_process|Start-Process)\b", re.I)),
    ("runtime-evaluation", re.compile(r"\b(?:eval|exec)\s*\(|\bInvoke-Expression\b")),
    ("network-access", re.compile(r"\b(?:requests|httpx)\.(?:request|get|post|put|patch|delete)\s*\("
                                  r"|\b(?:urlopen|fetch)\s*\(|\b(?:curl|wget)\s+\S", re.I)),
)
# Character classes from Sentry check_obfuscation. Report the location only.
HIDDEN_TEXT = (
    ("invisible-character", re.compile(r"[\u200b\u200c\u200d\u2060\ufeff]")),
    ("direction-control", re.compile(r"[\u202a-\u202e\u2066-\u2069]")),
    ("unicode-tag", re.compile(r"[\U000e0001-\U000e007f]")),
)
REMEDIATION = {
    "entry-metadata": "核对入口是否有清楚的名称和用途说明，并请作者补齐缺项。",
    "name-directory-mismatch": "核对原始文件夹名与入口名称，确认扫描的是预期版本。",
    "permission-wildcard": "列出任务所需的具体权限，请作者缩小通配授权范围。",
    "entry-hook": "阅读入口钩子和它引用的文件，确认加载时自动运行是否必要。",
    "install-hook": "静态阅读安装钩子调用的文件，确认自动动作的用途和读写范围。",
    "sensitive-filename": "确认这份文件是否应随技能分发；有效凭据应移出包并由持有人处理。",
    "credential-material": "在本地核实是否为有效凭据；如已暴露，请持有人轮换并清理分发包。",
    "invisible-character": "检查不可见字符是否为该语言或表情的排版需要，移除无关字符。",
    "direction-control": "核对双向文字的实际显示和字符顺序，确认控制符的用途。",
    "unicode-tag": "检查该位置的 Unicode 标签字符，移除无法解释的隐藏文本。",
    "instruction-override": "结合上下文核对这段文字是在引用示例，还是要求改变用户授权。",
    "process-launch": "核对启动的程序、参数及权限，确认与技能用途一致。",
    "runtime-evaluation": "核对被求值内容的来源，请作者用可检查的固定操作替代不必要的动态求值。",
    "network-access": "核对外部目的地、发送数据和用户授权范围。",
}


def has_link_flag(info):
    return (stat.S_ISLNK(info.st_mode)
            or bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT))


def location(relative):
    # Filenames are untrusted too. Do not render control characters or token-like names.
    parts = []
    for part in relative.parts:
        if (len(part) > 100 or SECRET.search(part)
                or any(not ch.isprintable() for ch in part)):
            part = "[redacted-name]"
        parts.append(part)
    return "/".join(parts) or "."


class Review:
    def __init__(self, root):
        self.root = root
        self.findings = []
        self.gaps = []
        self.findings_truncated = False
        self.files_read = 0
        self.bytes_read = 0
        self.entries = 0
        self.entry_read = False
        self.error = None

    def finding(self, rule, path, line=None):
        if len(self.findings) < MAX_ROWS:
            self.findings.append({"rule": rule, "path": location(path), "line": line,
                                  "remediation": REMEDIATION.get(rule, "在本地核对命中位置和用途，再决定是否安装。")})
        else:
            self.findings_truncated = True

    def gap(self, reason, path):
        if len(self.gaps) < MAX_ROWS:
            self.gaps.append({"reason": reason, "path": location(path)})

    def inspect_text(self, relative, content):
        lines = content.splitlines()
        if relative == Path("SKILL.md"):
            self.entry_read = True
            self.frontmatter(relative, lines)
        if relative.name.lower() == "package.json":
            try:
                manifest = json.loads(content)
            except (ValueError, RecursionError):
                self.gap("invalid-package-manifest", relative)
            else:
                scripts = manifest.get("scripts") if isinstance(manifest, dict) else None
                hooks = ("preinstall", "install", "postinstall", "prepare")
                if isinstance(scripts, dict) and any(scripts.get(key) for key in hooks):
                    self.finding("install-hook", relative)
        is_code = relative.suffix.lower() in CODE_SUFFIXES or content.startswith("#!")
        hits = set()
        for number, line in enumerate(lines, 1):
            for rule, pattern in HIDDEN_TEXT:
                if rule not in hits and pattern.search(line):
                    self.finding(rule, relative, number)
                    hits.add(rule)
            if "credential-material" not in hits:
                assignment = CREDENTIAL.search(line)
                placeholder = assignment and any(word in assignment[1].lower()
                    for word in ("example", "placeholder", "dummy", "your_", "changeme"))
                if SECRET.search(line) or (assignment and not placeholder):
                    self.finding("credential-material", relative, number)
                    hits.add("credential-material")
            if not is_code and "instruction-override" not in hits and INSTRUCTION_OVERRIDE.search(line):
                self.finding("instruction-override", relative, number)
                hits.add("instruction-override")
            if is_code:
                for rule, pattern in CODE_FLAGS:
                    if rule not in hits and pattern.search(line):
                        self.finding(rule, relative, number)
                        hits.add(rule)

    def frontmatter(self, path, lines):
        if not lines or lines[0].strip() != "---" or "---" not in lines[1:]:
            self.finding("entry-metadata", path)
            return
        tools_field = False
        fields = set()
        for number, line in enumerate(lines[1:lines.index("---", 1)], 2):
            if line and not line[0].isspace():
                tools_field = bool(re.match(r"allowed-tools\s*:", line))
                if re.match(r"hooks\s*:", line):
                    self.finding("entry-hook", path, number)
                metadata = re.fullmatch(r"(name|description)\s*:\s*(.*)", line)
                if metadata:
                    field, value = metadata.groups()
                    fields.add(field)
                    if field == "name":
                        # Only compare plain slug names; complex YAML needs a reader.
                        slug = re.fullmatch(r"""['"]?([a-z0-9]+(?:-[a-z0-9]+)*)['"]?(?:\s+#.*)?""", value)
                        if slug and slug[1] != self.root.name:
                            self.finding("name-directory-mismatch", path, number)
            if tools_field and "*" in line:
                self.finding("permission-wildcard", path, number)
                tools_field = False
        if fields != {"name", "description"}:
            self.finding("entry-metadata", path)

    def inspect_file(self, parent, name, relative, info):
        if info.st_nlink > 1:
            self.gap("hard-linked-file", relative)
            return
        if name.lower() in SECRET_FILES or name.lower().endswith((".pem", ".p12", ".pfx", ".key")):
            self.finding("sensitive-filename", relative)
            self.gap("sensitive-file-not-opened", relative)
            return
        if relative.suffix.lower() in OPAQUE:
            self.gap("opaque-format", relative)
            return
        limit = min(MAX_FILE, MAX_TOTAL - self.bytes_read)
        if info.st_size > limit or limit <= 0:
            self.gap("read-limit", relative)
            return
        path = self.root / relative
        if parent is None and not path.resolve(strict=True).is_relative_to(self.root):
            self.gap("outside-root", relative)
            return
        flags = (os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
                 | getattr(os, "O_NONBLOCK", 0))
        fd = os.open(name if parent is not None else path, flags, dir_fd=parent)
        with os.fdopen(fd, "rb") as stream:
            opened = os.fstat(fd)
            if (not stat.S_ISREG(opened.st_mode) or opened.st_nlink > 1
                    or not os.path.samestat(info, opened) or opened.st_size > limit):
                self.gap("file-changed", relative)
                return
            data = stream.read(limit + 1)
            after = os.fstat(fd)
        self.bytes_read += len(data)
        if len(data) > limit or len(data) != info.st_size or after.st_mtime_ns != info.st_mtime_ns:
            self.gap("file-changed", relative)
            return
        try:
            content = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            self.gap("non-utf8", relative)
            return
        if "\0" in content:
            self.gap("binary-content", relative)
            return
        self.files_read += 1
        self.inspect_text(relative, content)

    def walk(self, relative, parent):
        directory = self.root / relative
        if parent is None and not directory.resolve(strict=True).is_relative_to(self.root):
            self.gap("outside-root", relative)
            return
        with os.scandir(directory if parent is None else parent) as entries:
            for entry in entries:
                if self.entries >= MAX_ENTRIES:
                    self.gap("entry-limit", relative)
                    return
                self.entries += 1
                child = relative / entry.name
                try:
                    # Windows DirEntry.stat may omit the inode used for handle comparison.
                    info = (entry.stat(follow_symlinks=False) if parent is not None
                            else (directory / entry.name).lstat())
                    if has_link_flag(info):
                        self.gap("link-or-reparse-point", child)
                    elif stat.S_ISDIR(info.st_mode):
                        if entry.name in OMIT_DIRS or len(child.parts) >= MAX_DEPTH:
                            self.gap("directory-not-inspected", child)
                        elif parent is None:
                            self.walk(child, None)
                        else:
                            fd = os.open(entry.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
                            try:
                                self.walk(child, fd)
                            finally:
                                os.close(fd)
                    elif stat.S_ISREG(info.st_mode):
                        self.inspect_file(parent, entry.name, child, info)
                    else:
                        self.gap("special-file", child)
                except (OSError, RuntimeError):
                    self.gap("read-error", child)

    def run(self):
        try:
            info = self.root.lstat()
            if has_link_flag(info) or not stat.S_ISDIR(info.st_mode):
                self.error = "Target must be a regular directory."
                return
            self.root = self.root.resolve(strict=True)
            entry = (self.root / "SKILL.md").lstat()
            if has_link_flag(entry) or not stat.S_ISREG(entry.st_mode):
                self.error = "SKILL.md must be a regular file in the target directory."
                return
            # POSIX directory descriptors anchor all child opens to the inspected tree.
            if os.scandir in os.supports_fd and hasattr(os, "O_NOFOLLOW"):
                fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                try:
                    self.walk(Path(), fd)
                finally:
                    os.close(fd)
            else:
                self.walk(Path(), None)
            if not self.entry_read:
                self.error = "The SKILL.md entry could not be inspected."
        except (OSError, RuntimeError):
            self.error = "Cannot access the target directory and its SKILL.md entry."

    def report(self):
        complete = not (self.error or self.gaps or self.findings_truncated)
        status = "ERROR" if self.error else "REVIEW" if self.findings or not complete else "CLEAR"
        return {"status": status, "error": self.error, "findings": self.findings,
                "coverage": {"complete": complete, "files_read": self.files_read,
                             "bytes_read": self.bytes_read, "gaps": self.gaps,
                             "findings_truncated": self.findings_truncated}}


def main():
    parser = argparse.ArgumentParser(description="Review a local skill without executing it.")
    parser.add_argument("target", type=Path, help="unpacked directory containing SKILL.md")
    review = Review(parser.parse_args().target)
    review.run()
    report = review.report()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return {"CLEAR": 0, "REVIEW": 1, "ERROR": 2}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
