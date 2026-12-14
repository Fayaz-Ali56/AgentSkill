"""Wrap skills as tools for popular agent frameworks.

All wrappers are stdlib-only and duck-typed: they work even if the target
framework is not installed (you get a plain callable instead).
"""

from __future__ import annotations

from dataclasses import dataclass

from .core import Skill, run_skill


@dataclass
class ToolResult:
    output: str
    exit_code: int

    @property
    def ok(self) -> bool:
        return self.exit_code in (0, 1)  # 1 = "ran fine, found problems"


def run_as_tool(skill: Skill, tool_input: str) -> ToolResult:
    """Execute a skill and return a framework-neutral result."""
    proc = run_skill(skill, tool_input)
    return ToolResult(output=proc.stdout.strip(), exit_code=proc.returncode)


def as_tool(skill: Skill):
    """Return a plain callable(input: str) -> ToolResult."""
    def tool(tool_input: str) -> ToolResult:
        return run_as_tool(skill, tool_input)

    tool.__name__ = skill.name.replace("-", "_")
    tool.__doc__ = skill.description
    return tool


def as_openai_tool(skill: Skill):
    """Wrap as an OpenAI Agents SDK function tool.

    Returns the SDK tool when `openai-agents` is installed, otherwise
    falls back to the plain callable.
    """
    try:
        from agents import function_tool  # openai-agents
    except ImportError:
        return as_tool(skill)

    @function_tool(
        name=skill.name.replace("-", "_"),
        description=skill.description,
    )
    def tool(tool_input: str) -> str:
        return run_as_tool(skill, tool_input).output

    return tool


def as_langchain_tool(skill: Skill):
    """Wrap as a LangChain StructuredTool when `langchain-core` is installed."""
    try:
        from langchain_core.tools import StructuredTool
    except ImportError:
        return as_tool(skill)

    def fn(tool_input: str) -> str:
        return run_as_tool(skill, tool_input).output

    return StructuredTool.from_function(
        func=fn,
        name=skill.name.replace("-", "_"),
        description=skill.description,
    )


def skill_prompt_block(skill: Skill) -> str:
    """Render a skill as a prompt block an LLM can read (agent-agnostic)."""
    perms = "\n".join("- " + p for p in skill.permissions) or "- none declared"
    return (
        f"# Tool: {skill.name} (v{skill.version})\n"
        f"{skill.description}\n\n"
        f"Permissions:\n{perms}\n\n"
        f"Instructions:\n{skill.body}\n\n"
        f"Usage: run `{skill.entry} <input>`"
    )
