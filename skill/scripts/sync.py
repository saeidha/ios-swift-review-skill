#!/usr/bin/env python3
"""Fetch your own GitLab MR comments (read only) into the private data folder."""
import argparse
import datetime
import json

from common import GitLab, data_dir, drafted_log, line_place, repo_root


def read_drafted():
    log = drafted_log()
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def written_by_skill(iid, position, notes, me, drafted):
    """One flag per note: was this note of yours drafted by the skill (and so is not your voice)?"""
    bodies = {d["body"].strip() for d in drafted if d["mr"] == iid}
    places = {(d["file"], d["line"], d["old_line"]) for d in drafted if d["mr"] == iid}
    return [n["author"]["id"] == me and (n["body"].strip() in bodies or (i == 0 and line_place(position) in places))
            for i, n in enumerate(notes)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--since", help="YYYY-MM-DD; default: the last sync, else one year ago")
    args = parser.parse_args()

    gitlab = GitLab(repo_root(args.repo))
    target = data_dir() / "comments.json"
    saved = json.loads(target.read_text()) if target.exists() else {}
    since = args.since or saved.get("synced_at") or str(datetime.date.today() - datetime.timedelta(days=365))
    me = gitlab.call("user")["id"]
    project_id = gitlab.call(gitlab.project)["id"]

    events = gitlab.pages(f"users/{me}/events?action=commented&after={since}")
    iids = sorted({e["note"]["noteable_iid"] for e in events
                   if e.get("project_id") == project_id and e["note"]["noteable_type"] == "MergeRequest"})
    threads = {t["id"]: t for t in saved.get("threads", [])}
    drafted = read_drafted()
    for iid in iids:
        mr_path = f"{gitlab.project}/merge_requests/{iid}"
        author = gitlab.call(mr_path)["author"]["id"]
        for discussion in gitlab.pages(f"{mr_path}/discussions"):
            notes = [n for n in discussion["notes"] if not n["system"]]
            if not any(n["author"]["id"] == me for n in notes):
                continue
            position = notes[0].get("position") or {}
            by_skill = written_by_skill(iid, position, notes, me, drafted)
            threads[discussion["id"]] = {
                "id": discussion["id"], "mr": iid,
                "review": author != me and notes[0]["author"]["id"] == me and not by_skill[0],
                "created_at": notes[0]["created_at"], "file": position.get("new_path"),
                "line": position.get("new_line"), "old_line": position.get("old_line"),
                "resolved": notes[0].get("resolved"),
                "notes": [{"mine": n["author"]["id"] == me, "by_skill": skill, "at": n["created_at"], "body": n["body"]}
                          for n, skill in zip(notes, by_skill)]}

    target.write_text(json.dumps({"synced_at": str(datetime.date.today() - datetime.timedelta(days=1)),
                                  "threads": list(threads.values())}, ensure_ascii=False, indent=1))
    new = [t for t in threads.values() if t["created_at"][:10] >= since]
    print(f"{len(new)} threads since {since} on {len(iids)} MRs; {len(threads)} saved in {target}")


if __name__ == "__main__":
    main()
