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
import plan  # noqa: E402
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


class Plan(Repo):

    def build(self, before, after, **options):
        for name in (*before, *after):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        self.commit(before)
        self.commit(after)
        run = Path(self.folder.name) / "run"
        run.mkdir()
        (run / "diff.patch").write_text(self.last_diff())
        (run / "meta.json").write_text(json.dumps({"repo": str(self.root), "base_sha": "b", "head_sha": "h",
                                                   "local": True, "description": "change"}))
        (run / "candidates.json").write_text(json.dumps([{"file": "A/B/one.swift", "line": 1}]))
        return plan.build(run, style="style.md", **options)

    def test_tests_and_other_files_are_listed_as_not_reviewed(self):
        built = self.build({"base.swift": "x\n"},
                           {"App/a.swift": "let a = 1\n", "AppTests/b.swift": "let b = 1\n", "NOTES.md": "n\n"})

        self.assertEqual([p["files"] for p in built["parts"]], [["App/a.swift"]])
        self.assertEqual({(i["file"], i["reason"]) for i in built["not_reviewed"]},
                         {("AppTests/b.swift", "test file"), ("NOTES.md", "not a reviewed file type")})

    def test_folders_stay_together_and_a_large_change_is_split(self):
        files = {f"{folder}/{name}.swift": "let value = 1\n" * 5
                 for folder in ("A/B", "C/D") for name in ("one", "two")}
        built = self.build({"base.swift": "x\n"}, files, limit=12)

        self.assertEqual([p["files"] for p in built["parts"]],
                         [["A/B/one.swift", "A/B/two.swift"], ["C/D/one.swift", "C/D/two.swift"]])
        self.assertEqual(built["tier"], "small")
        self.assertEqual(json.loads(Path(built["parts"][0]["candidates"]).read_text())[0]["file"], "A/B/one.swift")
        self.assertIn("C/D/two.swift", Path(built["parts"][1]["patch"]).read_text())

    def test_workflow_script_carries_the_plan(self):
        built = self.build({"base.swift": "x\n"}, {"App/a.swift": "let a = 1\n"}, deep=True)

        script = plan.workflow_script(built)

        self.assertNotIn(plan.ARGS_LINE, script)
        self.assertIn('"deep": true', script)

    def test_removed_lines_count_and_only_limits_the_paths(self):
        built = self.build({"App/a.swift": "one\ntwo\n", "Lib/b.swift": "one\n"},
                           {"App/a.swift": "one\n", "Lib/b.swift": "two\n"}, only=["App/"])

        self.assertEqual((built["parts"][0]["added"], built["parts"][0]["removed"]), (0, 1))
        self.assertEqual(built["not_reviewed"][0]["reason"], "outside --only")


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
