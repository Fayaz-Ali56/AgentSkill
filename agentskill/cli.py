"""agentskill command line interface."""

from __future__ import annotations

import argparse
import json
import sys
import pathlib
import textwrap

from . import __version__
from .core import (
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


def _cmd_init(args):
    dest = init_skill(args.name, args.path)
    print("Created skill at " + str(dest))
    print("Next: edit SKILL.md, then run:")
    print("  agentskill validate " + str(dest))
    print("  agentskill test " + str(dest))
    return 0


def _cmd_validate(args):
    skill = load_skill(args.path)
    problems = validate_skill(skill)
    if problems:
        for p in problems:
            print("FAIL " + p)
        return 1
    print("OK " + skill.name + " " + skill.version + " - " + skill.description)
    return 0


def _cmd_test(args):
    skill = load_skill(args.path)
    results = test_skill(skill, verbose=True)
    passed = sum(1 for s, _, _ in results if s == "PASS")
    failed = sum(1 for s, _, _ in results if s == "FAIL")
    print("passed=" + str(passed) + " failed=" + str(failed))
    return 1 if failed else 0


def _cmd_run(args):
    skill = load_skill(args.path)
    problems = validate_skill(skill)
    if problems:
        for p in problems:
            print("WARN " + p, file=sys.stderr)
    proc = run_skill(skill, args.input or "", timeout=args.timeout)
    sys.stdout.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    return proc.returncode


def _cmd_package(args):
    skill = load_skill(args.path)
    target = package_skill(skill, args.out)
    print("Packaged " + skill.name + " -> " + str(target))
    return 0


def _cmd_install(args):
    skill = install_skill(args.source, registry=args.registry)
    print("Installed " + skill.name + " " + skill.version)
    print("Run it: agentskill run ~/.agentskill/skills/" + skill.name + ' "your input"')
    return 0


def _cmd_list(args):
    skills = list_installed()
    if getattr(args, "json", False):
        print(json.dumps([{ "name": s.name, "version": s.version, "description": s.description } for s in skills], indent=2))
        return 0
    if not skills:
        print("No skills installed. Try: agentskill install ./examples/repo-auditor")
        return 0
    for s in skills:
        print(s.name.ljust(20) + s.version.ljust(10) + s.description)
    return 0


def _cmd_keygen(args):
    from .trust import load_or_create_key

    key = load_or_create_key()
    print("Signing key ready: " + str(pathlib.Path.home() / ".agentskill" / "signing.key") + " (" + str(len(key) * 8) + " bits)")
    return 0


def _cmd_sign(args):
    from .trust import sign_skill

    skill = load_skill(args.path)
    problems = validate_skill(skill)
    if problems:
        for p in problems:
            print("FAIL " + p)
        return 1
    out = sign_skill(skill)
    print("Signed " + skill.name + " -> " + str(out))
    return 0


def _cmd_verify(args):
    from .trust import verify_skill

    skill = load_skill(args.path)
    problems = verify_skill(skill)
    if getattr(args, "json", False):
        print(json.dumps({"skill": skill.name, "valid": not problems, "problems": problems}, indent=2))
    elif not problems:
        print("OK " + skill.name + " signature valid, all files match")
    else:
        for p in problems:
            print("FAIL " + p)
    return 1 if problems else 0


def _cmd_trust(args):
    from .trust import trust_score

    skill = load_skill(args.path)
    score, reasons = trust_score(skill)
    print(skill.name + " " + skill.version + " - trust score: " + str(score) + "/100")
    for r in reasons:
        print("  " + r)
    return 0


def _cmd_export(args):
    skill = load_skill(args.path)
    problems = validate_skill(skill)
    if problems:
        for p in problems:
            print("FAIL " + p)
        return 1
    out_dir = pathlib.Path(args.out or ".")
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.format == "claude":
        target = out_dir / (skill.name + ".md")
        perms = ", ".join(skill.permissions) or "none declared"
        target.write_text(textwrap.dedent(
            "---\n"
            "name: " + skill.name + "\n"
            "description: " + skill.description + "\n"
            "---\n\n"
            "You have access to the '" + skill.name + "' skill (v" + skill.version + ").\n\n"
            + skill.body + "\n\n"
            "To run it on the user's request, execute exactly:\n\n"
            "    agentskill run " + str(skill.path) + ' "$ARGUMENTS"\n\n'
            "Declared permissions: " + perms + "\n"
        ))
    else:
        print("error: unknown format " + args.format, file=sys.stderr)
        return 2
    print("Exported " + args.format + " wrapper -> " + str(target))
    return 0



def _cmd_publish(args):
    from .registry import publish_skill

    skill = load_skill(args.path)
    problems = validate_skill(skill)
    if problems:
        for p in problems:
            print("FAIL " + p)
        return 1
    pkg = publish_skill(skill, args.registry)
    print("Published " + skill.name + " " + skill.version + " -> " + str(pkg))
    return 0


def _cmd_search(args):
    from .registry import search_registry

    hits = search_registry(args.query, args.registry)
    if not hits:
        print("No skills matching " + repr(args.query))
        return 0
    for e in hits:
        print(e["name"].ljust(20) + e["version"].ljust(10) + e["description"])
    return 0


def build_parser():
    p = argparse.ArgumentParser(
        prog="agentskill",
        description="Installable, testable, portable skills for AI agents.",
    )
    p.add_argument("--version", action="version", version="agentskill " + __version__)
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("init", help="scaffold a new skill")
    s.add_argument("name")
    s.add_argument("--path", help="target directory (default: ./<name>)")
    s.set_defaults(func=_cmd_init)

    s = sub.add_parser("validate", help="check a skill against the spec")
    s.add_argument("path")
    s.set_defaults(func=_cmd_validate)

    s = sub.add_parser("test", help="run a skill's test cases")
    s.add_argument("path")
    s.set_defaults(func=_cmd_test)

    s = sub.add_parser("run", help="execute a skill with an input string")
    s.add_argument("path", help="skill directory (installed or local)")
    s.add_argument("input", nargs="?", default="", help="input passed to the skill")
    s.add_argument("--timeout", type=int, default=30)
    s.set_defaults(func=_cmd_run)

    s = sub.add_parser("package", help="zip a skill into a .askill.zip")
    s.add_argument("path")
    s.add_argument("-o", "--out", default=".")
    s.set_defaults(func=_cmd_package)

    s = sub.add_parser("install", help="install a skill from a path or GitHub user/repo")
    s.add_argument("source")
    s.add_argument("--registry", help="registry directory used to resolve dependencies")
    s.set_defaults(func=_cmd_install)

    s = sub.add_parser("list", help="list installed skills")
    s.add_argument("--json", action="store_true", help="machine-readable output")
    s.set_defaults(func=_cmd_list)

    s = sub.add_parser("keygen", help="create or show the local signing key")
    s.set_defaults(func=_cmd_keygen)

    s = sub.add_parser("sign", help="sign a skill (writes SKILL.sig)")
    s.add_argument("path")
    s.set_defaults(func=_cmd_sign)

    s = sub.add_parser("verify", help="verify a skill's signature and file integrity")
    s.add_argument("path")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=_cmd_verify)

    s = sub.add_parser("trust", help="show the transparent trust score of a skill")
    s.add_argument("path")
    s.set_defaults(func=_cmd_trust)

    s = sub.add_parser("export", help="export a skill wrapper for another tool")
    s.add_argument("path")
    s.add_argument("--format", choices=["claude"], default="claude")
    s.add_argument("-o", "--out", default=".")
    s.set_defaults(func=_cmd_export)

    s = sub.add_parser("publish", help="publish a skill to a local registry")
    s.add_argument("path")
    s.add_argument("--registry", required=True, help="registry directory (can be a git repo)")
    s.set_defaults(func=_cmd_publish)

    s = sub.add_parser("search", help="search a local registry")
    s.add_argument("query")
    s.add_argument("--registry", required=True)
    s.set_defaults(func=_cmd_search)

    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except SkillError as e:
        print("error: " + str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
