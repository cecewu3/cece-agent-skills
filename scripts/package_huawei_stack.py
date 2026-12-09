"""Build the Huawei Stack plugin ZIPs from the same tracked source as individual skills."""

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

from package_skills import read_file, tracked_entries, tracked_packages, write_archive


ROOT = Path(__file__).resolve().parents[1]
STACKS = {
    "network": ("huawei", "huawei-network-stack"),
    "security": ("huawei-security", "huawei-security-stack"),
}
BUNDLES = {
    "antigravity": ("plugin", "plugin.json"),
    "claude": ("plugin", ".claude-plugin/plugin.json"),
    "codex": ("plugin", ".codex-plugin/plugin.json"),
    "cursor": ("plugin", ".cursor-plugin/plugin.json"),
    "gemini": ("plugin", "gemini-extension.json"),
    "opencode": ("bundle", "opencode.json"),
    "pi": ("plugin", "package.json"),
}


def stack_skills(templates, plugin):
    names = json.loads(read_file(templates, PurePosixPath("stack.json")))
    if (not isinstance(names, list) or not names or
            not all(isinstance(name, str) for name in names) or len(names) != len(set(names))):
        raise ValueError("Expected a nonempty list of unique Stack skill names")
    skills = ROOT / "skills"
    packages = tracked_packages(skills)
    unknown = set(names) - packages.keys()
    if unknown:
        raise ValueError(f"Unknown Stack skills: {', '.join(sorted(unknown))}")
    return [
        (plugin / "skills" / path, mode, read_file(skills, path))
        for name in sorted(names)
        for path, mode in packages[name]
    ]


def template_files(templates, plugin, client, kind, manifest_name, version):
    template = templates / client
    manifest = PurePosixPath(manifest_name)
    files = tracked_entries(template)
    if manifest not in files:
        raise ValueError(f"Missing tracked plugin manifest for {client}: {manifest}")
    for path, (mode, stage) in sorted(files.items()):
        if stage != b"0" or mode != b"100644" or path.parts[0] == "skills":
            raise ValueError(f"Expected a tracked template outside skills/: {client}/{path}")
        content = read_file(template, path)
        if path == manifest and kind == "plugin":
            metadata = json.loads(content)
            if metadata.get("version") != "0.0.0":
                raise ValueError(f"Expected version placeholder 0.0.0 in {client}/{manifest}")
            metadata["version"] = version
            content = (json.dumps(metadata, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        yield plugin / path, int(mode, 8), content


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--stack", choices=STACKS, default="network", help="Choose the network or security Stack.")
    parser.add_argument("--version", default="0.0.0", help="Package version, such as 1.4.0")
    args = parser.parse_args()
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", args.version):
        parser.error("--version must be a three-part version without a v prefix")
    try:
        directory, artifact_prefix = STACKS[args.stack]
        templates = ROOT / "plugins" / directory
        plugin = PurePosixPath(directory)
        skills = stack_skills(templates, plugin)
        plugins = {
            f"{artifact_prefix}-{client}-{kind}.zip": list(
                template_files(templates, plugin, client, kind, manifest, args.version)
            )
            for client, (kind, manifest) in BUNDLES.items()
        }
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for filename, files in plugins.items():
            destination = args.output_dir / filename
            write_archive(destination, files + skills)
            print(destination)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
