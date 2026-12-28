#!/usr/bin/env python3
"""List places in the added Swift lines that deserve a look. Candidates, not findings."""
import json
import re
import sys
from pathlib import Path

from common import git, load, parse_diff

PATTERNS = [
    ("force-unwrap", 8, r"(?<![=!<>])\b[\w\)\]]+!(?![=\w])"),
    ("try-optional", 8, r"\btry\?"),
    ("crash", 8, r"\bfatalError\(|preconditionFailure|dispatchPrecondition"),
    ("delay", 6, r"Task\.sleep|asyncAfter|Thread\.sleep"),
    ("main-hop", 9, r"DispatchQueue\.main|receive\(on: *(DispatchQueue|RunLoop)\.main|MainActor\.run"),
    ("log", 27, r"(?<![\w.])(print|debugPrint|NSLog)\("),
    ("image-name", 24, r"UIImage\(named:"),
    ("fileprivate", 21, r"\bfileprivate\b"),
    ("static-var", 22, r"\bstatic var \w+[^{]*=|\bstatic var \w+ *: *[\w\[\]<>?. ]+$"),
    ("class-member", 22, r"^\s*class (func|var) "),
]
DECLARATION = re.compile(r"\b(?:func|var|let|case|struct|class|enum|protocol) +([A-Za-z_]\w{3,})")


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: mechanical.py <run-folder>")
    run = Path(sys.argv[1])
    meta = load(run, "meta.json")
    candidates, declared = [], {}

    def add(path, line, kind, rule, text):
        candidates.append({"file": path, "line": line, "kind": kind, "rule": rule, "text": text.strip()[:160]})

    for path, info in parse_diff((run / "diff.patch").read_text()).items():
        if not path.endswith(".swift"):
            continue
        lines = info["lines"]
        added = {n for n, (old, _) in lines.items() if old is None}
        for n in sorted(added):
            text = lines[n][1]
            stripped = text.strip()
            previous = lines.get(n - 1, (None, None))[1]
            if stripped.startswith("//") and not stripped.startswith("// MARK:"):
                kind = "commented-code" if re.match(r"//\s*(self\.|let |var |func |if |guard |return\b|\})", stripped) else "comment"
                if not (n - 1 in added and previous and previous.strip().startswith("//")):
                    add(path, n, kind, 16 if kind == "commented-code" else 15, text)
                continue
            code = re.sub(r'"(\\.|[^"\\])*"', '""', text)
            for kind, rule, pattern in PATTERNS:
                if re.search(pattern, code) and not (kind == "force-unwrap" and "IBOutlet" in code) \
                        and not (kind == "crash" and "init(coder:)" in text):
                    add(path, n, kind, rule, text)
            if not stripped and previous is not None and not previous.strip():
                add(path, n, "double-blank-line", 26, "")
            if previous is not None and n - 1 in added and previous.rstrip().endswith("{") and stripped \
                    and not stripped.startswith(("}", "case ")) and not re.search(r"\b(switch|struct|enum)\b", previous):
                add(path, n, "no-blank-after-brace", 26, previous)
            for name in DECLARATION.findall(code):
                if "override" not in code and "@objc" not in code:
                    declared.setdefault(name, (path, n, text))

    for name, (path, n, text) in list(declared.items())[:200]:
        hits = git(meta["repo"], "grep", "-I", "-w", "-o", name, meta["head_sha"], "--",
                   "*.swift", "*.xib", "*.storyboard", check=False).stdout.splitlines()
        if len(hits) == 1:
            add(path, n, "maybe-unused", 16, text)

    (run / "candidates.json").write_text(json.dumps(candidates, ensure_ascii=False, indent=1))
    counts = {}
    for c in candidates:
        counts[c["kind"]] = counts.get(c["kind"], 0) + 1
    print(f"{len(candidates)} candidates:", ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))


if __name__ == "__main__":
    main()
