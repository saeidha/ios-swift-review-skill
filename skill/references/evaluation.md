# Replaying an old review

Measures the skill against what Saeid really wrote.

1. `python3 "$SKILL_DIR/scripts/collect.py" <mr> --before <YYYY-MM-DD>` takes the MR version from before the first review comment and leaves the discussions out. Do not read the saved comments of this MR.
2. Run the review as usual, up to `findings.json`.
3. `python3 "$SKILL_DIR/scripts/compare.py" <run-folder>` pairs the findings with the saved comments by file and line. It needs `sync.py` to have run once.
4. Read the pairs: same meaning or not is a judgement, the script only finds neighbours.

| Measure | Target |
|---|---|
| serious issues found (rules 1 to 11 and 29) | 60% or more |
| findings the user accepts unchanged or lightly edited | 75% or more |
| claims the code disproves | none among blockers, under 5% overall |
| comments per review | 15 or fewer |

Count repeated nits once. A finding Saeid did not comment on is not automatically wrong: ask. The rules were written from past reviews, so only reviews of new MRs are a fair test.
