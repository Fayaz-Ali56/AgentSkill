import json
import os
import re
import sys

PATTERNS = [
    ("CLEANUP", re.compile(r"^\+\s*(print\(|console\.log\(|debugger;)"), "debug statement added"),
    ("TODO", re.compile(r"^\+.*TODO"), "TODO added - needs a ticket reference (#123)"),
    ("SENSITIVE", re.compile(r"^\+\+\+ b/(\.env|.*credential.*|\.github/workflows/.*)"), "sensitive file changed"),
]


def main():
    raw = sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read()
    if os.path.isfile(raw):
        diff = open(raw, encoding="utf-8").read()
    else:
        diff = raw
    findings = []
    added = 0
    for i, line in enumerate(diff.split("\n"), 1):
        if line.startswith("+") and not line.startswith("+++"):
            added += 1
        for sev, pat, msg in PATTERNS:
            if line.startswith("+") and pat.search(line):
                findings.append((sev, i, msg, line[:80]))
    if added > 400:
        findings.append(("INFO", 0, "large diff: " + str(added) + " added lines - consider splitting the PR"))
    if not findings:
        print("Clean diff. Nothing to flag.")
        print("JSON " + json.dumps({"flags": 0}))
        return
    findings.sort(key=lambda f: {"SENSITIVE": 0, "TODO": 1, "CLEANUP": 2, "INFO": 3}[f[0]])
    print("Review checklist (" + str(len(findings)) + " item(s)):")
    for sev, i, msg, line in findings:
        print("[" + sev + "] line " + str(i) + ": " + msg)
        print("    " + line.strip()[:100])
    print("JSON " + json.dumps({"flags": len(findings)}))
    sys.exit(1)


if __name__ == "__main__":
    main()
