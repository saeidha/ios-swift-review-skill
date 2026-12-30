# Companion skills

Open one only when the diff touches its subject. `collect.py` prints the ones that match. If one is not installed, say so in the notes and go on.

| Skill | Open when the diff has | Use it for |
|---|---|---|
| `swift-concurrency` | `Task`, `await`, `actor`, `@MainActor`, `Sendable`, `DispatchQueue` | rules 6, 9, 10 |
| `uikit-expert` | `UIView`, `UIViewController`, cells, constraints | rules 4, 7, 11 |
| `swiftui-expert-skill` | `import SwiftUI` | SwiftUI files only |
| `swift-testing-expert` | `import Testing`, `@Test`, `#expect` | test files; findings go to the notes |
| `swift-security-expert` | Keychain, tokens, keys, CryptoKit, biometrics | a concrete failure or an exposed secret is a finding; general advice goes to the notes |
| `swift-api-design-guidelines-skill` | new public or shared types, protocols, function signatures | rules 22 and 23 |
| `graphify` | `graphify-out/graph.json` exists | finding callers and dependencies; its answers are leads, not evidence |
| `archify` | the user asks for a diagram or an explanation | [explain.md](explain.md) |
| `code-review` (mattpocock) | only when the user asks for a second pass («پاس دوم») | a general pass to compare against |

With a Skill tool, open the skill by name (a plugin skill may appear as `plugin:skill`). Without one, read `~/.gemini/config/skills/<name>/SKILL.md`.

A companion's advice becomes a comment only if it passes [verify.md](verify.md), has a concrete effect on this code, and can be written in the voice. Its severity labels, report format, and tone are not used. Do not ask for a migration (to `actor`, Swift 6, SwiftUI) that the MR is not about.
