# iOS Swift Review: Agent Skill

Reviews an iOS / Swift merge request the way Saeid does and writes the comments in Saeid's voice, or reviews your own branch before it is merged. It is an Agent Skill for Claude Code and Antigravity (app, IDE, and the `agy` CLI).

Current version: **0.17.0** ([changelog](CHANGELOG.md))

Persian guide: [guide.fa.md](skill/references/guide.fa.md)

## Requirements

- `git`, `python3`
- [`glab`](https://gitlab.com/gitlab-org/cli), signed in to your GitLab host: `glab auth login --hostname <host>`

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

In the app's repository:

```text
/ios-swift-review !123
```

or say "review MR 123". For your own work, run it on the branch and say "review my branch before merge"; you get a findings list, and GitLab is not needed.

To understand a change, say "explain MR 123 with a diagram": you get an `archify` page in English with at least 10 parts explained.

Comments and findings are written in the language you ask in.

The review is shown to you first. Nothing is sent to GitLab unless you ask; then only draft notes are created, and you press Submit.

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

GitHub Actions builds the ZIP and attaches it to a new release. The ZIP can be uploaded to the Claude app, where the scripts cannot reach GitLab: paste a diff and ask for comments.
