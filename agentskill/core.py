"""Core engine: load, validate, test, run, package, install skills."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from .spec import SkillFormatError, parse_skill_md

SKILL_FILE = "SKILL.md"
SKILL_HOME = Path(os.environ.get("AGENTSKILL_HOME", Path.home() / ".agentskill"))
INSTALL_DIR = SKILL_HOME / "skills"

REQUIRED_FIELDS = ("name", "version", "description", "entry")
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")


class SkillError(Exception):
    pass


@dataclass
class Skill:
    name: str
    version: str
    description: str
    entry: str
    permissions: list = field(default_factory=list)
    tags: list = field(default_factory=list)
    requires: list = field(default_factory=list)
    body: str = ""
    path: Path | None = None

    @property
    def entry_path(self) -> Path:
        return self.path / self.entry


def load_skill(skill_dir) -> Skill:
    skill_dir = Path(skill_dir)
    md = skill_dir / SKILL_FILE
    if not md.exists():
        raise SkillError(str(skill_dir) + " is not a skill (missing " + SKILL_FILE + ")")
    try:
        fm, body = parse_skill_md(md.read_text(encoding="utf-8"))
    except SkillFormatError as e:
        raise SkillError("Invalid " + SKILL_FILE + ": " + str(e))
    return Skill(
        name=fm.get("name"),
        version=fm.get("version"),
        description=fm.get("description"),
        entry=fm.get("entry"),
        permissions=fm.get("permissions") or [],
        tags=fm.get("tags") or [],
        requires=fm.get("requires") or [],
        body=body,
        path=skill_dir,
    )


def validate_skill(skill: Skill):
    problems = []
    for f in REQUIRED_FIELDS:
        if not getattr(skill, f):
            problems.append("missing required field: " + f)
    if skill.name and not NAME_RE.match(skill.name):
        problems.append("name must be lowercase slug like 'repo-auditor'")
    if skill.version and not VERSION_RE.match(skill.version):
        problems.append("version must be semver like 0.1.0")
    if skill.entry and skill.path and not (skill.path / skill.entry).exists():
        problems.append("entry script not found: " + skill.entry)
    for perm in skill.permissions:
        if ":" not in str(perm):
            problems.append("permission must look like 'resource:level', got " + repr(perm))
    return problems


def _sandbox_limits():
    """Best-effort POSIX resource limits for untrusted skill scripts."""
    if os.name != "posix":
        return
    import resource

    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024,) * 2)
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))


def run_skill(skill: Skill, skill_input: str = "", timeout: int = 30) -> subprocess.CompletedProcess:
    if not skill.path:
        raise SkillError("skill has no path")
    # resolve caller-relative paths before we chdir into the skill dir
    if skill_input and os.path.exists(os.path.abspath(skill_input)):
        skill_input = os.path.abspath(skill_input)
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(SKILL_HOME),
        "PYTHONDONTWRITEBYTECODE": "1",
        "AGENTSKILL": "1",
        "AGENTSKILL_NAME": skill.name,
    }
    return subprocess.run(
        [sys.executable, skill.entry, skill_input],
        cwd=skill.path,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
        preexec_fn=_sandbox_limits if os.name == "posix" else None,
    )


def test_skill(skill: Skill, verbose: bool = False):
    test_dir = skill.path / "tests"
    results = []
    if not test_dir.exists():
        return [("SKIP", "no tests/ directory", "")]
    for case in sorted(test_dir.glob("*.in")):
        expected_file = case.with_suffix(".expected")
        skill_input = case.read_text(encoding="utf-8").strip()
        expected = expected_file.read_text(encoding="utf-8").strip() if expected_file.exists() else ""
        try:
            proc = run_skill(skill, skill_input)
            out = proc.stdout + proc.stderr
            # exit code 1 means "ran fine, found problems" (see SPEC.md), so
            # an explicit expectation always wins over the exit code
            ok = (expected in out) if expected else (proc.returncode == 0)
            status = "PASS" if ok else "FAIL"
            detail = "" if ok else "expected " + repr(expected) + " in output (rc=" + str(proc.returncode) + ")"
        except subprocess.TimeoutExpired:
            status, detail = "FAIL", "timed out after 30s"
        results.append((status, case.name, detail))
        if verbose:
            print("  [" + status + "] " + case.name + " " + detail)
    return results


def package_skill(skill: Skill, out_dir=None) -> Path:
    out_dir = Path(out_dir or ".")
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / (skill.name + "-" + skill.version + ".askill.zip")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for f in skill.path.rglob("*"):
            if f.is_file() and not ({"__pycache__", ".git"} & set(f.parts)):
                z.write(f, f.relative_to(skill.path))
    return target


def _install_from_dir(src: Path):
    skill = load_skill(src)
    problems = validate_skill(skill)
    if problems:
        raise SkillError("invalid skill: " + "; ".join(problems))
    dest = INSTALL_DIR / skill.name
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("__pycache__"))
    return skill


def _install_from_github(repo: str):
    import urllib.request

    url = "https://codeload.github.com/" + repo + "/tar.gz/HEAD"
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "skill.tar.gz"
        urllib.request.urlretrieve(url, archive)
        shutil.unpack_archive(str(archive), tmp)
        roots = [p for p in Path(tmp).iterdir() if p.is_dir()]
        if not roots:
            raise SkillError("empty archive from " + repo)
        root = roots[0]
        if (root / SKILL_FILE).exists():
            return _install_from_dir(root)
        for sub in root.rglob(SKILL_FILE):
            return _install_from_dir(sub.parent)
        raise SkillError("no " + SKILL_FILE + " found in " + repo)


def _resolve_deps(skill, registry, depth):
    if depth > 8:
        raise SkillError("dependency chain too deep (cycle?) at '" + skill.name + "'")
    for dep in skill.requires or []:
        name = re.split(r"[<>=]", str(dep))[0].strip()
        if (INSTALL_DIR / name).exists():
            continue
        dep_skill = None
        if registry is not None:
            from .registry import install_from_registry

            try:
                dep_skill = install_from_registry(name, registry)
            except SkillError:
                dep_skill = None
        if dep_skill is None:
            try:
                dep_skill = install_skill(name, registry=registry, _depth=depth + 1)
            except SkillError:
                dep_skill = None
        if dep_skill is None:
            raise SkillError(
                "missing dependency '" + name + "' for skill '" + skill.name
                + "' (tried registry and GitHub)"
            )


def install_skill(source: str, registry=None, _depth: int = 0):
    INSTALL_DIR.mkdir(parents=True, exist_ok=True)
    src = Path(source).expanduser()
    if src.is_dir():
        skill = _install_from_dir(src)
        _resolve_deps(skill, registry, _depth)
        return skill
    if re.match(r"^[\w.-]+/[\w.-]+$", source):
        skill = _install_from_github(source)
        _resolve_deps(skill, registry, _depth)
        return skill
    raise SkillError("cannot install from " + repr(source) + " (use a local path or user/repo)")


def list_installed():
    if not INSTALL_DIR.exists():
        return []
    skills = []
    for d in sorted(INSTALL_DIR.iterdir()):
        if d.is_dir() and (d / SKILL_FILE).exists():
            skills.append(load_skill(d))
    return skills


INIT_MD = """---
name: {name}
version: 0.1.0
description: TODO one sentence describing what this skill does
entry: skill.py
permissions:
  - fs:read
  - network:none
tags:
  - example
---

# {name}

Long-form instructions for the agent go here.
The body is context the agent reads; `entry` is the executable.
"""

INIT_PY = """import sys


def main():
    data = sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read()
    print("TODO: process input: " + data[:80])


if __name__ == "__main__":
    main()
"""


def init_skill(name: str, target=None):
    if not NAME_RE.match(name):
        raise SkillError("name must be a lowercase slug like 'my-skill'")
    dest = Path(target or name)
    if dest.exists() and any(dest.iterdir()):
        raise SkillError(str(dest) + " exists and is not empty")
    (dest / "tests").mkdir(parents=True, exist_ok=True)
    (dest / SKILL_FILE).write_text(INIT_MD.format(name=name), encoding="utf-8")
    (dest / "skill.py").write_text(INIT_PY, encoding="utf-8")
    (dest / "tests" / "example.in").write_text("hello skill\n", encoding="utf-8")
    (dest / "tests" / "example.expected").write_text("TODO: process input", encoding="utf-8")
    return dest
