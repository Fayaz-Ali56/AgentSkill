# Contributing to AgentSkill

Thanks for your interest. This project moves fast and small PRs get merged fast.

## Ground rules

1. **Every skill change needs tests.** Add or update `tests/*.in` + `*.expected`.
2. **Zero runtime dependencies.** The core (`agentskill/`) is stdlib-only. Example
   skills must also be stdlib-only so anyone can audit them.
3. **Don't weaken the sandbox.** Making execution safer is always welcome;
   loosening limits needs an issue discussion first.
4. **Be kind.** See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Dev setup

```bash
git clone https://github.com/YOUR_USERNAME/agentskill.git
cd agentskill
pip install -e .
python -m pytest
```

## Good first issues

- add a new example skill (see `examples/` for the pattern)
- improve `repo-auditor` heuristics
- add `--json` output flag to the CLI
- add shell entry-point support (`entry: script.sh`)
- Windows sandbox support

## PR checklist

- [ ] `agentskill validate` passes on every skill you touched
- [ ] `agentskill test` passes on every skill you touched
- [ ] `python -m pytest` passes
- [ ] README updated if you changed user-facing behavior
