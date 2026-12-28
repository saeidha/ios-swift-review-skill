#!/usr/bin/env python3
"""Fetch one merge request, or the current local branch (read only), into a run folder."""
import argparse
import json
import re
from pathlib import Path

from common import DIFF, SECRET_PATHS, GitLab, data_dir, fail, git, parse_diff, repo_root

COMPANIONS = {
    "swift-concurrency": r"\bTask\b|\bawait\b|\bactor\b|@MainActor|Sendable|DispatchQueue",
    "uikit-expert": r"UIView|UIViewController|UITableView|UICollectionView|NSLayoutConstraint",
    "swiftui-expert-skill": r"import SwiftUI",
    "swift-testing-expert": r"import Testing|@Test|#expect",
    "swift-security-expert": r"Keychain|SecItem|CryptoKit|LAContext|apiKey|accessToken",
    "swift-api-design-guidelines-skill": r"\bprotocol \w+|\bpublic (func|struct|class|enum)",
}


def merge_request_source(repo, iid, before):
    gitlab = GitLab(repo)
    mr_path = f"{gitlab.project}/merge_requests/{iid}"
    mr = gitlab.call(mr_path)

    refs = mr.get("diff_refs") or {}
    base, start, head = refs.get("base_sha"), refs.get("start_sha"), refs.get("head_sha")
    if before:
        older = sorted((v for v in gitlab.pages(f"{mr_path}/versions") if v["created_at"][:10] < before),
                       key=lambda v: v["created_at"])
        if not older:
            fail(f"no version of !{iid} before {before}")
        base, start, head = (older[-1][key] for key in ("base_commit_sha", "start_commit_sha", "head_commit_sha"))
    if not (base and head):
        fail(f"!{iid} has no diff yet")

    git(repo, "fetch", "--quiet", "--no-tags", "origin", f"refs/merge-requests/{iid}/head", mr["target_branch"],
        check=False)
    for sha in (base, head):
        if git(repo, "cat-file", "-e", f"{sha}^{{commit}}", check=False).returncode != 0:
            git(repo, "fetch", "--quiet", "--no-tags", "origin", sha)

    threads = []
    if not before:
        for discussion in gitlab.pages(f"{mr_path}/discussions"):
            notes = [n for n in discussion["notes"] if not n["system"]]
            if notes:
                position = notes[0].get("position") or {}
                threads.append({"file": position.get("new_path"), "line": position.get("new_line"),
                                "old_line": position.get("old_line"),
                                "resolved": notes[0].get("resolved"),
                                "notes": [{"by": n["author"]["username"], "body": n["body"]} for n in notes]})

    meta = {"iid": int(iid), "local": False, "title": mr["title"], "description": mr.get("description"),
            "author": mr["author"]["username"], "source_branch": mr["source_branch"],
            "target_branch": mr["target_branch"], "base_sha": base, "start_sha": start, "head_sha": head,
            "repo": str(repo), "replay": bool(before)}
    folder = Path(iid) / (f"replay-{head[:10]}" if before else head[:10])
    return meta, threads, folder, f"!{iid} by {meta['author']} -> {meta['target_branch']}: {meta['title']}"


def default_target(repo):
    if git(repo, "rev-parse", "--verify", "--quiet", "origin/develop", check=False).returncode == 0:
        return "develop"
    head = git(repo, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD", check=False).stdout.strip()
    if not head:
        fail("cannot tell which branch this will merge into; pass --base <branch>")
    return head.removeprefix("origin/")


def local_source(repo, target):
    target = (target or default_target(repo)).removeprefix("origin/")
    if git(repo, "fetch", "--quiet", "--no-tags", "origin", target, check=False).returncode != 0:
        print(f"warning: could not fetch {target}; comparing with the last fetched origin/{target}")
    head = git(repo, "rev-parse", "HEAD").stdout.strip()
    base = git(repo, "merge-base", f"origin/{target}", head).stdout.strip()
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if base == head:
        fail(f"{branch} has no commits that origin/{target} lacks")

    uncommitted = git(repo, "status", "--porcelain").stdout.splitlines()
    if uncommitted:
        print(f"warning: {len(uncommitted)} uncommitted or untracked paths are NOT part of this review")

    commits = git(repo, "log", "--reverse", "--format=%s", f"{base}..{head}").stdout.strip()
    meta = {"iid": None, "local": True, "title": branch, "description": commits, "author": None,
            "source_branch": branch, "target_branch": target, "base_sha": base, "start_sha": base,
            "head_sha": head, "repo": str(repo), "replay": False}
    folder = Path("local") / re.sub(r"[^\w.-]+", "-", branch) / head[:10]
    return meta, [], folder, f"own branch {branch} -> {target}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("mr", nargs="?", help="merge request number, with or without !")
    source.add_argument("--local", action="store_true", help="review the current branch before it has a merge request")
    parser.add_argument("--base", help="with --local: the branch it will merge into; default: develop, else origin/HEAD")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--before", help="replay: use the last MR version created before this date (YYYY-MM-DD)")
    args = parser.parse_args()
    if args.local and args.before:
        parser.error("--before needs a merge request")

    repo = repo_root(args.repo)
    if args.local:
        meta, threads, folder, summary = local_source(repo, args.base)
    else:
        meta, threads, folder, summary = merge_request_source(repo, args.mr.lstrip("!"), args.before)
    base, head = meta["base_sha"], meta["head_sha"]

    diff = git(repo, *DIFF, base, head, "--", ".", *SECRET_PATHS).stdout
    run = data_dir() / "runs" / folder
    run.mkdir(parents=True, exist_ok=True)

    files = parse_diff(diff)
    added = "\n".join(text for f in files.values() for old, text in f["lines"].values() if old is None)
    swift_added = sum(1 for path, f in files.items() if path.endswith(".swift")
                      for old, _ in f["lines"].values() if old is None)

    (run / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    (run / "diff.patch").write_text(diff)
    (run / "files.txt").write_text(git(repo, *DIFF, "--numstat", base, head, "--", ".", *SECRET_PATHS).stdout)
    (run / "threads.json").write_text(json.dumps(threads, ensure_ascii=False, indent=1))

    print(f"run folder: {run}")
    print(f"data folder: {data_dir()}")
    print(summary)
    print(f"{len(files)} files, {swift_added} added Swift lines, {len(threads)} existing threads")
    print("companion skills:", ", ".join(k for k, pattern in COMPANIONS.items() if re.search(pattern, added)) or "none")


if __name__ == "__main__":
    main()
