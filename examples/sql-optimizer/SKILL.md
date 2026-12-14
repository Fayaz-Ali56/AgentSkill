---
name: sql-optimizer
version: 0.1.0
description: Static analysis for SQL - flags SELECT *, missing WHERE, dangerous patterns
entry: skill.py
permissions:
  - fs:read
  - network:none
tags:
  - sql
  - database
  - performance
---

# sql-optimizer

Feed it SQL (or a path to a .sql file) and it reports:

- `SELECT *` (unknown column cost)
- UPDATE / DELETE without WHERE
- implicit Cartesian joins (comma-separated FROM tables)
- NOT IN (NULL trap) and leading-wildcard LIKE
- functions wrapped around columns in WHERE

Input: SQL text or path to .sql file.
Output: findings + JSON summary.
