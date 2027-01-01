import json
from pathlib import Path

from agentskill import (
    SkillError,
    install_skill,
    load_skill,
    sign_skill,
    trust_score,
    verify_skill,
)

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def test_sign_and_verify_roundtrip(tmp_path, monkeypatch):
    import agentskill.trust as trust

    key = b"k" * 32
    monkeypatch.setattr(trust, "load_or_create_key", lambda: key)
    skill = load_skill(EXAMPLES / "sql-optimizer")
    sign_skill(skill, key=key)
    assert verify_skill(skill, key=key) == []
    # tamper: modify a file
    (skill.path / "skill.py").write_text((skill.path / "skill.py").read_text() + "
# tampered
")
    problems = verify_skill(skill, key=key)
    assert any("modified" in p for p in problems)
    (skill.path / "skill.py").write_text((skill.path / "skill.py").read_text().replace("
# tampered
", "
"))


def test_verify_unsigned_skill_reports_problem():
    skill = load_skill(EXAMPLES / "changelog-writer")
    problems = verify_skill(skill)
    assert problems and "no signature" in problems[0]


def test_trust_score_rewards_good_citizens(tmp_path, monkeypatch):
    import agentskill.trust as trust

    monkeypatch.setattr(trust, "load_or_create_key", lambda: b"k" * 32)
    skill = load_skill(EXAMPLES / "sql-optimizer")
    before, _ = trust_score(skill)
    sign_skill(skill, key=b"k" * 32)
    after, reasons = trust_score(skill)
    assert after > before
    assert any("signed" in r for r in reasons)
    # cleanup: remove the sig we added
    (skill.path / "SKILL.sig").unlink()


def test_requires_field_parsed():
    skill = load_skill(EXAMPLES / "repo-auditor")
    assert skill.requires == []


def test_dependency_resolution_from_registry(tmp_path, monkeypatch):
    import agentskill.core as core
    from agentskill.registry import publish_skill

    monkeypatch.setattr(core, "INSTALL_DIR", tmp_path / "home" / "skills")
    core.INSTALL_DIR.mkdir(parents=True, exist_ok=True)
    registry = tmp_path / "registry"
    publish_skill(load_skill(EXAMPLES / "sql-optimizer"), registry)

    dep = tmp_path / "dep-skill"
    dep.mkdir()
    (dep / "SKILL.md").write_text(
        "---\n"
        "name: dep-skill\n"
        "version: 0.1.0\n"
        "description: depends on sql-optimizer\n"
        "entry: skill.py\n"
        "requires:\n"
        "  - sql-optimizer\n"
        "---\n"
    )
    (dep / "skill.py").write_text("print('ok')\n")

    skill = core.install_skill(str(dep), registry=registry)
    assert skill.name == "dep-skill"
    assert (tmp_path / "home" / "skills" / "sql-optimizer" / "SKILL.md").exists()


def test_missing_dependency_errors(tmp_path, monkeypatch):
    import agentskill.core as core

    monkeypatch.setattr(core, "INSTALL_DIR", tmp_path / "home" / "skills")
    core.INSTALL_DIR.mkdir(parents=True, exist_ok=True)
    dep = tmp_path / "lonely"
    dep.mkdir()
    (dep / "SKILL.md").write_text(
        "---\nname: lonely\nversion: 0.1.0\ndescription: x\nentry: skill.py\nrequires:\n  - nonexistent-xyz\n---\n"
    )
    (dep / "skill.py").write_text("print('ok')\n")
    try:
        core.install_skill(str(dep))
        assert False, "expected SkillError"
    except SkillError as e:
        assert "nonexistent-xyz" in str(e)


def test_claude_export(tmp_path):
    import subprocess
    import sys

    out = tmp_path / "out"
    import os
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    proc = subprocess.run(
        [sys.executable, "-m", "agentskill", "export", str(EXAMPLES / "repo-auditor"), "--format", "claude", "-o", str(out)],
        capture_output=True, text=True, cwd=str(ROOT), env=env,
    )
    assert proc.returncode == 0, proc.stderr
    exported = (out / "repo-auditor.md").read_text()
    assert exported.startswith("---")
    assert "agentskill run" in exported
    assert "fs:read" in exported
