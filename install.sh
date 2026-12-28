#!/usr/bin/env bash
# Installs or updates the ios-swift-review skill for Claude Code and Antigravity (app, IDE, and agy CLI),
# together with ios-swift-style and the companion skills.
#
#   Anywhere:    curl -fsSL https://raw.githubusercontent.com/saeidha/ios-swift-review-skill/main/install.sh | bash
#   In a clone:  ./install.sh
#
# Options: --no-companions  install only this skill and ios-swift-style.
# An existing real skill folder is moved to a backup, never deleted. A companion that is already there is kept.

set -euo pipefail

SKILL_NAME="ios-swift-review"
REPO_URL="${IOS_SWIFT_REVIEW_REPO:-https://github.com/saeidha/ios-swift-review-skill.git}"
DOWNLOAD_DIR="$HOME/.local/share/ios-swift-review-skill"
COMPANION_DIR="$HOME/.local/share/ios-swift-review-companions"
STYLE_INSTALL_URL="https://raw.githubusercontent.com/saeidha/ios-swift-style-skill/main/install.sh"
CLAUDE_SKILLS="$HOME/.claude/skills"
AGY_SKILLS="$HOME/.gemini/config/skills"

# skill name | GitHub repository | skill folder in it | Claude marketplace | Claude plugin
COMPANIONS="
swift-concurrency|AvdLee/Swift-Concurrency-Agent-Skill|skills/swift-concurrency|AvdLee/Swift-Concurrency-Agent-Skill|swift-concurrency@swift-concurrency-agent-skill
swift-testing-expert|AvdLee/Swift-Testing-Agent-Skill|swift-testing-expert|AvdLee/Swift-Testing-Agent-Skill|swift-testing-expert@swift-testing-agent-skill
swiftui-expert-skill|AvdLee/SwiftUI-Agent-Skill|skills/swiftui-expert-skill|AvdLee/SwiftUI-Agent-Skill|swiftui-expert@swiftui-expert-skill
uikit-expert|ivan-magda/uikit-expert-skill|plugin/skills/uikit-expert|ivan-magda/uikit-expert-skill|uikit-expert@uikit-expert-skill
swift-security-expert|ivan-magda/swift-security-skill|swift-security-expert|ivan-magda/swift-security-skill|swift-security-expert@swift-security-skill
swift-api-design-guidelines-skill|Erikote04/Swift-API-Design-Guidelines-Agent-Skill|swift-api-design-guidelines-skill|Erikote04/Swift-API-Design-Guidelines-Agent-Skill|swift-api-design-guidelines@swift-api-design-guidelines-skill
code-review|mattpocock/skills|skills/engineering/code-review|anthropics/claude-plugins-official|mattpocock-skills@claude-plugins-official
"

FAILED=""

warn() {
  echo "Warning: $1" >&2
  FAILED="$FAILED\n  - $1"
}

download_or_update() {
  command -v git >/dev/null 2>&1 || { echo "Error: git is required." >&2; exit 1; }
  if [ ! -d "$DOWNLOAD_DIR/.git" ]; then
    mkdir -p "$(dirname "$DOWNLOAD_DIR")"
    git clone --quiet "$REPO_URL" "$DOWNLOAD_DIR" </dev/null
    return
  fi
  if [ -n "$(git -C "$DOWNLOAD_DIR" status --porcelain)" ]; then
    echo "Error: $DOWNLOAD_DIR has local changes. Remove or save them, then run this again." >&2
    exit 1
  fi
  git -C "$DOWNLOAD_DIR" fetch --quiet origin main </dev/null
  git -C "$DOWNLOAD_DIR" checkout --quiet --detach FETCH_HEAD
}

link_skill() {
  local skill_dir="$1" target="$2" tool_dir backup
  mkdir -p "$(dirname "$target")"
  if [ -L "$target" ]; then
    rm "$target"
  elif [ -e "$target" ]; then
    tool_dir="$(basename "$(dirname "$(dirname "$target")")")"
    backup="$HOME/.ios-swift-review-backups/$(date +%Y%m%d-%H%M%S)-$$/${tool_dir#.}"
    mkdir -p "$backup"
    mv "$target" "$backup/"
    echo "Moved existing $target to $backup"
  fi
  ln -s "$skill_dir" "$target"
  echo "Linked $target -> $skill_dir"
}

install_style_skill() {
  if [ -f "$CLAUDE_SKILLS/ios-swift-style/SKILL.md" ] && [ -f "$AGY_SKILLS/ios-swift-style/SKILL.md" ]; then
    echo "ios-swift-style is already installed."
    return
  fi
  echo "Installing ios-swift-style..."
  curl -fsSL "$STYLE_INSTALL_URL" </dev/null | bash || warn "ios-swift-style was not installed; the review skill needs it"
}

install_claude_companion() {
  local name="$1" marketplace="$2" plugin="$3"
  command -v claude >/dev/null 2>&1 || return 0
  if claude plugin list </dev/null 2>/dev/null | grep -qF "$plugin"; then
    echo "Claude Code: $name is already installed."
    return
  fi
  claude plugin marketplace add "$marketplace" </dev/null >/dev/null 2>&1 || true
  if claude plugin install "$plugin" </dev/null >/dev/null 2>&1; then
    echo "Claude Code: installed $name ($plugin)."
  else
    warn "Claude Code: could not install $plugin. Run: claude plugin marketplace add $marketplace && claude plugin install $plugin"
  fi
}

install_agy_companion() {
  local name="$1" repo="$2" folder="$3" clone target
  clone="$COMPANION_DIR/${repo//\//__}"
  target="$AGY_SKILLS/$name"
  if [ -e "$target" ] && { [ ! -L "$target" ] || [[ "$(readlink "$target")" != "$COMPANION_DIR"/* ]]; }; then
    echo "Antigravity: $name is already there, kept as it is."
    return
  fi
  if [ -d "$clone/.git" ]; then
    git -C "$clone" pull --quiet --ff-only </dev/null || warn "could not update $repo"
  else
    mkdir -p "$COMPANION_DIR"
    git clone --quiet --depth 1 "https://github.com/$repo.git" "$clone" </dev/null || { warn "could not download $repo"; return 0; }
  fi
  if [ ! -f "$clone/$folder/SKILL.md" ]; then
    warn "$repo has no SKILL.md in $folder any more"
    return 0
  fi
  link_skill "$clone/$folder" "$target"
}

main() {
  local script_path="${BASH_SOURCE[0]:-}" repo_dir="" version companions=1 name repo folder marketplace plugin
  [ "${1:-}" = "--no-companions" ] && companions=0

  if [ -n "$script_path" ] && [ -f "$script_path" ]; then
    repo_dir="$(cd "$(dirname "$script_path")" && pwd)"
  fi
  if [ -z "$repo_dir" ] || [ ! -f "$repo_dir/skill/SKILL.md" ]; then
    download_or_update
    repo_dir="$DOWNLOAD_DIR"
  fi
  if [ ! -f "$repo_dir/skill/SKILL.md" ]; then
    echo "Error: $repo_dir/skill/SKILL.md not found. Nothing was linked." >&2
    exit 1
  fi

  link_skill "$repo_dir/skill" "$CLAUDE_SKILLS/$SKILL_NAME"
  link_skill "$repo_dir/skill" "$AGY_SKILLS/$SKILL_NAME"
  install_style_skill

  if [ "$companions" = 1 ]; then
    while IFS='|' read -r name repo folder marketplace plugin; do
      [ -n "$name" ] || continue
      install_claude_companion "$name" "$marketplace" "$plugin"
      install_agy_companion "$name" "$repo" "$folder"
    done <<< "$COMPANIONS"
  fi

  command -v python3 >/dev/null 2>&1 || warn "python3 is missing; the review scripts need it"
  command -v glab >/dev/null 2>&1 || warn "glab is missing; install it (brew install glab) and run: glab auth login --hostname <your GitLab host>"

  version="$(sed -n 's/^  version: "\(.*\)"$/\1/p' "$repo_dir/skill/SKILL.md")"
  echo "Installed $SKILL_NAME $version. Start a new session in Claude Code or Antigravity to use it."
  if [ -n "$FAILED" ]; then
    printf 'Not everything was installed:%b\n' "$FAILED" >&2
    exit 1
  fi
}

main "$@"
