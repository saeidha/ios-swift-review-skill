#!/usr/bin/env python3
"""Split the diff of a run folder into parts for a review with several agents. No model is used."""
import argparse
import json
import re
from pathlib import Path

from collect import COMPANIONS
from common import fail, load, parse_diff

REVIEWED = (".swift", ".strings", ".stringsdict", ".xcstrings", ".plist", ".xib", ".storyboard",
            ".entitlements", ".m", ".h")
TEST_PATH = re.compile(r"(^|/)\w*(Tests|UITests)/|Tests?\.swift$")
PASS_ONE_COMPANIONS = ("swift-concurrency", "uikit-expert", "swiftui-expert-skill")
STYLE_SKILLS = (".claude/skills/ios-swift-style/SKILL.md", ".gemini/config/skills/ios-swift-style/SKILL.md")
PART_LIMIT = 1500
SMALL_LIMIT = 400
DESCRIPTION_LIMIT = 20000
ARGS_LINE = "const P = typeof args === 'string' ? JSON.parse(args) : args"


def diff_files(diff):
    """[{path, text, added, removed, added_text}] for every file section of the diff."""
    files = []
    for section in re.split(r"(?m)^(?=diff --git )", diff):
        if not section.startswith("diff --git "):
            continue
        parsed = parse_diff(section)
        if parsed:
            path, info = next(iter(parsed.items()))
            added = [text for old, text in info["lines"].values() if old is None]
            removed = len(info["removed"])
        else:
            path, added, removed = section.split("\n", 1)[0].split(" b/", 1)[-1], [], 0
        files.append({"path": path, "text": section, "added": len(added), "removed": removed,
                      "added_text": "\n".join(added)})
    return files


def skip_reason(file, only, include_tests):
    path = file["path"]
    if only and not path.startswith(tuple(only)):
        return "outside --only"
    if not path.endswith(REVIEWED):
        return "not a reviewed file type"
    if not include_tests and TEST_PATH.search(path):
        return "test file"
    if not file["added"] and not file["removed"]:
        return "no text change"
    return None


def folder(path):
    parts = path.split("/")
    return "/".join(parts[:min(2, len(parts) - 1)]) or "."


def size(files):
    return sum(f["added"] + f["removed"] for f in files)


def pack(files, limit):
    """Files of one folder stay together when the folder fits in a part; small neighbouring folders share one."""
    groups = {}
    for file in sorted(files, key=lambda f: f["path"]):
        groups.setdefault(folder(file["path"]), []).append(file)

    parts, current = [], []
    for group in groups.values():
        pieces = [group] if size(group) <= limit else [[file] for file in group]
        for piece in pieces:
            if current and size(current) + size(piece) > limit:
                parts.append(current)
                current = []
            current = current + piece
    if current:
        parts.append(current)
    return parts


def style_skill(home):
    for candidate in STYLE_SKILLS:
        if (home / candidate).exists():
            return str(home / candidate)
    fail("the ios-swift-style skill is not installed; run install.sh")


def build(run, only=(), include_tests=False, limit=PART_LIMIT, style=None, deep=False):
    meta = load(run, "meta.json")
    candidates = load(run, "candidates.json")
    reviewed, not_reviewed = [], []
    for file in diff_files((run / "diff.patch").read_text()):
        reason = skip_reason(file, only, include_tests)
        if reason:
            not_reviewed.append({"file": file["path"], "reason": reason, "lines": file["added"] + file["removed"]})
        else:
            reviewed.append(file)
    if not reviewed:
        fail("nothing to review after the filters")

    folder_of_parts = run / "parts"
    folder_of_parts.mkdir(exist_ok=True)
    parts = []
    for number, files in enumerate(pack(reviewed, limit), 1):
        paths = [f["path"] for f in files]
        patch = folder_of_parts / f"part-{number}.patch"
        listed = folder_of_parts / f"part-{number}.candidates.json"
        patch.write_text("".join(f["text"] for f in files))
        listed.write_text(json.dumps([c for c in candidates if c["file"] in paths], ensure_ascii=False, indent=1))
        added_text = "\n".join(f["added_text"] for f in files)
        parts.append({"id": number, "files": paths, "added": sum(f["added"] for f in files),
                      "removed": sum(f["removed"] for f in files), "patch": str(patch), "candidates": str(listed),
                      "companions": [name for name in PASS_ONE_COMPANIONS
                                     if re.search(COMPANIONS[name], added_text)]})

    skill_dir = Path(__file__).resolve().parent.parent
    return {"repo": meta["repo"], "run": str(run), "skill_dir": str(skill_dir),
            "style_skill": style or style_skill(Path.home()), "base_sha": meta["base_sha"],
            "head_sha": meta["head_sha"], "mode": "own" if meta.get("local") else "mr",
            "description": (meta.get("description") or "")[:DESCRIPTION_LIMIT], "deep": deep,
            "tier": "small" if size(reviewed) <= SMALL_LIMIT else "split",
            "parts": parts, "not_reviewed": not_reviewed}


def workflow_script(plan):
    """The workflow with this plan inside it, so nobody has to retype the plan as arguments."""
    source = (Path(__file__).resolve().parent / "review_workflow.js").read_text()
    if source.count(ARGS_LINE) != 1:
        fail("review_workflow.js no longer has the line that reads the plan")
    return source.replace(ARGS_LINE, "const P = " + json.dumps(plan, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--only", action="append", default=[], help="review only paths that start with this")
    parser.add_argument("--include-tests", action="store_true", help="review test files line by line too")
    parser.add_argument("--limit", type=int, default=PART_LIMIT, help="changed lines in one part")
    parser.add_argument("--deep", action="store_true", help="stronger models for both passes, about twice the cost")
    args = parser.parse_args()

    run = args.run.resolve()
    plan = build(run, args.only, args.include_tests, args.limit, deep=args.deep)
    (run / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1))
    (run / "review.js").write_text(workflow_script(plan))

    finders = len(plan["parts"]) * (1 if plan["tier"] == "small" else 2)
    print(f"workflow script: {run / 'review.js'}")
    print(f"tier {plan['tier']}, {len(plan['parts'])} parts, {finders} finders and about {len(plan['parts'])} to "
          f"{2 * len(plan['parts'])} verifiers")
    for part in plan["parts"]:
        print(f"  part {part['id']}: {len(part['files'])} files, +{part['added']} -{part['removed']}")
    skipped = {}
    for item in plan["not_reviewed"]:
        files, lines = skipped.get(item["reason"], (0, 0))
        skipped[item["reason"]] = (files + 1, lines + item["lines"])
    for reason, (files, lines) in skipped.items():
        print(f"  not reviewed: {files} files, {lines} changed lines ({reason})")


if __name__ == "__main__":
    main()
