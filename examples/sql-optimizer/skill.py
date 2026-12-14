import json
import os
import re
import sys

RULES = [
    ("PERF", re.compile(r"SELECT\s+\*", re.IGNORECASE), "SELECT * forces a full row read; list columns explicitly"),
    ("DANGER", re.compile(r"\b(UPDATE|DELETE)\b(?![\s\S]{0,200}?\bWHERE\b)[\s\S]{0,200}?;", re.IGNORECASE), "UPDATE/DELETE without WHERE affects every row"),
    ("LOGIC", re.compile(r"NOT\s+IN\s*\(", re.IGNORECASE), "NOT IN returns no rows if the list contains NULL - prefer NOT EXISTS"),
    ("PERF", re.compile(r"LIKE\s+['\x22]%", re.IGNORECASE), "leading wildcard LIKE '%x' cannot use an index"),
    ("PERF", re.compile(r"FROM\s+\w+\s*,\s*\w+", re.IGNORECASE), "comma-separated FROM is an implicit cross join - use explicit JOIN"),
]


def analyze(sql):
    findings = []
    for sev, pat, msg in RULES:
        for m in pat.finditer(sql):
            line = sql[:m.start()].count("\n") + 1
            findings.append((sev, line, msg, m.group(0)[:60].replace("\n", " ")))
    return findings


def main():
    raw = sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read()
    if os.path.isfile(raw):
        sql = open(raw, encoding="utf-8").read()
    else:
        sql = raw
    findings = analyze(sql)
    if not findings:
        print("No issues found.")
        print("JSON " + json.dumps({"issues": 0}))
        return
    print("SQL analysis: " + str(len(findings)) + " finding(s)")
    for sev, line, msg, snippet in findings:
        print("[" + sev + "] line " + str(line) + ": " + msg)
        print("    -> " + snippet)
    print("JSON " + json.dumps({"issues": len(findings)}))
    sys.exit(1)


if __name__ == "__main__":
    main()
