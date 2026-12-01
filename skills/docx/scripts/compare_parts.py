"""List package parts that differ between two Word files, without extracting them."""

import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import BadZipFile, ZipFile


def part_digests(path):
    digests = {}
    with ZipFile(path) as package:
        for part in package.infolist():
            if part.is_dir():
                continue
            if part.filename in digests:
                raise ValueError(f"{path} contains duplicate part {part.filename}")
            digest = sha256()
            with package.open(part) as stream:
                for block in iter(lambda: stream.read(65536), b""):
                    digest.update(block)
            digests[part.filename] = digest.digest()
    if not {"[Content_Types].xml", "_rels/.rels"}.issubset(digests):
        raise ValueError(f"{path} is missing required Open XML package parts")
    return digests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("revised", type=Path)
    args = parser.parse_args()
    try:
        old = part_digests(args.original)
        new = part_digests(args.revised)
        differences = []
        for name in sorted(old.keys() | new.keys()):
            if name not in old:
                differences.append(f"added: {name}")
            elif name not in new:
                differences.append(f"removed: {name}")
            elif old[name] != new[name]:
                differences.append(f"changed: {name}")
        print("\n".join(differences) if differences else "All package parts match.")
    except (OSError, RuntimeError, ValueError, BadZipFile) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
