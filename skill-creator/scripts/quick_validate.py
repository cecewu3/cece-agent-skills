"""Read-only entry metadata check, adapted from Anthropic's skill-creator.

This version checks UTF-8, the directory name and nonempty descriptions.
Task quality, client dispatch and resources need separate review.
"""

import argparse
from pathlib import Path
import re
import sys


def validate_skill(folder):
    import yaml

    entry = folder / "SKILL.md"
    lines = entry.read_text(encoding="utf-8-sig").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("SKILL.md must start with YAML between two --- lines.")
    end = lines.index("---", 1)
    metadata = yaml.safe_load("\n".join(lines[1:end]))
    if not isinstance(metadata, dict):
        raise ValueError("Frontmatter must be a YAML mapping.")
    name = metadata.get("name")
    if (not isinstance(name, str) or len(name) > 64
            or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)):
        raise ValueError("name must be a lowercase identifier of at most 64 characters.")
    if name != folder.resolve().name:
        raise ValueError("name must match the skill directory name.")
    description = metadata.get("description")
    if not isinstance(description, str) or not description.strip() or len(description) > 1024:
        raise ValueError("description must contain 1 to 1024 characters.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="directory containing SKILL.md")
    folder = parser.parse_args().folder
    try:
        import yaml
    except ModuleNotFoundError:
        parser.exit(2, "This optional check needs PyYAML. You can review the file manually.\n")
    try:
        validate_skill(folder)
    except (OSError, ValueError, yaml.YAMLError) as error:
        print(f"Invalid skill entry: {error}", file=sys.stderr)
        return 1
    print("Basic skill metadata checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
