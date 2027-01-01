"""AgentSkill: installable, testable, portable skills for AI agents."""

from .core import (
    Skill,
    SkillError,
    init_skill,
    install_skill,
    list_installed,
    load_skill,
    package_skill,
    run_skill,
    test_skill,
    validate_skill,
)
from .integrations import as_langchain_tool, as_openai_tool, as_tool, run_as_tool, skill_prompt_block
from .registry import install_from_registry, publish_skill, search_registry
from .trust import TrustError, sign_skill, trust_score, verify_skill

__version__ = "0.3.0"
