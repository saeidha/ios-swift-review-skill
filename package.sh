#!/usr/bin/env bash
# Builds ios-swift-review.zip for upload to the Claude app.
# Usage: ./package.sh [tag]
# With a tag such as v0.9.0, it fails unless SKILL.md, README.md, and CHANGELOG.md have that version.
# If a private deny list exists (one word per line, never committed), it fails when a tracked file contains one.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_NAME="ios-swift-review"
OUTPUT="$REPO_DIR/$SKILL_NAME.zip"
TAG="${1:-}"
VERSION="$(sed -n 's/^  version: "\(.*\)"$/\1/p' "$REPO_DIR/skill/SKILL.md")"
DENYLIST="${IOS_SWIFT_REVIEW_DENYLIST:-$HOME/.local/share/ios-swift-review-data/denylist.txt}"

if [ -f "$DENYLIST" ] && grep -rniF -f "$DENYLIST" "$REPO_DIR" --exclude-dir=.git --exclude='*.zip'; then
  echo "Error: the lines above contain a word from $DENYLIST. Remove it before publishing." >&2
  exit 1
fi

if [ -n "$TAG" ]; then
  if [ "$TAG" != "v$VERSION" ]; then
    echo "Error: tag $TAG does not match version $VERSION in skill/SKILL.md." >&2
    exit 1
  fi
  if ! grep -qF "Current version: **$VERSION**" "$REPO_DIR/README.md"; then
    echo "Error: README.md does not show version $VERSION." >&2
    exit 1
  fi
  if ! grep -qF "## $VERSION - " "$REPO_DIR/CHANGELOG.md"; then
    echo "Error: CHANGELOG.md has no entry for $VERSION." >&2
    exit 1
  fi
fi

STAGING_DIR="$(mktemp -d)"
trap 'rm -rf "$STAGING_DIR"' EXIT

cp -R "$REPO_DIR/skill" "$STAGING_DIR/$SKILL_NAME"
rm -f "$OUTPUT"
(cd "$STAGING_DIR" && zip -qrX "$OUTPUT" "$SKILL_NAME" -x '*.DS_Store' '*__pycache__*')

echo "Created $OUTPUT (version $VERSION)"
