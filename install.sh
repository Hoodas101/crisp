#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
SKILL_TARGET="${HOME}/.claude/skills/crisp"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) SKILL_TARGET="$2"; shift 2 ;;
    --bin-dir) BIN_DIR="$2"; shift 2 ;;
    -h|--help) echo "Usage: bash install.sh [--target <skill_dir>] [--bin-dir <bin_dir>]"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done

mkdir -p "$BIN_DIR" "$SKILL_TARGET/references"
install -m 755 "$REPO_DIR/scripts/crisp.py" "$BIN_DIR/crisp.py"

# 向后兼容垫片（保留旧命令零破坏迁移）
ln -sf "$BIN_DIR/crisp.py" "$BIN_DIR/de_ai_lint.py"
printf '#!/usr/bin/env bash\nexec python3 "%s/crisp.py" --guard "$@"\n' "$BIN_DIR" > "$BIN_DIR/de_ai_guard.py"
printf '#!/usr/bin/env bash\nexec python3 "%s/crisp.py" --sync "$@"\n' "$BIN_DIR" > "$BIN_DIR/de-ai-upstream-sync"
chmod 755 "$BIN_DIR/de_ai_guard.py" "$BIN_DIR/de-ai-upstream-sync"

cp "$REPO_DIR/SKILL.md" "$SKILL_TARGET/SKILL.md"
cp "$REPO_DIR/references/patterns-and-venues.md" "$SKILL_TARGET/references/"
cp "$REPO_DIR/references/upstream-sources.json" "$SKILL_TARGET/references/"

echo "Installed crisp v0.2.0 -> $BIN_DIR/crisp.py & $SKILL_TARGET"
python3 "$BIN_DIR/crisp.py" --version
