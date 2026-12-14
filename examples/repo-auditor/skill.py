import json
import os
import re
import sys

CODE_EXTS = {".py", ".js", ".ts", ".tsx", ".go", ".rs", ".java", ".c", ".cpp", ".rb", ".php"}
IGNORE_DIRS = {".git", "node_modules", "__pycache__", "venv", ".venv", "dist", "build", "target"}
SECRET_RE = re.compile(r"(AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
MAX_LINES = 300


def scan(root):
    findings = []
    stats = {"files": 0, "code_files": 0, "total_lines": 0, "langs": {}}
    score = 100

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]
        for fn in filenames:
            path = os.path.join(dirpath, fn)
            ext = os.path.splitext(fn)[1].lower()
            stats["files"] += 1
            try:
                with open(path, encoding="utf-8", errors="ignore") as f:
                    text = f.read()
            except OSError:
                continue

            if fn == ".env" or (fn.startswith(".env.") and "example" not in fn):
                findings.append(("CRITICAL", os.path.relpath(path, root), ".env file committed - possible leaked secrets"))
                score -= 25
            for m in SECRET_RE.finditer(text):
                findings.append(("CRITICAL", os.path.relpath(path, root), "possible hardcoded secret: " + m.group(0)[:20] + "..."))
                score -= 25
                break

            if ext in CODE_EXTS:
                stats["code_files"] += 1
                stats["langs"][ext] = stats["langs"].get(ext, 0) + 1
                lines = text.count("\n") + 1
                stats["total_lines"] += lines
                if lines > MAX_LINES:
                    findings.append(("WARN", os.path.relpath(path, root), str(lines) + " lines (>" + str(MAX_LINES) + ") - consider splitting"))
                    score -= 3
                todos = len(re.findall(r"TODO|FIXME|HACK|XXX", text))
                if todos:
                    findings.append(("INFO", os.path.relpath(path, root), str(todos) + " unresolved TODO/FIXME markers"))
                    score -= todos

    for required in ("README.md", "LICENSE", ".gitignore"):
        if not os.path.exists(os.path.join(root, required)):
            findings.append(("WARN", "-", "missing " + required))
            score -= 5
    if not any("test" in d.lower() for d in os.listdir(root)):
        findings.append(("WARN", "-", "no tests/ directory found"))
        score -= 10

    score = max(0, score)
    return score, findings, stats


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    if not os.path.isdir(root):
        print("error: not a directory: " + root, file=sys.stderr)
        sys.exit(2)
    score, findings, stats = scan(root)
    order = {"CRITICAL": 0, "WARN": 1, "INFO": 2}
    findings.sort(key=lambda f: order.get(f[0], 3))
    print("Repo audit: " + os.path.abspath(root))
    print("=" * 60)
    for sev, rel, msg in findings:
        tag = {"CRITICAL": "[!!]", "WARN": "[~ ]", "INFO": "[ i]"}[sev]
        print(tag + " " + rel + ": " + msg)
    print("=" * 60)
    print("Health score: " + str(score) + "/100 | files: " + str(stats["files"]) +
          " | code files: " + str(stats["code_files"]) + " | lines: " + str(stats["total_lines"]))
    print("JSON " + json.dumps({"score": score, "findings": len(findings), "stats": stats}))
    sys.exit(0 if score >= 70 else 1)


if __name__ == "__main__":
    main()
