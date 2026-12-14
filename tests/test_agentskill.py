import subprocess
import sys
from pathlib import Path

import pytest

from agentskill import (
    SkillError,
    as_tool,
    init_skill,
    install_from_registry,
    install_skill,
    load_skill,
    package_skill,
    publish_skill,
    run_skill,
    search_registry,
    test_skill,
    validate_skill,
)
from agentskill.integrations import skill_prompt_block

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def test_parse_and_validate_repo_auditor():
    skill = load_skill(EXAMPLES / "repo-auditor")
    assert skill.name == "repo-auditor"
    assert validate_skill(skill) == []


def test_all_example_skills_validate():
    for d in EXAMPLES.iterdir():
        if d.is_dir():
            assert validate_skill(load_skill(d)) == [], d.name


def test_example_skill_tests_pass():
    total_pass = 0
    for d in EXAMPLES.iterdir():
        if not d.is_dir():
            continue
        results = test_skill(load_skill(d))
        assert all(s in ("PASS", "SKIP") for s, _, _ in results), d.name
        total_pass += sum(1 for s, _, _ in results if s == "PASS")
    assert total_pass >= 3  # at least 3 skills ship with passing tests


def test_changelog_writer_in_git_repo(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "f.txt").write_text("x\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    subprocess.run(["git", "-C", str(tmp_path),
                  "-c", "user.email=t@t", "-c", "user.name=t",
                  "commit", "-qm", "feat: initial"], check=True)
    proc = run_skill(load_skill(EXAMPLES / "changelog-writer"), str(tmp_path))
    assert "Changelog draft" in proc.stdout


def test_repo_auditor_finds_leaked_env(tmp_path):
    target = tmp_path / "proj"
    target.mkdir()
    (target / ".env").write_text("SECRET=x\n")
    proc = run_skill(load_skill(EXAMPLES / "repo-auditor"), str(target))
    assert ".env file committed" in proc.stdout


def test_init_validate_test_cycle(tmp_path):
    dest = tmp_path / "demo"
    init_skill("demo-skill", dest)
    assert validate_skill(load_skill(dest)) == []
    assert test_skill(load_skill(dest))[0][0] == "PASS"


def test_package_roundtrip(tmp_path):
    pkg = package_skill(load_skill(EXAMPLES / "repo-auditor"), tmp_path)
    assert pkg.exists() and pkg.suffix == ".zip"


def test_invalid_skill_rejected(tmp_path):
    dest = tmp_path / "bad"
    dest.mkdir()
    (dest / "SKILL.md").write_text("---\nname: BAD NAME\n---\n")
    with pytest.raises(SkillError):
        load_skill(dest)


def test_registry_publish_search_install(tmp_path):
    registry = tmp_path / "registry"
    publish_skill(load_skill(EXAMPLES / "repo-auditor"), registry)
    publish_skill(load_skill(EXAMPLES / "sql-optimizer"), registry)
    hits = search_registry("security", registry)
    assert any(e["name"] == "repo-auditor" for e in hits)
    skill = install_from_registry("sql-optimizer", registry)
    assert skill.name == "sql-optimizer"


def test_as_tool_wrapper():
    tool = as_tool(load_skill(EXAMPLES / "sql-optimizer"))
    result = tool("SELECT * FROM users;")
    assert "SELECT * forces" in result.output


def test_skill_prompt_block():
    block = skill_prompt_block(load_skill(EXAMPLES / "repo-auditor"))
    assert "repo-auditor" in block and "Permissions" in block


def test_cli_run_examples():
    proc = subprocess.run(
        [sys.executable, "-m", "agentskill", "run", str(EXAMPLES / "sql-optimizer"), "SELECT * FROM t;"],
        capture_output=True, text=True,
    )
    assert "SELECT * forces" in proc.stdout
