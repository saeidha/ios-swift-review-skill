import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).resolve().parent.parent / "skill" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import common  # noqa: E402
import draft_notes  # noqa: E402
import sync  # noqa: E402
import voice_lint  # noqa: E402

SAMPLE = """final class Sample {
    /* a block comment
       on two lines */
    let limit = 1 // trailing
    let address = URL(string: "http://example.com")!
    let first = values["a"]!
    let made = make()!
    func run(isOn: Bool) {

        if !isOn, limit != 2 { return }
        self.load { [weak self] in
            self?.finish()
        }
    }
    struct Nested {
        let count: Int
    }
}
"""


class Repo(unittest.TestCase):

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name) / "repo"
        self.root.mkdir()
        self.git("init", "-q")

    def tearDown(self):
        self.folder.cleanup()

    def git(self, *args):
        command = ["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@t",
                   "-c", "diff.noprefix=false", *args]
        return subprocess.run(command, capture_output=True, text=True, check=True).stdout

    def commit(self, files, deleted=()):
        for name, text in files.items():
            (self.root / name).write_text(text)
            self.git("add", name)
        for name in deleted:
            self.git("rm", "-q", name)
        self.git("commit", "-qm", "change")

    def last_diff(self):
        return self.git(*common.DIFF, "HEAD~1", "HEAD")


class ParseDiff(Repo):

    def test_space_persian_name_deleted_file_and_removed_line(self):
        self.commit({"A + B.swift": "one\n", "نام.swift": "one\n", "Gone.swift": "old\n"})
        self.commit({"A + B.swift": "two\n", "نام.swift": "one\nnew\n"}, deleted=["Gone.swift"])

        files = common.parse_diff(self.last_diff())

        self.assertEqual(sorted(files), ["A + B.swift", "Gone.swift", "نام.swift"])
        self.assertEqual(files["A + B.swift"]["removed"], {1: "one"})
        self.assertEqual(files["Gone.swift"]["removed"], {1: "old"})


class Mechanical(Repo):

    def candidates(self, source):
        self.commit({"Base.swift": "\n"})
        self.commit({"Sample File.swift": source})
        run = Path(self.folder.name) / "run"
        run.mkdir()
        (run / "diff.patch").write_text(self.last_diff())
        meta = {"repo": str(self.root), "head_sha": self.git("rev-parse", "HEAD").strip()}
        (run / "meta.json").write_text(json.dumps(meta))
        subprocess.run([sys.executable, "-B", str(SCRIPTS / "mechanical.py"), str(run)], check=True,
                       capture_output=True)
        return json.loads((run / "candidates.json").read_text())

    def lines(self, candidates, kind):
        return [c["line"] for c in candidates if c["kind"] == kind]

    def test_unwraps_comments_and_blank_lines(self):
        found = self.candidates(SAMPLE)

        self.assertEqual(self.lines(found, "force-unwrap"), [5, 6, 7])
        self.assertEqual(self.lines(found, "comment"), [2, 4])
        self.assertEqual(self.lines(found, "no-blank-after-brace"), [2, 12, 16])

    def test_unused_names_past_the_first_two_hundred(self):
        found = self.candidates("".join(f"let name{i:04d} = 1\n" for i in range(250)))

        self.assertEqual(len(self.lines(found, "maybe-unused")), 250)


class VoiceLint(unittest.TestCase):

    def problems(self, body):
        finding = {"id": 1, "file": "a", "line": 1, "rule": 4, "body": body}
        return voice_lint.lint([finding], {"a": {"lines": {1: (None, "")}, "removed": {}}})

    def test_ordinary_words_pass(self):
        for body in ["شماره خط اشتباهه", "جهت حرکت برعکس شده", "وقتی برگردد پاک میشه", "برمیگردد"]:
            self.assertEqual(self.problems(body), [], body)

    def test_formal_wording_fails(self):
        for body in ["شما اینو ببین", "حذف میگردد", "جهت بررسی", "پاک گردد"]:
            self.assertEqual(self.problems(body), ["#1: formal wording"], body)


class Drafts(unittest.TestCase):
    META = {"base_sha": "b", "start_sha": "s", "head_sha": "h"}
    INFO = {"old_path": "a", "lines": {4: (None, "")}, "removed": {9: ""}}

    def position(self, path, line, side=None):
        finding = {"file": path, "line": line, "side": side}
        return draft_notes.comment_position(self.META, self.INFO, finding)

    def test_same_text_in_two_files_is_two_comments(self):
        keys = {draft_notes.comment_key("x", self.position(path, 4)) for path in ("a", "b")}

        self.assertEqual(len(keys), 2)

    def test_removed_line_uses_only_the_old_line(self):
        position = self.position("a", 9, side="old")

        self.assertEqual(position["old_line"], 9)
        self.assertNotIn("new_line", position)

    def test_sync_marks_what_the_skill_drafted(self):
        drafted = [{"mr": 1, "file": "a", "line": 4, "old_line": None, "body": "x"}]
        notes = [{"author": {"id": 7}, "body": "x, edited"}, {"author": {"id": 8}, "body": "x"},
                 {"author": {"id": 7}, "body": "mine"}]

        flags = sync.written_by_skill(1, {"new_path": "a", "new_line": 4}, notes, 7, drafted)

        self.assertEqual(flags, [True, False, False])


if __name__ == "__main__":
    unittest.main()
