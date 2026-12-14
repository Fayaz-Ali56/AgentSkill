"""Local skill registry: publish, search, index.

A registry is a directory (or a git repo) containing an index.json and
.skill zip packages. No server required - the whole registry can live in
a git repository.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from .core import Skill, SkillError, package_skill

INDEX_FILE = "index.json"


def _load_index(registry: Path) -> dict:
    idx = registry / INDEX_FILE
    if not idx.exists():
        return {"skills": []}
    return json.loads(idx.read_text(encoding="utf-8"))


def _save_index(registry: Path, index: dict):
    (registry / INDEX_FILE).write_text(
        json.dumps(index, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def publish_skill(skill: Skill, registry) -> Path:
    registry = Path(registry)
    registry.mkdir(parents=True, exist_ok=True)
    pkg = package_skill(skill, registry)
    index = _load_index(registry)
    entries = [e for e in index["skills"] if not (e["name"] == skill.name and e["version"] == skill.version)]
    entries.append({
        "name": skill.name,
        "version": skill.version,
        "description": skill.description,
        "tags": skill.tags,
        "source": pkg.name,
    })
    index["skills"] = sorted(entries, key=lambda e: (e["name"], e["version"]))
    _save_index(registry, index)
    return pkg


def search_registry(query: str, registry):
    registry = Path(registry)
    index = _load_index(registry)
    q = query.lower()
    hits = []
    for e in index["skills"]:
        haystack = " ".join([e.get("name", ""), e.get("description", ""), " ".join(e.get("tags", []))]).lower()
        if q in haystack:
            hits.append(e)
    return hits


def install_from_registry(name: str, registry, version: str | None = None):
    from .core import _install_from_dir

    registry = Path(registry)
    index = _load_index(registry)
    candidates = [e for e in index["skills"] if e["name"] == name]
    if version:
        candidates = [e for e in candidates if e["version"] == version]
    if not candidates:
        raise SkillError("skill not found in registry: " + name)
    entry = candidates[-1]
    pkg = registry / entry["source"]
    if not pkg.exists():
        raise SkillError("registry package missing: " + str(pkg))
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        shutil.unpack_archive(str(pkg), tmp)
        root = Path(tmp)
        if (root / "SKILL.md").exists():
            return _install_from_dir(root)
        for sub in root.rglob("SKILL.md"):
            return _install_from_dir(sub.parent)
    raise SkillError("invalid package in registry: " + entry["source"])
