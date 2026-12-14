"""agentskill command line interface."""

from __future__ import annotations

import argparse
import sys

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
    skill = install_skill(args.source)
    print("Installed " + skill.name + " " + skill.version)
    print("Run it: agentskill run ~/.agentskill/skills/" + skill.name + ' "your input"')
    return 0


def _cmd_list(args):
    skills = list_installed()
    if not skills:
        print("No skills installed. Try: agentskill install ./examples/repo-auditor")
        return 0
    for s in skills:
        print(s.name.ljust(20) + s.version.ljust(10) + s.description)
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
    s.set_defaults(func=_cmd_install)

    s = sub.add_parser("list", help="list installed skills")
    s.set_defaults(func=_cmd_list)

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
