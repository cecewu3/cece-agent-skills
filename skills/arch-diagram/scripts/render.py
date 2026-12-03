#!/usr/bin/env python3
"""Check a local JSON diagram and optionally create a PNG from its generated page."""

import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from html.parser import HTMLParser


class Diagnostics(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.data = []

    def handle_starttag(self, tag, attrs):
        if tag == "pre" and dict(attrs).get("id") == "__diag":
            self.inside = True

    def handle_endtag(self, tag):
        if tag == "pre":
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.data.append(data)


def find_browser():
    override = os.environ.get("CHROME")
    if override:
        path = Path(override)
        if path.is_absolute() and path.is_file() and os.access(path, os.X_OK):
            return str(path)
        raise ValueError("CHROME must be an absolute path to a trusted browser executable")
    for name in ("google-chrome", "chromium", "chromium-browser", "msedge", "chrome"):
        found = shutil.which(name)
        if found:
            return str(Path(found).resolve())
    locations = [
        Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        Path("/Applications/Chromium.app/Contents/MacOS/Chromium"),
        Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
    ]
    for key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        if os.environ.get(key):
            for name in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"):
                locations.append(Path(os.environ[key]) / name)
    for path in locations:
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    raise ValueError("Install a trusted local Chrome/Chromium or set CHROME to its absolute executable path")


def run(args, work, env, name, stdout=subprocess.DEVNULL):
    with tempfile.TemporaryFile() as errors:
        result = subprocess.run(args, cwd=work, env=env, stdin=subprocess.DEVNULL,
                                stdout=stdout, stderr=errors, timeout=35, check=False)
        if result.returncode:
            errors.seek(0)
            detail = errors.read(1600).decode("utf-8", errors="replace").strip()
            raise ValueError(f"{name} failed ({result.returncode}). {detail}")


def render(spec, output, theme, scale, work):
    # Build only from a local JSON file, using our sibling compiler. The browser
    # never navigates to a user-supplied URL or a pre-existing HTML document.
    browser = find_browser()
    node = shutil.which("node")
    if not node:
        raise ValueError("Node.js is required to compile the local JSON spec")
    env = {key: value for key, value in os.environ.items() if key in {
        "PATH", "SystemRoot", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "LANG", "LC_ALL",
        "HOME", "USERPROFILE", "TMPDIR", "TMP", "TEMP", "DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR",
    }}
    env.update(XDG_CONFIG_HOME=str(work / "config"), XDG_CACHE_HOME=str(work / "cache"))
    page = work / "diagram.html"
    build = Path(__file__).resolve().with_name("build.mjs")
    compile_args = [node, str(build), str(spec), str(page)]
    if theme is not None:
        compile_args.extend(["--theme", theme])
    run(compile_args, work, env, "Diagram compiler")

    # The compiler provides the restrictive page CSP. No debugging endpoint
    # is opened, and the browser uses its normal OS sandbox and a new profile.
    flags = [browser, "--headless", "--disable-background-networking", "--disable-component-update",
             "--disable-sync", "--disable-extensions", "--no-first-run", "--no-default-browser-check",
             "--hide-scrollbars", "--host-resolver-rules=MAP * ~NOTFOUND",
             "--virtual-time-budget=2500", "--user-data-dir=" + str(work / "profile")]
    url = page.as_uri() + "?check"
    parser = Diagnostics()
    with tempfile.TemporaryFile() as dom:
        run(flags + ["--window-size=1400,1000", "--dump-dom", url], work, env, "Sandboxed browser", dom)
        dom.seek(0)
        raw = dom.read(16 * 1024 * 1024 + 1)
        if len(raw) > 16 * 1024 * 1024:
            raise ValueError("Rendered page exceeds the layout-check size limit")
        parser.feed(raw.decode("utf-8"))
        parser.close()
    if not parser.data:
        raise ValueError("Browser did not produce layout information; check that the generated page runs locally")
    diag = json.loads("".join(parser.data))
    width, height = diag.get("width"), diag.get("height")
    if not all(type(d) is int and 1 <= d <= 16384 for d in (width, height)):
        raise ValueError("Invalid or oversized diagram dimensions")
    issues, warnings = diag.get("issues"), diag.get("warnings")
    if not all(isinstance(items, list) and all(isinstance(s, str) for s in items) for items in (issues, warnings)):
        raise ValueError("Invalid browser layout diagnostics")
    print(f"Canvas {width} × {height}")
    for message in warnings:
        print("Warning:", message)
    for message in issues:
        print("Layout issue:", message)
    if output:
        width, height = width + 32, height + 48
        if width * height * scale * scale > 20_000_000:
            raise ValueError("PNG exceeds 20 million pixels; reduce --scale or diagram dimensions")
        image = work / "render.png"
        run(flags + [f"--force-device-scale-factor={scale}", f"--window-size={width},{height}",
                     "--screenshot=" + str(image), url], work, env, "PNG renderer")
        with image.open("rb") as source:
            header = source.read(24)
            if (len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR"
                    or struct.unpack(">II", header[16:24]) != (width * scale, height * scale)):
                raise ValueError("Browser returned an incomplete PNG or unexpected dimensions")
            source.seek(0)
            with output.open("xb") as dest:
                shutil.copyfileobj(source, dest)
        print(f"{'Draft PNG' if issues else 'PNG'}: {output} ({width * scale} × {height * scale})")
    print(f"{len(issues)} layout issue(s)")
    return 1 if issues else 0


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("spec", type=Path)
    cli.add_argument("output", type=Path, nargs="?", help="new .png file; omit for diagnostics only")
    cli.add_argument("--theme", help="bundled theme name")
    cli.add_argument("--scale", type=int, choices=(1, 2), default=1)
    args = cli.parse_args()
    try:
        if args.spec.suffix.lower() != ".json" or args.spec.is_symlink() or not args.spec.is_file():
            raise ValueError("Expected a local JSON spec file")
        if args.output and (args.output.suffix.lower() != ".png" or os.path.lexists(args.output)):
            raise ValueError("Expected a new .png output file")
        with tempfile.TemporaryDirectory(prefix="arch-diagram-") as temp:
            return render(args.spec.absolute(), args.output, args.theme, args.scale, Path(temp))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"Render failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
