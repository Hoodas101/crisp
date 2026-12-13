#!/usr/bin/env python3
"""A5 自动化去AI味守卫（Claude Code PostToolUse Hook）
0 常驻 Token 消耗：仅在写入/编辑正文文档（.md/.txt/.docx）时毫秒级触发 L1 脚本检测，
超过风险阈值才提示，不阻塞代码开发；设 DE_AI_GUARD=off 可单次关闭。
"""
import json, os, subprocess, sys

if os.environ.get("DE_AI_GUARD", "on").lower() == "off":
    sys.exit(0)

PROSE_EXTS = {".md", ".txt", ".docx"}
SKIP_SEGMENTS = {
    "/.claude/", "/.cc-switch/", "/.aistack/", "/.codex/", "/.gemini/",
    "/node_modules/", "/.git/", "/skills/", "/references/", "/tests/",
    "/CLAUDE.md", "/AGENTS.md", "/GEMINI.md", "/README.md", "/CHANGELOG.md",
}

def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    tool_input = payload.get("tool_input") or {}
    fpath = tool_input.get("file_path") or tool_input.get("path") or ""
    if not fpath or not os.path.isfile(fpath):
        sys.exit(0)

    ext = os.path.splitext(fpath)[1].lower()
    if ext not in PROSE_EXTS:
        sys.exit(0)

    norm = fpath.replace("\\", "/")
    if any(seg in norm for seg in SKIP_SEGMENTS):
        sys.exit(0)

    # 跳过过短草稿（< 200 字节）
    if os.path.getsize(fpath) < 200:
        sys.exit(0)

    linter = os.path.expanduser("/Users/huanghoodas/.local/bin/de_ai_lint.py")
    try:
        proc = subprocess.run(
            ["python3", linter, fpath],
            capture_output=True, text=True, timeout=5
        )
        data = json.loads(proc.stdout)
    except Exception:
        sys.exit(0)

    risk = data.get("ai_risk_score", 0)
    if risk >= 35:
        a_cnt = len(data.get("tier_A_hits", []))
        b_cnt = len(data.get("tier_B_hits", []))
        fp = data.get("fingerprint", "")
        msg = (
            f"[de-ai-guard] {os.path.basename(fpath)} 检测到较明显 AI 味 "
            f"(risk={risk}/100, A级={a_cnt}, B级={b_cnt}, {fp})。"
            f"建议调用 清辞(crisp) 做最小改动清理并用 de_ai_lint.py --compare 复检。"
        )
        print(json.dumps({"systemMessage": msg}, ensure_ascii=False))

if __name__ == "__main__":
    main()
