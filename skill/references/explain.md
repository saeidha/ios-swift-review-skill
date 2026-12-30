# Explain a change with a diagram

Uses the `archify` skill. The reader is the user: Persian, technical terms in English. Without `archify`, explain in text and say why there is no diagram.

1. Collect as in step 1 of [SKILL.md](../SKILL.md), unless the run folder exists. Read the change and the code around it.
2. Pick the diagram type by the question: `sequence` for a call flow, `lifecycle` for state changes, `workflow` for steps, `architecture` for how layers depend on each other.
3. Follow archify's own authoring steps. Put the candidate and the HTML in the run folder, not in the app's repository, and run archify from the run folder. The page holds private code names, so do not publish or upload it.
4. Give **at least 10 nodes** an `explanation`, each 2 to 4 Persian sentences: what it does, what this change altered, and what can break. If the change itself has fewer than 10 parts, add the callers and types it touches, and say which nodes did not change. Do not invent nodes to reach the count. (`sequence` has few participants: choose `workflow` when it cannot hold 10.)
5. Run `finalize`, then `python3 "$SKILL_DIR/scripts/rtl.py" <page.html>` and give the user the `.fa.html` file. A click on a node, then Explain, shows its text.

A diagram explains; it is not a review. A problem found while drawing goes through [verify.md](verify.md) like any finding.
