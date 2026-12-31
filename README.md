# iOS Swift Review: Agent Skill

<div align="center">

[![Release](https://img.shields.io/github/v/release/saeidha/ios-swift-review-skill?color=257de0)](https://github.com/saeidha/ios-swift-review-skill/releases)
[![Stars](https://img.shields.io/github/stars/saeidha/ios-swift-review-skill?style=flat&color=f47230)](https://github.com/saeidha/ios-swift-review-skill/stargazers)
![Platform](https://img.shields.io/badge/platform-iOS-000000?logo=apple&logoColor=white)
![Swift](https://img.shields.io/badge/Swift-F05138?logo=swift&logoColor=white)
![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-D97757?logo=claude&logoColor=white)
![Antigravity](https://img.shields.io/badge/Antigravity-skill-4285F4?logo=google&logoColor=white)
![GitHub PR](https://img.shields.io/badge/GitHub-pull%20requests-181717?logo=github&logoColor=white)
![GitLab MR](https://img.shields.io/badge/GitLab-merge%20requests-FC6D26?logo=gitlab&logoColor=white)
[![License](https://img.shields.io/badge/license-MIT-2ea44f)](LICENSE)

</div>

Reviews an iOS / Swift pull request (GitHub) or merge request (GitLab) the way Saeid does and writes the comments in Saeid's voice, or reviews your own branch before it is merged. It is an Agent Skill for Claude Code and Antigravity (app, IDE, and the `agy` CLI).

Current version: **0.19.0** ([changelog](CHANGELOG.md))

Persian guide: [guide.fa.md](skill/references/guide.fa.md)

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/flow-dark.svg">
  <img alt="Review steps: scripts collect and split the diff, a behaviour finder and a cleanup finder run with their companion skills, claims are verified blind, comments are written, you pick, and draft comments are created on GitHub or GitLab only if you ask." src="assets/flow-light.svg" width="840">
</picture>

With a Workflow tool the finders and verifiers run as parallel agents; without one, the same steps run one after another. `default` and `--deep` differ in the models used.

## Benchmark

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/benchmark-dark.svg">
  <img alt="Benchmark chart: default mode against deep mode. The numbers are in the table below." src="assets/benchmark-light.svg" width="840">
</picture>

| | default | deep |
|---|---|---|
| Behaviour finder | Sonnet 5.6 | Opus 5.6 |
| Cleanup finder | Haiku 5.5 | Sonnet 5.6 |
| Verifier | Sonnet 5.6 | Sonnet 5.6 |
| Agents | 18 | 18 |
| Workflow time | 7m 44s | 5m 37s |
| Tokens | 2.45M | 2.41M |
| Estimated cost | $7.55 | $13.35 |
| Cost per confirmed bug | $0.31 | $0.43 |
| Confirmed bugs found (of 52 known) | 24 (46%) | 31 (60%) |
| High impact (of 10) | 7 | 9 |
| Reported findings that were confirmed bugs | 23 of 25 | 31 of 33 |

How to read this:

- One private iOS branch (117 files, +9497 / -4029), v0.16.0, one run per mode.
- "52 known" is every bug confirmed by any run, including runs not shown here. It is not every bug in the diff.
- Judges were models from the same family as the finders. Nothing was built or run.
- One question in the skill was written after a bug missed on this same branch, so these numbers may be optimistic for other diffs.
- Time is the parallel review workflow only. Cost is estimated from token use at list prices, without judging.
- The code is private, so this result cannot be reproduced.

## Requirements

### <img src="https://cdn.simpleicons.org/git/F05032" width="18" height="18" alt=""> Always

| | Tool | Check |
|---|---|---|
| <img src="https://cdn.simpleicons.org/git/F05032" width="16" height="16" alt=""> | [`git`](https://git-scm.com) | `git --version` |
| <img src="https://cdn.simpleicons.org/python/3776AB" width="16" height="16" alt=""> | [`python3`](https://www.python.org) | `python3 --version` |

### <img src="https://cdn.simpleicons.org/github/8B949E" width="18" height="18" alt=""> GitHub pull requests

[`gh`](https://cli.github.com), signed in:

```bash
gh auth login
```

### <img src="https://cdn.simpleicons.org/gitlab/FC6D26" width="18" height="18" alt=""> GitLab merge requests

[`glab`](https://gitlab.com/gitlab-org/cli), signed in to your GitLab host:

```bash
glab auth login --hostname <host>
```

Reviewing your own branch needs neither `gh` nor `glab`.

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/saeidha/ios-swift-review-skill/main/install.sh | bash
```

Run it again to update. From a clone, `./install.sh` links the clone, so keep it. `--no-companions` skips the companion skills.

| Tool | Location |
|---|---|
| Claude Code | `~/.claude/skills/ios-swift-review` |
| Antigravity app, IDE, and `agy` | `~/.gemini/config/skills/ios-swift-review` |

The script also installs:

| Skill | By | Used for | Claude Code plugin |
|---|---|---|---|
| [ios-swift-style](https://github.com/saeidha/ios-swift-style-skill) | saeidha | code style, always read | (skill, not a plugin) |
| [swift-concurrency](https://github.com/AvdLee/Swift-Concurrency-Agent-Skill) | AvdLee | threads, tasks, actors | `swift-concurrency@swift-concurrency-agent-skill` |
| [swift-testing-expert](https://github.com/AvdLee/Swift-Testing-Agent-Skill) | AvdLee | test files | `swift-testing-expert@swift-testing-agent-skill` |
| [swiftui-expert](https://github.com/AvdLee/SwiftUI-Agent-Skill) | AvdLee | SwiftUI files | `swiftui-expert@swiftui-expert-skill` |
| [uikit-expert](https://github.com/ivan-magda/uikit-expert-skill) | ivan-magda | UIKit lifecycle, cells, layout | `uikit-expert@uikit-expert-skill` |
| [swift-security-expert](https://github.com/ivan-magda/swift-security-skill) | ivan-magda | keys, Keychain | `swift-security-expert@swift-security-skill` |
| [swift-api-design-guidelines](https://github.com/Erikote04/Swift-API-Design-Guidelines-Agent-Skill) | Erikote04 | names and signatures | `swift-api-design-guidelines@swift-api-design-guidelines-skill` |
| [archify](https://github.com/tt-a1i/archify) | tt-a1i | diagram with explanations, when asked (needs Node 18+) | (skill, not a plugin) |
| [graphify](https://github.com/Graphify-Labs/graphify) | Graphify-Labs | code graph, if the repository has one (needs `uv` or `pipx`) | (skill, not a plugin) |
| [code-review](https://github.com/mattpocock/skills) | mattpocock | optional second pass | `mattpocock-skills@claude-plugins-official` |

The companion skills are other people's projects and follow their default branch.

## Use

Run these in the app's repository. The host is read from `origin`.

### <img src="https://cdn.simpleicons.org/github/8B949E" width="18" height="18" alt=""> GitHub pull request

```text
/ios-swift-review #12
```

or say "review PR 12". Draft comments become one pending review, and you press Submit review.

### <img src="https://cdn.simpleicons.org/gitlab/FC6D26" width="18" height="18" alt=""> GitLab merge request

```text
/ios-swift-review !123
```

or say "review MR 123". Draft comments become draft notes, and you press Submit.

### <img src="https://cdn.simpleicons.org/swift/F05138" width="18" height="18" alt=""> Your own branch

Say "review my branch before merge". You get a findings list; nothing is read from or sent to GitHub or GitLab.

### Good to know

- To understand a change, say "explain PR 12 with a diagram": you get an `archify` page in English with at least 10 parts explained.
- Comments and findings are written in the language you ask in.
- The review is shown to you first. Nothing is sent unless you ask.
- Replaying an old review and learning from your past comments work with GitLab only.

## Private data

Comments, run folders, and your accept / reject decisions are kept in `~/.local/share/ios-swift-review-data/`, outside this repository. Do not commit them: they hold other people's code and names.

## Change the rules

1. Edit the files in `skill/references/`.
2. Update `version` in `skill/SKILL.md` and in this README, and add an entry to `CHANGELOG.md`.
3. Run `python3 -m unittest discover tests` and `./package.sh`. The second one fails if a word from your private deny list is in the repository.
4. Commit, push, then push a tag with the same version:

   ```bash
   git tag v0.9.0
   git push origin v0.9.0
   ```

GitHub Actions builds the ZIP and attaches it to a new release. The ZIP can be uploaded to the Claude app, where the scripts cannot reach GitHub or GitLab: paste a diff and ask for comments.

## License

[MIT](LICENSE). The companion skills have their own licenses.
