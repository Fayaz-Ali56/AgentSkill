# The Skill Spec (v0.1)

A skill is a directory containing a `SKILL.md` file and an executable entry point.

## SKILL.md frontmatter

| Field | Required | Description |
|---|---|---|
| `name` | yes | lowercase slug, 2-64 chars: `^[a-z0-9][a-z0-9-]{1,63}$` |
| `version` | yes | semver `MAJOR.MINOR.PATCH` |
| `description` | yes | one sentence, shown in `agentskill list` |
| `entry` | yes | executable file relative to the skill dir |
| `permissions` | no | list of `resource:level` strings |
| `tags` | no | list of strings for search/categorization |
| `requires` | no | list of dependencies, e.g. `sql-optimizer>=0.1.0` |

## Permissions

Known resources: `fs` (none|read|write), `network` (none|read|write), `exec` (none|all).

The runner currently enforces a conservative default: CPU (10s), memory (512MB) and
file descriptors (64) are capped on POSIX, and the environment is stripped.
Filesystem and network isolation beyond that is roadmap work.

## Tests

`tests/*.in` files contain inputs. Each optional matching `tests/*.expected`
file contains a substring that must appear in the skill output. A skill with
no `tests/` directory reports `SKIP`.

## Exit codes

- `0` success / clean result
- `1` skill ran but flagged problems (e.g. audit findings) - this is a normal result
- `2` invalid skill, bad input, or runtime error

`agentskill test` treats an explicit `.expected` match as PASS even when the
skill exits 1.

## Package format

`agentskill package` produces `name-version.askill.zip`, a plain zip of the
skill directory excluding `__pycache__`. The format is deliberately boring:
any unzip tool can inspect it.

## Registry format

A registry is just a directory (or git repo) containing an `index.json`:

```json
{
  "skills": [
    {"name": "repo-auditor", "version": "0.1.0",
     "description": "...", "tags": ["security"],
     "source": "repo-auditor-0.1.0.askill.zip"}
  ]
}
```

`agentskill publish` copies the `.askill.zip` into the registry and updates the
index. `agentskill search` queries the index locally - no server required.

## Signatures (SKILL.sig)

`agentskill sign <path>` writes `SKILL.sig` next to `SKILL.md`:

```json
{
  "manifest": {"format": "agentskill-manifest/1", "name": "...", "version": "...", "files": {"skill.py": "sha256..."}},
  "hmac": "<hex>"
}
```

`agentskill verify <path>` checks that every file still matches its recorded
hash (tamper evidence) and, when a key is available, that the HMAC is valid.
Exit code 1 means invalid or missing signature. The manifest format is
versioned (`agentskill-manifest/1`) so Sigstore/cosign can replace the HMAC
scheme without changing verification semantics.

## Trust score

`agentskill trust <path>` prints a transparent 0-100 score with reasons:

| Signal | Points |
|---|---|
| valid spec | +30 |
| passing test cases | +10 each, max +30 |
| signed and unmodified | +20 |
| conservative permissions (read-only, no network) | +10 |
| documented behavior (>200 chars of agent instructions) | +10 |

## Dependencies

`requires: [sql-optimizer>=0.1.0]` declares dependencies. On install,
AgentSkill resolves them from the registry passed via `--registry`, then from
GitHub (`user/repo` shorthand), and errors clearly if a dependency is
missing. Version specifiers (`>=`, `==`) are parsed but only the name is
currently enforced.
