---
name: pr-review-helper
version: 0.1.0
description: Reviews a unified diff and flags risky changes before a human review
entry: skill.py
permissions:
  - fs:read
  - network:none
tags:
  - code-review
  - git
  - workflow
---

# pr-review-helper

Paste a unified diff (or a path to a .diff/.patch file). It flags:

- added debug prints / console.log left behind
- commented-out code blocks
- TODO added without a ticket reference
- large diffs (>400 added lines) needing extra scrutiny
- changes to sensitive files (.env, credentials, CI workflows)

Input: diff text or path to .diff file.
Output: prioritized review checklist + JSON summary.
