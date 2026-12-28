#!/usr/bin/env python3
"""Check the wording and placement of findings.json before the user sees it."""
import collections
import re
import sys
from pathlib import Path

from common import load, parse_diff

TELLS = [("half-space", "\u200c"), ("em dash", "\u2014"), ("tanween", "[\u064b\u064c\u064d]"),
         ("bullet or heading", r"(?m)^\s*([-*•]|#{1,6})\s+"), ("severity label", r"(?i)\[(critical|major|minor)\]|^nit:"),
         ("formal wording", "می ?باشد|لازم به ذکر|شایان ذکر|توصیه می|پیشنهاد می ?شود|گردد|جهت |شما"),
         ("decorative emoji", "[\U0001F300-\U0001FAFF\u2705\u274c]")]


def lint(findings, files):
    problems = []
    for f in findings:
        where, body = f"#{f['id']}", f["body"]
        for name, pattern in TELLS:
            if re.search(pattern, body):
                problems.append(f"{where}: {name}")
        words = len(body.split())
        if words > 60 or (words > 40 and f.get("rule") not in (2, 5, 6, 9)):
            problems.append(f"{where}: {words} words is long")
        if f.get("rule") in (15, 20, 21, 26, 27) and words > 25:
            problems.append(f"{where}: a nit over 25 words")
        info = files.get(f["file"])
        if info is None or f["line"] not in info["lines"]:
            problems.append(f"{where}: {f['file']}:{f['line']} is not a line of the diff")
    if len(findings) > 15:
        problems.append(f"{len(findings)} comments, the limit is 15")
    if sum(f.get("rule") in (15, 20, 21, 26, 27) for f in findings) > 5:
        problems.append("more than 5 nits")
    if sum(f["body"].count("***") > 0 for f in findings) > 3:
        problems.append("more than 3 comments marked ***")
    for body, count in collections.Counter(f["body"].strip() for f in findings).items():
        if count > 2:
            problems.append(f"the same comment {count} times: {body[:40]}")
    return problems


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: voice_lint.py <run-folder>")
    run = Path(sys.argv[1])
    problems = lint(load(run, "findings.json"), parse_diff((run / "diff.patch").read_text()))
    print("\n".join(problems) if problems else "ok")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
