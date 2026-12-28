"""Shared helpers: git, GitLab (through glab), diff parsing, and the data folder."""
import json
import os
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

DATA_DIR = Path(os.environ.get("IOS_SWIFT_REVIEW_DATA", Path.home() / ".local/share/ios-swift-review-data"))
SECRET_PATHS = [":(exclude,glob)**/Secrets.xcconfig", ":(exclude,glob)**/.env*", ":(exclude,glob)**/*.p8",
                ":(exclude,glob)**/*.p12", ":(exclude,glob)**/*.mobileprovision"]


def fail(message):
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(1)


def git(repo, *args, check=True):
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, errors="replace")
    if check and result.returncode != 0:
        fail(f"git {' '.join(args[:2])}: {result.stderr.strip()}")
    return result


class GitLab:
    def __init__(self, repo):
        url = git(repo, "remote", "get-url", "origin").stdout.strip()
        match = re.match(r"(?:git@|ssh://git@|https?://(?:[^@/]+@)?)([^/:]+)(?::\d+)?[:/](.+?)(?:\.git)?/?$", url)
        if not match:
            fail(f"cannot read a GitLab host and project from origin: {url}")
        self.host, path = match.group(1), match.group(2)
        self.project = "projects/" + urllib.parse.quote(path, safe="")

    def call(self, path, method="GET", body=None):
        command = ["glab", "api", "--method", method, path]
        if body is not None:
            command += ["-H", "Content-Type: application/json", "--input", "-"]
        result = subprocess.run(command, capture_output=True, text=True, env=dict(os.environ, GITLAB_HOST=self.host),
                                input=None if body is None else json.dumps(body))
        if result.returncode != 0:
            fail(f"GitLab {method} {path}: {(result.stderr or result.stdout).strip()[:400]}")
        return json.loads(result.stdout) if result.stdout.strip() else None

    def pages(self, path):
        items, page = [], 1
        while True:
            chunk = self.call(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}")
            if not chunk:
                return items
            items += chunk
            page += 1


def repo_root(start="."):
    return Path(git(start, "rev-parse", "--show-toplevel").stdout.strip())


def data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.chmod(0o700)
    ignore = DATA_DIR / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n")
    return DATA_DIR


def load(run, name):
    return json.loads((Path(run) / name).read_text())


def parse_diff(text):
    """{new_path: {"old_path": str, "lines": {new_line: (old_line or None, text)}}} for lines shown in the diff."""
    files, current, old_path = {}, None, None
    old_line = new_line = 0
    for line in text.split("\n"):
        if line.startswith("diff --git "):
            current, old_path = None, None
        elif line.startswith("--- ") and current is None:
            old_path = line[6:] if line.startswith("--- a/") else None
        elif line.startswith("+++ ") and current is None:
            if line.startswith("+++ b/"):
                path = line[6:]
                current = files.setdefault(path, {"old_path": old_path or path, "lines": {}})
        elif current is not None and line.startswith("@@"):
            old_line, new_line = map(int, re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)", line).groups())
        elif current is not None and line.startswith("+"):
            current["lines"][new_line] = (None, line[1:])
            new_line += 1
        elif current is not None and line.startswith("-"):
            old_line += 1
        elif current is not None and line.startswith(" "):
            current["lines"][new_line] = (old_line, line[1:])
            old_line += 1
            new_line += 1
    return files
