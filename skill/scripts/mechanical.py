#!/usr/bin/env python3
"""List places in the added Swift lines that deserve a look. Candidates, not findings."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from common import git, load, parse_diff

PATTERNS = [
    ("force-unwrap", 8, r"(?<=[\w)\]}])!(?!=)"),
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
DECLARATION = re.compile(r"\b(?:func|var|let|case|struct|class|enum|protocol) +(?!func\b|var\b)([A-Za-z_]\w{3,})")
STRING = re.compile(r'"(\\.|[^"\\])*"')
COMMENTED_CODE = r"//\s*(self\.|let |var |func |if |guard |return\b|\})"


def split_comment(text, in_block):
    """(the line without strings and comments, whether it has a comment, whether a block comment stays open)"""
    code, rest, commented = "", STRING.sub('""', text), in_block
    while rest:
        if in_block:
            _, closed, rest = rest.partition("*/")
            in_block = not closed
            continue
        match = re.search(r"//|/\*", rest)
        if not match:
            return code + rest, commented, False
        code += rest[:match.start()]
        commented = True
        if match.group() == "//":
            break
        rest, in_block = rest[match.end():], True
    return code, commented, in_block


def opens_block(code):
    code = code.rstrip()
    return code.endswith("{") or bool(re.search(r"\{[^{}]*\bin$", code))


def scan_file(path, lines, add, declared):
    in_block, last, codes, comment_lines = False, None, {}, set()
    for n in sorted(lines):
        old, text = lines[n]
        stripped = text.strip()
        if last is None or n != last + 1:
            in_block = stripped.startswith("*")
        last = n
        code, commented, in_block = split_comment(text, in_block)
        codes[n] = code
        only_comment = commented and not code.strip()
        if old is not None:
            continue
        previous = lines.get(n - 1, (None, None))[1]
        if not stripped and previous is not None and not previous.strip():
            add(path, n, "double-blank-line", 26, "")
        if n - 1 in lines and lines[n - 1][0] is None and opens_block(codes[n - 1]) and stripped \
                and not stripped.startswith("}"):
            add(path, n, "no-blank-after-brace", 26, previous)
        if commented and not stripped.startswith("// MARK:"):
            if only_comment:
                comment_lines.add(n)
            if not (only_comment and n - 1 in comment_lines):
                if re.match(COMMENTED_CODE, stripped):
                    add(path, n, "commented-code", 16, text)
                else:
                    add(path, n, "comment", 15, text)
        if only_comment:
            continue
        for kind, rule, pattern in PATTERNS:
            if re.search(pattern, code) and not (kind == "force-unwrap" and "IBOutlet" in code) \
                    and not (kind == "crash" and "init(coder:)" in text):
                add(path, n, kind, rule, text)
        if "override" not in code and "@objc" not in code:
            for name in DECLARATION.findall(code):
                declared.setdefault(name, (path, n, text))


def name_uses(repo, sha, names):
    """How often each name appears at the commit. One linear pass: git grep with thousands of fixed names takes minutes."""
    if not names:
        return Counter()
    words = git(repo, "grep", "-I", "-h", "-o", "-E", "[A-Za-z_][A-Za-z0-9_]{3,}", sha, "--",
                "*.swift", "*.xib", "*.storyboard", check=False).stdout
    wanted = set(names)
    return Counter(word for word in words.split("\n") if word in wanted)


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: mechanical.py <run-folder>")
    run = Path(sys.argv[1])
    meta = load(run, "meta.json")
    candidates, declared = [], {}

    def add(path, line, kind, rule, text):
        candidates.append({"file": path, "line": line, "kind": kind, "rule": rule, "text": text.strip()[:160]})

    for path, info in parse_diff((run / "diff.patch").read_text()).items():
        if path.endswith(".swift"):
            scan_file(path, info["lines"], add, declared)

    uses = name_uses(meta["repo"], meta["head_sha"], list(declared))
    for name, (path, n, text) in declared.items():
        if uses[name] == 1:
            add(path, n, "maybe-unused", 16, text)

    (run / "candidates.json").write_text(json.dumps(candidates, ensure_ascii=False, indent=1))
    counts = {}
    for c in candidates:
        counts[c["kind"]] = counts.get(c["kind"], 0) + 1
    print(f"{len(candidates)} candidates:", ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))


if __name__ == "__main__":
    main()
