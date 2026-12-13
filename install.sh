#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
SKILL_TARGET="${HOME}/.claude/skills/crisp"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      SKILL_TARGET="$2"
      shift 2
      ;;
    --bin-dir)
      BIN_DIR="$2"
      shift 2
      ;;
    -h|--help)
      echo "Usage: bash install.sh [--target <skill_dir>] [--bin-dir <bin_dir>]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

mkdir -p "$BIN_DIR" "$SKILL_TARGET/references"

install -m 755 "$REPO_DIR/scripts/de_ai_lint.py" "$BIN_DIR/de_ai_lint.py"
install -m 755 "$REPO_DIR/scripts/de_ai_guard.py" "$BIN_DIR/de_ai_guard.py"
install -m 755 "$REPO_DIR/scripts/de-ai-upstream-sync" "$BIN_DIR/de-ai-upstream-sync"

cp "$REPO_DIR/SKILL.md" "$SKILL_TARGET/SKILL.md"
cp "$REPO_DIR/references/patterns-and-venues.md" "$SKILL_TARGET/references/"
cp "$REPO_DIR/references/upstream-sources.json" "$SKILL_TARGET/references/"

echo "Installed crisp v0.1.0:"
echo "  Scripts -> $BIN_DIR/{de_ai_lint.py, de_ai_guard.py, de-ai-upstream-sync}"
echo "  Skill   -> $SKILL_TARGET"
echo ""
echo "Verify: python3 $BIN_DIR/de_ai_lint.py --version"
