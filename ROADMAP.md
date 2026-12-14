# Roadmap

## v0.1
- [x] CLI: init, validate, test, run, package, install, list
- [x] POSIX sandbox (CPU/mem/fd limits, minimal env)
- [x] 4 example skills with passing tests
- [x] GitHub Action: validate + test every skill on every PR

## v0.2 - registry + integrations
- [x] local registry: `agentskill publish` / `agentskill search`
- [x] framework wrappers: `as_tool`, `as_openai_tool`, `as_langchain_tool`

## v0.3 - trust
- [ ] signed skills (Sigstore/cosign)
- [ ] trust score: tests passing + age + dependent skills + maintainer reputation
- [ ] permission enforcement v2 (read-only bind mounts on Linux)

## v0.4 - ecosystem
- [ ] remote hosted registry
- [ ] Claude Code plugin format export
- [ ] skill dependency resolution (`requires:` field)

## How to claim a roadmap item

Open an issue titled `RFC: <item>` with a rough design. If it looks sane, it is
yours. Roadmap items are reserved for contributors for 2 weeks.
