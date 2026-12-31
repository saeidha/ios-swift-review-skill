import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).resolve().parent.parent / "skill" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import collect  # noqa: E402
import common  # noqa: E402
import draft_notes  # noqa: E402
import moved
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
        (run / "meta.json").write_text(json.dumps({"repo": str(self.root), "base_sha": self.git("rev-parse", "HEAD~1").strip(), "head_sha": "h",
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

    def test_every_matching_companion_reaches_an_agent(self):
        built = self.build({"base.swift": "x\n"},
                           {"App/a.swift": "public struct Token { let accessToken: String }\n"})

        self.assertEqual(built["parts"][0]["companions"], ["swift-security-expert"])
        self.assertEqual(built["parts"][0]["style_companions"], ["swift-api-design-guidelines-skill"])

    def test_a_large_old_file_gets_an_outline_and_a_small_one_does_not(self):
        large = "final class A {\n    func one() {\n" + "        _ = 1\n" * 300 + "    }\n    private var two: Int {\n        2\n    }\n}\n"
        built = self.build({"App/large.swift": large, "App/small.swift": "let a = 1\n"},
                           {"App/large.swift": large + "let b = 2\n", "App/small.swift": "let a = 2\n"})

        layout = Path(built["parts"][0]["outline"]).read_text()

        self.assertIn("2-303: func one()", layout)
        self.assertIn("304-307: private var two: Int", layout)
        self.assertNotIn("small.swift", layout)

    def test_a_large_file_that_lost_code_is_outlined_for_a_part_that_does_not_hold_it(self):
        large = "func one() {}\n" + "// filler\n" * 400
        built = self.build({"Old/source.swift": large, "New/target.swift": "let a = 1\n"},
                           {"Old/source.swift": large.replace("// filler\n", "", 60), "New/target.swift": "let a = 2\n"},
                           only=["New/"])

        self.assertIn("## Old/source.swift (401 lines)", Path(built["parts"][0]["outline"]).read_text())

    def test_workflow_script_carries_the_plan(self):
        built = self.build({"base.swift": "x\n"}, {"App/a.swift": "let a = 1\n"}, deep=True)

        script = plan.workflow_script(built)

        self.assertNotIn(plan.ARGS_LINE, script)
        self.assertIn('"deep": true', script)

    def test_lite_reaches_the_workflow_script(self):
        built = self.build({"base.swift": "x\n"}, {"App/a.swift": "let a = 1\n"}, lite=True)

        self.assertIn('"lite": true', plan.workflow_script(built))

    def test_removed_lines_count_and_only_limits_the_paths(self):
        built = self.build({"App/a.swift": "one\ntwo\n", "Lib/b.swift": "one\n"},
                           {"App/a.swift": "one\n", "Lib/b.swift": "two\n"}, only=["App/"])

        self.assertEqual((built["parts"][0]["added"], built["parts"][0]["removed"]), (0, 1))
        self.assertEqual(built["not_reviewed"][0]["reason"], "outside --only")


class Moved(unittest.TestCase):

    UPDATE = """final class Client {
    func update(id: String, completion: @escaping () -> Void) {
        send("PATCH", "holds/\\(id)", completion: completion)
    }
}
"""

    def test_a_function_that_moved_and_changed_shows_the_differing_lines(self):
        pairs = moved.moved_changes({"Client.swift": self.UPDATE},
                                    {"Client.swift": "final class Client {\n}\n",
                                     "Client+Holds.swift": self.UPDATE.replace("PATCH", "PUT")})

        text = moved.report(pairs)

        self.assertIn("Client.swift:2 (base) -> Client+Holds.swift:2 (head)", text)
        self.assertIn('- send("PATCH"', text)
        self.assertIn('+ send("PUT"', text)

    def test_moved_as_it_was_or_edited_in_place_is_not_listed(self):
        as_it_was = moved.moved_changes({"A.swift": self.UPDATE}, {"A.swift": "\n", "B.swift": self.UPDATE})
        in_place = moved.moved_changes({"A.swift": self.UPDATE}, {"A.swift": self.UPDATE.replace("PATCH", "PUT")})

        self.assertEqual((as_it_was, in_place), ([], []))

    def test_a_body_that_moved_away_from_a_forwarding_function_is_found(self):
        old = "func send(_ path: String) {\n    check(path)\n    log(path)\n    start(path)\n    cache.clear()\n}\n"
        new = {"Client.swift": "func send(_ path: String) {\n    pipeline.send(path)\n}\n",
               "Pipeline.swift": "func send(_ path: String) {\n    check(path)\n    log(path)\n    start(path)\n}\n"}

        pairs = moved.moved_changes({"Client.swift": old}, new)

        self.assertEqual([other["path"] for _, other in pairs], ["Pipeline.swift"])
        self.assertIn("- cache.clear()", moved.report(pairs))

    def test_a_rewritten_function_is_still_found_by_its_long_unique_name(self):
        old = "func sendTravelReport() {\n    let a = header()\n    addSkin(a)\n    post(a)\n}\n"
        new = "func sendTravelReport() {\n    client.upload(\n        form,\n        to: url,\n        retry: false)\n}\n"

        pairs = moved.moved_changes({"Old.swift": old}, {"Old.swift": "\n", "New.swift": new})

        self.assertIn("- addSkin(a)", moved.report(pairs))

    def test_protocol_requirements_have_no_body(self):
        text = "protocol Store {\n    func save()\n}\nstruct File {\n    func save() {\n        write()\n    }\n}\n"

        self.assertEqual([f["line"] for f in moved.functions("a.swift", text)], [5])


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


class Hosts(Repo):

    def test_origin_picks_github_or_gitlab(self):
        self.git("remote", "add", "origin", "git@github.com:o/r.git")
        self.assertEqual((type(common.remote(self.root)), common.remote(self.root).project), (common.GitHub, "repos/o/r"))

        self.git("remote", "set-url", "origin", "https://git.example.com/group/sub/r.git")
        self.assertEqual((type(common.remote(self.root)), common.remote(self.root).project),
                         (common.GitLab, "projects/group%2Fsub%2Fr"))

    def test_github_thread_on_a_removed_line_has_only_the_old_line(self):
        node = {"diffSide": "LEFT", "path": "a", "line": 9, "isResolved": False,
                "comments": {"nodes": [{"author": None, "body": "x"}]}}

        thread = collect.github_thread(node)

        self.assertEqual((thread["line"], thread["old_line"], thread["notes"]), (None, 9, [{"by": None, "body": "x"}]))


class OtherBranch(Repo):

    def test_a_branch_that_is_not_checked_out_is_reviewed(self):
        self.commit({"a.swift": "one\n"})
        self.git("branch", "-M", "develop")
        self.git("checkout", "-qb", "feature")
        self.commit({"a.swift": "two\n"})
        self.git("checkout", "-q", "develop")
        self.git("remote", "add", "origin", str(self.root))
        (self.root / "dirty.swift").write_text("x\n")

        meta = collect.local_source(self.root, "develop", "feature")[0]

        self.assertEqual((meta["source_branch"], meta["head_sha"]), ("feature", self.git("rev-parse", "feature").strip()))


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

    def test_github_comment_takes_the_side_of_its_line(self):
        comments = [draft_notes.github_comment({"note": "x", "position": self.position("a", line, side)})
                    for line, side in ((4, None), (9, "old"))]

        self.assertEqual([(c["line"], c["side"]) for c in comments], [(4, "RIGHT"), (9, "LEFT")])

    def test_sync_marks_what_the_skill_drafted(self):
        drafted = [{"mr": 1, "file": "a", "line": 4, "old_line": None, "body": "x"}]
        notes = [{"author": {"id": 7}, "body": "x, edited"}, {"author": {"id": 8}, "body": "x"},
                 {"author": {"id": 7}, "body": "mine"}]

        flags = sync.written_by_skill(1, {"new_path": "a", "new_line": 4}, notes, 7, drafted)

        self.assertEqual(flags, [True, False, False])


if __name__ == "__main__":
    unittest.main()
