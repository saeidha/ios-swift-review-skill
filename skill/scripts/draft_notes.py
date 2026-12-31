#!/usr/bin/env python3
"""Turn chosen findings into GitLab draft notes or one pending GitHub review. Dry run unless --create <code> is given. Never publishes."""
import argparse
import hashlib
import json
from pathlib import Path

from common import GitHub, diff_has_line, drafted_log, fail, line_place, load, parse_diff, remote


def comment_position(meta, info, finding):
    position = {"position_type": "text", "base_sha": meta["base_sha"], "start_sha": meta["start_sha"],
                "head_sha": meta["head_sha"], "old_path": info["old_path"], "new_path": finding["file"]}
    if finding.get("side") == "old":
        position["old_line"] = finding["line"]
        return position
    position["new_line"] = finding["line"]
    old_line = info["lines"][finding["line"]][0]
    if old_line is not None:
        position["old_line"] = old_line
    return position


def comment_key(body, position):
    return (body, *line_place(position))


def shown_line(position):
    path, new_line, old_line = line_place(position)
    return f"{path}:{new_line}" if new_line else f"{path}:{old_line} (removed line)"


def github_comment(note):
    path, new_line, old_line = line_place(note["position"])
    return {"path": path, "body": note["note"], "line": new_line or old_line, "side": "RIGHT" if new_line else "LEFT"}


def create_review(github, meta, notes):
    pr_path = f"{github.project}/pulls/{meta['iid']}"
    if github.call(pr_path)["head"]["sha"] != meta["head_sha"]:
        fail("the PR changed since it was reviewed; collect it again")
    if any(review["state"] == "PENDING" for review in github.pages(f"{pr_path}/reviews")):
        fail("you already have a pending review on this PR; submit or delete it first")
    # A review created without an event stays pending: only its author sees it.
    github.call(f"{pr_path}/reviews", method="POST",
                body={"commit_id": meta["head_sha"], "comments": [github_comment(note) for note in notes]})
    for note in notes:
        record_draft(meta["iid"], note)
    print(f"Created a pending review with {len(notes)} comments on #{meta['iid']}. Submit it on GitHub.")


def record_draft(iid, note):
    path, new_line, old_line = line_place(note["position"])
    with drafted_log().open("a") as log:
        log.write(json.dumps({"mr": iid, "file": path, "line": new_line, "old_line": old_line, "body": note["note"]},
                             ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    parser.add_argument("--ids", required=True, help="finding ids to draft, for example 1,3")
    parser.add_argument("--create", metavar="CODE", help="the confirmation code printed by the dry run")
    args = parser.parse_args()

    run = Path(args.run)
    meta = load(run, "meta.json")
    if meta.get("local"):
        fail("this is a review of your own branch; there is no request to draft on")
    if meta.get("replay"):
        fail("this is a replay run; it cannot be posted")
    findings = {f["id"]: f for f in load(run, "findings.json")}
    files = parse_diff((run / "diff.patch").read_text())

    notes = []
    for i in (int(x) for x in args.ids.split(",")):
        finding = findings.get(i) or fail(f"no finding {i}")
        info = files.get(finding["file"])
        if not diff_has_line(info, finding):
            fail(f"finding {i}: {finding['file']}:{finding['line']} is not a line of the diff")
        notes.append({"note": finding["body"], "position": comment_position(meta, info, finding)})

    code = hashlib.sha256(json.dumps(notes, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:8]
    for i, note in zip(args.ids.split(","), notes):
        print(f"--- #{i} {shown_line(note['position'])}\n{note['note']}\n")
    if not args.create:
        print(f"Dry run: {len(notes)} draft notes for !{meta['iid']}. Nothing was sent. Confirmation code: {code}")
        return
    if args.create != code:
        fail("the code does not match this text; run the dry run again and confirm it")

    gitlab = remote(meta["repo"])
    if isinstance(gitlab, GitHub):
        create_review(gitlab, meta, notes)
        return
    mr_path = f"{gitlab.project}/merge_requests/{meta['iid']}"
    if gitlab.call(mr_path)["diff_refs"]["head_sha"] != meta["head_sha"]:
        fail("the MR changed since it was reviewed; collect it again")
    existing = {comment_key(d.get("note"), d.get("position")) for d in gitlab.pages(f"{mr_path}/draft_notes")}

    created = 0
    for note in notes:
        if comment_key(note["note"], note["position"]) in existing:
            print("already drafted:", shown_line(note["position"]))
            continue
        result = gitlab.call(f"{mr_path}/draft_notes", method="POST", body=note)
        record_draft(meta["iid"], note)
        created += 1
        attached = result.get("position") or {}
        if not (attached.get("new_line") or attached.get("old_line")):
            print("warning: not attached to its line:", shown_line(note["position"]))
    print(f"Created {created} draft notes on !{meta['iid']}. Only you can see them until you press Submit in GitLab.")


if __name__ == "__main__":
    main()
