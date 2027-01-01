"""Check the package inventory and embedded versions before uploading CI artifacts."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from package_huawei_stack import BUNDLES, STACKS
from package_skills import tracked_packages


def inventory(skills, plugins, version):
    names = tracked_packages(Path(__file__).resolve().parents[1] / "skills")
    expected = {f"{name}.zip": (skills, f"{name}/SKILL.md", False) for name in names}
    for directory, prefix in STACKS.values():
        for client, (kind, manifest) in BUNDLES.items():
            filename = f"{prefix}-{client}-{kind}.zip"
            if filename in expected:
                raise ValueError("Duplicate artifact name")
            expected[filename] = (plugins, f"{directory}/{manifest}", kind == "plugin")
    if set(skills.glob("*.zip")) | set(plugins.glob("*.zip")) != {folder / name for name, (folder, _, _) in expected.items()}:
        raise ValueError("Missing or unexpected skill/plugin ZIP")
    digests = {}
    for name, (folder, entry, versioned) in expected.items():
        path = folder / name
        with ZipFile(path) as archive:
            if archive.testzip() or len(set(archive.namelist())) != len(archive.namelist()):
                raise ValueError(f"Corrupt or duplicate entries in {name}")
            content = archive.read(entry)
            if versioned and json.loads(content)["version"] != version:
                raise ValueError(f"Unexpected embedded version in {name}")
        digests[name] = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
    return digests


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--skills", type=Path, default=Path("dist"))
    parser.add_argument("--plugins", type=Path, default=Path("plugin-dist"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    manifest = inventory(args.skills, args.plugins, args.version)
    print(f"Verified {len(manifest)} ZIPs for {args.version}")
    if args.output:
        with args.output.open("a", encoding="utf-8") as stream:
            print("digests=" + json.dumps(manifest, sort_keys=True), file=stream)
