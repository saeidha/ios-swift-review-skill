#!/usr/bin/env python3
"""Find functions that moved to another file and changed on the way. No model is used.
Initialisers are left out: by name and shape alone, two unrelated types look like one that moved."""
import difflib
import re
from collections import Counter

FUNCTION = re.compile(
    r"^\s*(?:@\w+(?:\([^)]*\))?\s+)*"
    r"(?:(?:public|private|internal|fileprivate|open|final|static|class|override|mutating|nonisolated|convenience|"
    r"required)(?:\(set\))?\s+)*"
    r"(?:func\s+(?P<func>[^\s(<]+)|var\s+(?P<var>\w+)\s*:[^=]*\{)")
ACCESS = re.compile(r"^(?:(?:public|private|internal|fileprivate|open|final)\s+)+")
SAME_NAME = 0.3
RENAMED = 0.75
RENAMED_LINES = 6
DISTINCT_NAME = 10
MAX_PAIRS = 60
MAX_LINES = 40


def braces(line):
    """The line without string contents and comments, so that only real braces are left to count."""
    return re.sub(r"//.*", "", re.sub(r'"(?:\\.|[^"\\])*"', '""', line))


def body_end(lines, start):
    """Index of the line that closes the function starting at `start`, or None when it has no body."""
    depth, opened = 0, False
    for position in range(start, len(lines)):
        if position > start and not opened and FUNCTION.match(lines[position]):
            return None
        for char in braces(lines[position]):
            if char == "{":
                depth, opened = depth + 1, True
            elif char == "}":
                depth -= 1
                if depth < 0:
                    return None
        if opened and depth == 0:
            return position
    return None


def functions(path, text):
    lines = text.splitlines()
    found = []
    for start, line in enumerate(lines):
        match = FUNCTION.match(line)
        end = body_end(lines, start) if match else None
        if end is None:
            continue
        body = [part for part in (raw.strip() for raw in lines[start:end + 1]) if part and not part.startswith("//")]
        body[0] = ACCESS.sub("", body[0])
        found.append({"name": match["func"] or match["var"], "path": path, "line": start + 1,
                      "body": tuple(body)})
    return found


def similarity(one, other, only_one_each):
    """How alike two functions are, or None when they are not the same one. A long name that occurs once on
    each side is enough by itself: a rewritten body is where behaviour gets lost."""
    matcher = difflib.SequenceMatcher(None, one["body"], other["body"], autojunk=False)
    same_name = one["name"] == other["name"]
    if same_name and only_one_each and len(one["name"]) >= DISTINCT_NAME:
        needed = 0
    elif same_name:
        needed = SAME_NAME
    elif min(len(one["body"]), len(other["body"])) >= RENAMED_LINES:
        needed = RENAMED
    else:
        return None
    if matcher.quick_ratio() < needed or matcher.ratio() < needed:
        return None
    return same_name, matcher.ratio()


def moved_changes(old, new):
    """[(base function, head function)] for functions that left a file and came back edited in another one.
    `old` and `new` are {path: text} of the changed files at the base and head commit."""
    before = [f for path, text in old.items() for f in functions(path, text)]
    after = [f for path, text in new.items() for f in functions(path, text)]
    stayed = {(f["path"], f["body"]) for f in before} & {(f["path"], f["body"]) for f in after}
    gone = [f for f in before if (f["path"], f["body"]) not in stayed]
    arrived = [f for f in after if (f["path"], f["body"]) not in stayed]

    unchanged = {}
    for function in arrived:
        unchanged.setdefault(function["body"], []).append(function)
    moved_as_is = []
    for function in gone:
        if unchanged.get(function["body"]):
            moved_as_is += [function, unchanged[function["body"]].pop()]
    taken = {id(f) for f in moved_as_is}

    leaving = Counter(f["name"] for f in gone if id(f) not in taken)
    coming = Counter(f["name"] for f in arrived if id(f) not in taken)
    scored = []
    for one in gone:
        for other in arrived:
            if id(one) in taken or id(other) in taken:
                continue
            score = similarity(one, other, leaving[one["name"]] == coming[one["name"]] == 1)
            if score:
                scored.append((score, one, other))

    pairs = []
    for _, one, other in sorted(scored, key=lambda item: item[0], reverse=True):
        if id(one) in taken or id(other) in taken:
            continue
        taken.update((id(one), id(other)))
        if one["path"] != other["path"]:
            pairs.append((one, other))
    return pairs


def differing_lines(one, other):
    matcher = difflib.SequenceMatcher(None, one["body"], other["body"], autojunk=False)
    lines = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag != "equal":
            lines += [f"- {line}" for line in one["body"][i1:i2]] + [f"+ {line}" for line in other["body"][j1:j2]]
    return lines


def report(pairs):
    """The smallest differences come first: they are the ones an eye skips."""
    blocks = []
    listed = sorted(((differing_lines(one, other), one, other) for one, other in pairs),
                    key=lambda item: (len(item[0]), item[1]["path"], item[1]["line"]))
    for lines, one, other in listed[:MAX_PAIRS]:
        if len(lines) > MAX_LINES:
            lines = lines[:MAX_LINES] + [f"... {len(lines) - MAX_LINES} more lines differ, compare the two"]
        blocks.append("\n".join([f"## {one['name']}: {one['path']}:{one['line']} (base) -> "
                                 f"{other['path']}:{other['line']} (head)", *lines]))
    if len(listed) > MAX_PAIRS:
        blocks.append(f"{len(listed) - MAX_PAIRS} more moved functions differ and are not listed.")
    return "\n\n".join(blocks)
