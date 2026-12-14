---
name: changelog-writer
version: 0.1.0
description: Turns a git log into a grouped, human-readable changelog draft
entry: skill.py
permissions:
  - fs:read
  - network:none
tags:
  - git
  - docs
  - release
---

# changelog-writer

Run inside a git repository. It reads `git log` and groups commits into
Added / Fixed / Changed / Other using conventional-commit prefixes,
then prints a markdown changelog draft.

Input: optional path to a git repository (default: current directory).
