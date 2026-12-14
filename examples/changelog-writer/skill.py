import subprocess
import sys
from collections import defaultdict

GROUPS = {
    "feat": "Added",
    "fix": "Fixed",
    "perf": "Changed",
    "refactor": "Changed",
    "docs": "Changed",
    "chore": "Other",
    "test": "Other",
}


def main():
    import os
    import re
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    try:
        log = subprocess.run(
            ["git", "-C", repo, "log", "--pretty=format:%s", "-n", "50"],
            capture_output=True, text=True, timeout=20,
        )
    except FileNotFoundError:
        print("error: git not found", file=sys.stderr)
        sys.exit(2)
    if log.returncode != 0:
        print("error: not a git repository?", file=sys.stderr)
        sys.exit(2)
    grouped = defaultdict(list)
    for line in log.stdout.splitlines():
        m = re.match(r"(\w+)(\(.*?\))?!?:\s*(.+)", line.strip())
        if m:
            grouped[GROUPS.get(m.group(1), "Other")].append(m.group(3))
        elif line.strip():
            grouped["Other"].append(line.strip())
    if not any(grouped.values()):
        print("No commits found.")
        return
    print("# Changelog draft")
    for name in ("Added", "Fixed", "Changed", "Other"):
        if grouped[name]:
            print("\n## " + name)
            for item in grouped[name]:
                print("- " + item)


if __name__ == "__main__":
    main()
