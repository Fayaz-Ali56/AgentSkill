---
name: repo-auditor
version: 0.1.0
description: Audits any codebase and reports security risks, dead weight and health score
entry: skill.py
permissions:
  - fs:read
  - network:none
tags:
  - security
  - code-quality
  - audit
---

# repo-auditor

Point this skill at any repository and it returns a prioritized audit:

- secrets risk (`.env` files committed, AWS keys)
- oversized and empty files
- unresolved TODO / FIXME / HACK markers
- missing README, LICENSE, tests, .gitignore
- language breakdown and health score (0-100)

Input: absolute or relative path to a repository.
Output: human-readable report, machine-readable JSON block at the end.
