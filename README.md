<div align="center">

# AgentSkill

**Stop re-prompting AI agents. Install skills like packages.**

`pip install agentskill` → create, validate, test, run, package, publish and share agent skills.

[![CI](https://github.com/YOUR_USERNAME/agentskill/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/agentskill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

</div>

![Demo](demo.gif)

## The problem

Every team re-prompts the same agent behaviors every week:

- "audit this repo before merging"
- "review this diff and flag risks"
- "write a changelog from the git log"

Prompts are untested, untyped, unversioned and impossible to share. **AgentSkill turns agent behaviors into packages** — with a spec, a test suite, a sandboxed runner, and one-command install.

## In 30 seconds

```bash
pip install agentskill

# audit any repo on your machine
agentskill run examples/repo-auditor /path/to/any/project

# or install it permanently
agentskill install ./examples/repo-auditor
agentskill run ~/.agentskill/skills/repo-auditor /path/to/any/project
```

## What is a skill?

A folder with a `SKILL.md` spec and an executable `entry` script:

```
my-skill/
├── SKILL.md        # name, version, description, permissions, docs
├── skill.py        # the executable entry point
└── tests/          # *.in inputs + *.expected outputs
```

```markdown
---
name: repo-auditor
version: 0.1.0
description: Audits any codebase and reports risks and health score
entry: skill.py
permissions:
  - fs:read
  - network:none
tags:
  - security
---
```

## Commands

| Command | What it does |
|---|---|
| `agentskill init my-skill` | scaffold a new skill |
| `agentskill validate <path>` | check a skill against the spec |
| `agentskill test <path>` | run the skill's test cases |
| `agentskill run <path> "input"` | execute a skill (sandboxed, 10s CPU, 512MB RAM) |
| `agentskill package <path>` | build `name-version.askill.zip` |
| `agentskill install <path-or-user/repo>` | install locally or from GitHub |
| `agentskill list` | list installed skills |
| `agentskill publish <path> --registry <dir>` | add a skill to a registry |
| `agentskill search <query> --registry <dir>` | search a registry |
| `agentskill keygen` / `sign` / `verify` | HMAC-sign skills, detect tampering |
| `agentskill trust <path>` | transparent 0-100 trust score |
| `agentskill export <path> --format claude` | Claude Code slash-command wrapper |
| `agentskill install <src> --registry <dir>` | install + auto-resolve `requires:` deps |

## Example skills

| Skill | What it does |
|---|---|
| [`repo-auditor`](examples/repo-auditor) | health score, leaked `.env`, hardcoded secrets, missing tests |
| [`sql-optimizer`](examples/sql-optimizer) | flags `SELECT *`, UPDATE without WHERE, NOT IN traps |
| [`pr-review-helper`](examples/pr-review-helper) | reviews a diff, flags debug prints and sensitive files |
| [`changelog-writer`](examples/changelog-writer) | groups `git log` into a changelog draft |

## Use a skill from Python (any agent framework)

```python
from agentskill import load_skill, run_skill
from agentskill.integrations import as_tool

skill = load_skill("examples/repo-auditor")
tool = as_tool(skill)          # -> callable(input: str) -> str

# OpenAI Agents SDK
# agent = Agent(name="auditor", tools=[as_openai_tool(skill)])

# LangChain
# tool = as_langchain_tool(skill)
```

## Why this matters

| | Prompts in a wiki | AgentSkill |
|---|---|---|
| Versioned | rarely | always (`version:` in spec) |
| Tested | never | `agentskill test` runs `.in`/`.expected` cases |
| Permissions declared | no | `permissions:` block, enforced by the sandbox |
| Reusable across agents | no | one standard, one package format |
| Installable | copy-paste | `agentskill install user/repo` |

## Architecture

```
agentskill/
├── spec.py         # SKILL.md frontmatter parser (stdlib only, zero deps)
├── core.py         # load / validate / test / run / package / install
├── registry.py     # local registry: publish, search, index.json
├── trust.py        # signing, verification, transparent trust score
├── integrations.py # as_tool / as_openai_tool / as_langchain_tool wrappers
└── cli.py          # argparse CLI

Runner guarantees (POSIX): 10s CPU limit, 512MB address space,
64 open files, minimal env, no network access assumed by default.
```

## Roadmap

- [x] local CLI: init, validate, test, run, package, install
- [x] sandboxed execution with resource limits
- [x] 4 example skills with tests
- [x] local registry (publish/search)
- [x] agent framework wrappers (OpenAI Agents SDK, LangChain)
- [x] signed skills (HMAC manifest, tamper-evident) + trust scoring
- [x] skill dependencies (`requires:` field, auto-resolved on install)
- [x] Claude Code export
- [ ] remote hosted registry
- [ ] Sigstore/cosign signatures (manifest format is ready for it)
- [ ] Windows sandbox parity

See [ROADMAP.md](ROADMAP.md) and [docs/SPEC.md](docs/SPEC.md).

## Contributing

We are actively looking for maintainers. The fastest way to get commit access:
pick an issue labeled [`good first issue`](https://github.com/YOUR_USERNAME/agentskill/labels/good%20first%20issue), open a PR with tests, and you are basically in.

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT - see [LICENSE](LICENSE).
