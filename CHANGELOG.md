# Changelog

## 0.21.0 - 2026-12-31

- `--head <branch>` reviews a branch that is not checked out, against `--base`.

## 0.20.0 - 2026-12-31

- `--lite` reviews with fewer tokens: one Sonnet finder for each part, a Haiku verifier, no companion skills. It finds fewer bugs.

## 0.19.0 - 2026-12-31

- GitHub pull requests can be reviewed like merge requests ("review PR 12"). Draft comments become one pending review. Replay and learning from old comments stay GitLab only.

## 0.18.0 - 2026-12-31

- `SKILL.md` names an author, tags, and the tools it works with (Claude Code and Antigravity).

## 0.17.0 - 2026-12-31

- Comments and findings are written in the language of the request, in the same voice. Persian is no longer forced.
- `archify` diagrams are in English; `rtl.py` is removed.
- `skills.fa.md` is removed; `guide.fa.md` is the only Persian file.

## 0.16.0 - 2026-12-31

- The behaviour finder asks what happens to a request in flight when the user or mode changes (logout, expiry, account switch, a private mode).
- `blocker`, `normal` and `optional` are now defined, and the verifier sets the severity of what it confirms.
- A review with several agents lists what breaks nothing at run time in `maintainability`, apart from `findings`.

## 0.15.0 - 2026-12-30

- A change can be explained with an `archify` diagram, with at least 10 parts explained in Persian. `rtl.py` writes a right-to-left copy of the page.
- A `graphify` graph, when the repository has one, helps find callers and dependencies.
- `install.sh` also installs `archify` and `graphify`.

## 0.14.0 - 2026-12-29

- In a review with several agents, a problem with a concrete failure scenario is now always a finding. Before, many real bugs stayed in the notes, where nothing checks them.
- Findings that the target branch already has are marked `preexisting` and listed apart.
- Security and testing skills can raise findings, when there is a concrete failure or an exposed secret.

## 0.13.0 - 2026-12-29

- A review with several agents now opens the security, testing and API design companion skills; 0.12.0 never did.
- Functions that moved to another file and changed on the way are listed with the lines that differ, found by a script (`moved.py`).
- The behaviour finder reads ranges of large old files, using an outline of them, instead of printing them whole.
- A harder eval fixture: concurrency bugs, and behaviour lost while code moved out of a large file.

## 0.12.0 - 2026-12-29

- A review can run with several agents: `plan.py` splits the diff without using a model, and `review_workflow.js` finds in parallel, then verifies each claim blind.
- Style nits (rules 20 to 27) are grouped by rule, and test files are left out unless asked for.
- Behaviour that differs on purpose is listed instead of silently dropped.
- `--deep` switches both passes to stronger models.
- `mechanical.py` finds unused names in seconds on a large change; before, it did not finish in minutes.
- `tests/eval/` builds invented code with planted problems, to measure the skill after a change.

## 0.11.0 - 2026-12-28

- Pass 1 traces what deleted or replaced code did to the new code.
- Rule 29: repeated work must be worth repeating.
- The check of a finding reads both closures before a capture list is called redundant.

## 0.10.1 - 2026-12-28

- Files with a space or non-ASCII name are no longer skipped; deleted files and removed lines can be commented on.
- `voice_lint.py` no longer rejects ordinary words for number, direction, and return.
- `mechanical.py` finds more force unwraps, closure and type braces without a blank line, block and trailing comments, and checks every new name.
- The same draft text in two files is drafted twice, not once; `sync.py` marks comments that the skill drafted.

## 0.10.0 - 2026-12-28

- Reviews your own branch before merge: `collect.py --local`, a findings list, no GitLab needed.
- Sample comments are invented; real ones are read from the private data folder.

## 0.9.0 - 2026-12-28

- First release: two-pass merge request review with a separate check of each finding.
- 28 review rules and a voice guide with invented samples.
- Scripts to collect an MR, list mechanical candidates, check the wording, create GitLab draft notes, sync comments, and replay old reviews.
- Installs ios-swift-style and the companion skills for Claude Code and Antigravity.
