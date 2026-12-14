"""Minimal frontmatter parser for SKILL.md (stdlib only, no YAML dependency)."""

from __future__ import annotations


class SkillFormatError(Exception):
    pass


def _parse_scalar(value):
    value = value.strip()
    if value in ("", "null", "~"):
        return None
    if value.lower() in ("true", "false"):
        return value.lower() == "true"
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        pass
    return value.strip("\"'")


def _parse_lines(lines):
    data = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.strip().startswith("#"):
            i += 1
            continue
        if ":" not in line:
            raise SkillFormatError("Cannot parse line: " + repr(line))
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if value == "":
            items = []
            j = i + 1
            while j < len(lines) and lines[j].strip().startswith("- "):
                items.append(_parse_scalar(lines[j].strip()[2:]))
                j += 1
            data[key] = items if items else None
            i = j
        else:
            data[key] = _parse_scalar(value)
            i += 1
    return data


def parse_skill_md(text):
    """Return (frontmatter_dict, body). Raises SkillFormatError."""
    if not text.startswith("---"):
        raise SkillFormatError("SKILL.md must start with a '---' frontmatter block")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise SkillFormatError("SKILL.md has an unterminated frontmatter block")
    _, fm, body = parts
    return _parse_lines(fm.strip("\n").split("\n")), body.strip("\n")
