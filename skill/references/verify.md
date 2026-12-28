# Verifying a finding

Try to prove the claim wrong. Read the code at the MR's head, not the diff alone. A claim about old behaviour is checked at `base_sha` too.

| Claim | Check before keeping it |
|---|---|
| "inject this" / "not injected" | read the whole `init` signature; it may already be injected |
| "unused" | search the repository: selectors, `#selector`, xibs, storyboards, protocol requirements, other targets |
| "we already have this" | open the existing one and compare behaviour, not only fields |
| leak / missing cleanup | read `deinit`, `prepareForReuse`, and `removeObserver(self)` |
| main thread not needed | find the thread of every caller, including notifications and network callbacks |
| this line is redundant | follow the second path that reaches this code |
| a suggested rewrite | compare what the old and new code do, step by step, not how they look |
| slow / "built every time" | find the caller and how often it runs; a one-time path is not a finding, an unknown frequency is a question |
| a capture list is redundant / remove `[weak self]` | read both the outer and the inner closure; the outer list can be what stops the inner closure from capturing `self` strongly |
| `static` is wrong | match it against rule 22; a private helper alone is not a finding |

Outcome:

- Evidence against it: drop it.
- No firm evidence either way: ask it as a question.
- Confirmed with a concrete scenario: keep it, with the location and the scenario in `why`.

A verifier gets only the claim and the location, plus `base_sha` for a claim about old behaviour. It answers: `confirmed`, `refuted`, or `unsure`, plus the lines that decide it.
