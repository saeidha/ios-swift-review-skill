#!/usr/bin/env python3
"""Pair a replay run's findings with the saved review comments of that MR."""
import json
import sys
from pathlib import Path

from common import data_dir, fail, load

NEAR = 8


def near(thread, finding):
    if finding.get("side") == "old":
        line = None if thread["line"] else thread.get("old_line")
    else:
        line = thread["line"]
    return thread["file"] == finding["file"] and bool(line) and abs(line - finding["line"]) <= NEAR


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: compare.py <run-folder>")
    run = Path(sys.argv[1])
    iid = load(run, "meta.json")["iid"]
    source = data_dir() / "comments.json"
    if not source.exists():
        fail("no saved comments; run sync.py first")
    real = [t for t in json.loads(source.read_text())["threads"] if t["mr"] == iid and t["review"]]
    findings = load(run, "findings.json")

    matched = set()
    for f in findings:
        close = [t for t in real if near(t, f)]
        matched.update(t["id"] for t in close)
        print(f"\nfinding #{f['id']} {f['file']}:{f['line']}\n  skill: {f['body']}")
        for t in close:
            print(f"  yours (line {t['line'] or t.get('old_line')}): {t['notes'][0]['body']}")
    missed = [t for t in real if t["id"] not in matched]
    print(f"\n{len(findings)} findings, {len(real)} of your comments, {len(matched)} with a finding nearby")
    for t in missed:
        print(f"  not found: {t['file']}:{t['line'] or t.get('old_line')} {t['notes'][0]['body'][:100]}")


if __name__ == "__main__":
    main()
