#!/usr/bin/env python3
"""Validate one or all Agent Skills against https://agentskills.io/specification."""

from __future__ import annotations

import pathlib
import re
import sys

ALLOWED_FRONTMATTER_KEYS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REL_LINK_RE = re.compile(r"\]\(([^)#]+)\)")


def parse_frontmatter(lines: list[str]) -> tuple[dict, str]:
    if not lines or lines[0].strip() != "---":
        raise ValueError("Missing opening YAML frontmatter delimiter '---'")
    try:
        end_idx = lines[1:].index("---") + 1
    except ValueError as exc:
        raise ValueError("Missing closing YAML frontmatter delimiter '---'") from exc

    fm: dict = {}
    cur_map: str | None = None
    for raw in lines[1:end_idx]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.startswith("  ") and cur_map is not None:
            k, v = raw.strip().split(":", 1)
            fm[cur_map][k.strip()] = v.strip().strip("\"'")
        else:
            k, v = raw.split(":", 1)
            k, v = k.strip(), v.strip()
            if not v:
                fm[k] = {}
                cur_map = k
            else:
                fm[k] = v.strip("\"'")
                cur_map = None

    body = "\n".join(lines[end_idx + 1 :])
    return fm, body


def validate_skill(skill_dir: pathlib.Path) -> list[str]:
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"Missing SKILL.md in {skill_dir}"]

    lines = skill_md.read_text(encoding="utf-8").splitlines()
    try:
        fm, body = parse_frontmatter(lines)
    except ValueError as exc:
        return [str(exc)]

    unknown = set(fm.keys()) - ALLOWED_FRONTMATTER_KEYS
    if unknown:
        errors.append(f"Unknown frontmatter keys: {sorted(unknown)}")

    name = fm.get("name", "")
    if not isinstance(name, str) or not (1 <= len(name) <= 64) or not NAME_RE.fullmatch(name):
        errors.append(f"Invalid name '{name}' (must match ^[a-z0-9]+(-[a-z0-9]+)*$, 1..64 chars)")
    if name != skill_dir.name:
        errors.append(f"Frontmatter name '{name}' != directory name '{skill_dir.name}'")

    desc = fm.get("description", "")
    if not isinstance(desc, str) or not (1 <= len(desc) <= 1024):
        errors.append(f"Invalid description length ({len(desc) if isinstance(desc, str) else 'non-str'}; must be 1..1024)")

    compat = fm.get("compatibility")
    if compat is not None and (not isinstance(compat, str) or len(compat) > 500):
        errors.append("Invalid compatibility (must be string <= 500 chars)")

    meta = fm.get("metadata")
    if meta is not None:
        if not isinstance(meta, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in meta.items()):
            errors.append("Invalid metadata (must be string-to-string map)")

    if len(lines) > 500:
        errors.append(f"SKILL.md has {len(lines)} lines (spec recommends <= 500 lines)")

    for target in REL_LINK_RE.findall(body):
        if target.startswith(("http://", "https://", "mailto:", "file://")):
            continue
        if not (skill_dir / target).exists():
            errors.append(f"Broken relative link in SKILL.md: {target}")

    return errors


def main(argv: list[str]) -> int:
    repo_root = pathlib.Path(__file__).resolve().parent.parent
    if len(argv) > 1:
        targets = [pathlib.Path(p).resolve() for p in argv[1:]]
    else:
        skills_root = repo_root / "skills"
        targets = sorted(p for p in skills_root.iterdir() if p.is_dir() and not p.name.startswith(".")) if skills_root.is_dir() else []

    if not targets:
        print("No skill directories found to validate.")
        return 1

    failed = 0
    for d in targets:
        errs = validate_skill(d)
        if errs:
            failed += 1
            print(f"[FAIL] {d.name}")
            for e in errs:
                print(f"  - {e}")
        else:
            line_count = len((d / "SKILL.md").read_text(encoding="utf-8").splitlines())
            print(f"[PASS] {d.name} ({line_count} lines)")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
