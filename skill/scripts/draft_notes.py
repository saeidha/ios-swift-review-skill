#!/usr/bin/env python3
"""Turn chosen findings into GitLab draft notes. Dry run unless --create <code> is given. Never publishes."""
import argparse
import hashlib
import json
from pathlib import Path

from common import GitLab, fail, load, parse_diff


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    parser.add_argument("--ids", required=True, help="finding ids to draft, for example 1,3")
    parser.add_argument("--create", metavar="CODE", help="the confirmation code printed by the dry run")
    args = parser.parse_args()

    run = Path(args.run)
    meta = load(run, "meta.json")
    if meta.get("local"):
        fail("this is a review of your own branch; there is no merge request to draft on")
    if meta.get("replay"):
        fail("this is a replay run; it cannot be posted")
    findings = {f["id"]: f for f in load(run, "findings.json")}
    files = parse_diff((run / "diff.patch").read_text())

    notes = []
    for i in (int(x) for x in args.ids.split(",")):
        finding = findings.get(i) or fail(f"no finding {i}")
        info = files.get(finding["file"])
        if info is None or finding["line"] not in info["lines"]:
            fail(f"finding {i}: {finding['file']}:{finding['line']} is not a line of the diff")
        old_line = info["lines"][finding["line"]][0]
        position = {"position_type": "text", "base_sha": meta["base_sha"], "start_sha": meta["start_sha"],
                    "head_sha": meta["head_sha"], "old_path": info["old_path"], "new_path": finding["file"],
                    "new_line": finding["line"]}
        if old_line is not None:
            position["old_line"] = old_line
        notes.append({"note": finding["body"], "position": position})

    code = hashlib.sha256(json.dumps(notes, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:8]
    for i, note in zip(args.ids.split(","), notes):
        print(f"--- #{i} {note['position']['new_path']}:{note['position']['new_line']}\n{note['note']}\n")
    if not args.create:
        print(f"Dry run: {len(notes)} draft notes for !{meta['iid']}. Nothing was sent. Confirmation code: {code}")
        return
    if args.create != code:
        fail("the code does not match this text; run the dry run again and confirm it")

    gitlab = GitLab(meta["repo"])
    mr_path = f"{gitlab.project}/merge_requests/{meta['iid']}"
    if gitlab.call(mr_path)["diff_refs"]["head_sha"] != meta["head_sha"]:
        fail("the MR changed since it was reviewed; collect it again")
    existing = {(d.get("note"), (d.get("position") or {}).get("new_line")) for d in gitlab.pages(f"{mr_path}/draft_notes")}

    created = 0
    for note in notes:
        if (note["note"], note["position"]["new_line"]) in existing:
            print("already drafted:", note["position"]["new_path"], note["position"]["new_line"])
            continue
        result = gitlab.call(f"{mr_path}/draft_notes", method="POST", body=note)
        created += 1
        if not (result.get("position") or {}).get("new_line"):
            print("warning: not attached to its line:", note["position"]["new_path"], note["position"]["new_line"])
    print(f"Created {created} draft notes on !{meta['iid']}. Only you can see them until you press Submit in GitLab.")


if __name__ == "__main__":
    main()
