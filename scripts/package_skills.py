"""Build one importable ZIP per skill from its Git-tracked working-tree files."""

import argparse
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def tracked_entries(directory):
    entries = subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=directory)
    files = {}
    for entry in entries.split(b"\0"):
        if entry:
            metadata, name = entry.split(b"\t", 1)
            mode, _, stage = metadata.split()
            files[PurePosixPath(name.decode("utf-8"))] = (mode, stage)
    return files


def tracked_packages(skills_dir):
    # Git paths relative to skills/ are also the paths required inside each ZIP.
    files = tracked_entries(skills_dir)
    packages = {p.parts[0]: [] for p in files if len(p.parts) == 2 and p.name == "SKILL.md"}
    for path, (mode, stage) in sorted(files.items()):
        if path.parts[0] in packages:
            if stage != b"0" or mode not in (b"100644", b"100755"):
                raise ValueError(f"Expected a regular tracked file without merge conflicts: {path}")
            packages[path.parts[0]].append((path, int(mode, 8)))
    if not packages:
        raise ValueError("No tracked skills/<skill-name>/SKILL.md found")
    return packages


def read_file(root, path):
    source = root / path
    if source.resolve() != source or not source.is_file():
        raise ValueError(f"Missing regular working-tree file: {path}")
    return source.read_bytes()


def write_archive(destination, entries):
    # Replace an existing package only after the entire ZIP is successfully closed.
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp_dir:
        archive = Path(temp_dir) / destination.name
        with ZipFile(archive, "w") as output:
            for path, mode, content in entries:
                info = ZipInfo(path.as_posix())
                info.create_system = 3
                info.external_attr = mode << 16
                output.writestr(info, content, compress_type=ZIP_DEFLATED)
        archive.replace(destination)


def write_package(root, destination, files):
    write_archive(destination, ((path, mode, read_file(root, path)) for path, mode in files))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True, help="Directory for the skill ZIP files")
    args = parser.parse_args()
    skills_dir = Path(__file__).resolve().parents[1] / "skills"
    try:
        packages = tracked_packages(skills_dir)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for skill_name, files in sorted(packages.items()):
            destination = args.output_dir / f"{skill_name}.zip"
            write_package(skills_dir, destination, files)
            print(destination)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
