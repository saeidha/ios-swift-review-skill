# Verifying a finding

Try to prove the claim wrong. Read the code at the MR's head, not the diff alone.

| Claim | Check before keeping it |
|---|---|
| "inject this" / "not injected" | read the whole `init` signature; it may already be injected |
| "unused" | search the repository: selectors, `#selector`, xibs, storyboards, protocol requirements, other targets |
| "we already have this" | open the existing one and compare behaviour, not only fields |
| leak / missing cleanup | read `deinit`, `prepareForReuse`, and `removeObserver(self)` |
| main thread not needed | find the thread of every caller, including notifications and network callbacks |
| this line is redundant | follow the second path that reaches this code |
| a suggested rewrite | compare what the old and new code do, step by step, not how they look |
| `static` is wrong | match it against rule 22; a private helper alone is not a finding |

Outcome:

- Evidence against it: drop it.
- No firm evidence either way: ask it as a question.
- Confirmed with a concrete scenario: keep it, with the location and the scenario in `why`.

A verifier that gets only the claim and the location answers: `confirmed`, `refuted`, or `unsure`, plus the lines that decide it.
