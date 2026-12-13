# Crisp (`v0.1.0`)

English | [简体中文](./README.md)

**Pinpoint the tells, make minimal edits, verify every fact — a bilingual (English / Chinese) de-AI writing Skill and 43ms offline L1 linter for Claude Code, Codex, and AI Agents.**

Most "humanizer" tools fall into one of two traps:
- **Prompt-only skills** burn 3,000+ context tokens and rewrite freely — often turning `30%` into `35%`, dropping inline code, or quietly upgrading `"might"` to `"definitely"`.
- **Script-only linters** either support a single language (English tools false-positive on normal Chinese quotation marks) or reject anything under 500 characters, making them useless for emails, short posts, and bilingual `.docx` files.

**Crisp (清辞)** splits the workflow into three layers: **L1 deterministic Python stdlib scan (~43 ms, 0 network calls, 0 tokens) → L2 minimal structural & syntactic edits → L1 `--compare` hard fact-fidelity check**. It does not rewrite your voice into something unrecognizable; it strips high-signal machine patterns while keeping your numbers, links, code, and tone intact.

## Why Install Crisp

- **Native English, Chinese & Mixed-Language Support**: Automatically detects `en`, `zh`, or `mixed` inside a single file and runs the corresponding rule sets across `.md`, `.txt`, `.docx`, `.pptx`, `.html`, and `stdin`.
- **Zero False Positives on Technical & Casual Writing**: Masks code blocks, inline code, YAML frontmatter, `10:30` timestamps, URLs, and quoted dialogue before scanning. Explicitly separates **Tier-X disproven rules** (logged for visibility, never penalized).
- **Model Fingerprint Triage (Tier F)**: Distinguishes Claude/Opus-leaning tells (heavy em-dashes, dense modifiers) from GPT-leaning tells (dense parallel lists, semicolons, zero questions) so edits target the actual pattern.
- **`--compare` Fact-Fidelity Guard**: Diffs numbers, percentages, inline code, URLs, and uncertainty hedges (`might` / `may` / `could` / `可能` / `尚未`) between original and revised drafts to catch LLM hallucinations before you publish.
- **Zero Passive Token Guard Hook**: Ships with `de_ai_guard.py` for Claude Code `PostToolUse` — runs in 69–78 ms only after prose edits, stays completely silent on clean drafts, and adds **0 passive tokens** to normal sessions.
- **Five Focused Modes**: `direct` (default single clean draft), `audit` (report only, no edits), `revision` (numbered four-tag changelog with byte-exact undo), `plain` (strip marketing hype while keeping verifiable claims), and `ste80` (technical clarity inspired by ASD-STE100).

## 10-Dimension Local Benchmark (`v0.1.0`)

Measured offline on Apple Silicon with Python 3 standard library only (no network, no LLM calls):

| Test Case | Result | Latency | Notes |
| :--- | :--- | :--- | :--- |
| D01 Heavy Chinese AI Prose | `100/100` (A=4, B=3) | 43.2 ms | Catches era clichés, summary fillers, buzzwords, antithesis |
| D02 Chinese GPT-Style Lists | `52/100` (B=1, C=1) | 44.3 ms | Flags dense enumeration + GPT fingerprint |
| D03 Chinese Claude-Style Prose | `85/100` (B=2, C=1) | 43.3 ms | Flags antithesis + Claude/Opus fingerprint |
| D04 Clean Technical Postmortem | **`0/100`** (X=1) | 44.4 ms | Contains `10:30`, quotes, tech logs — **0 false positives** |
| D05 Clean Casual Human Note | **`0/100`** | 44.2 ms | Natural three-item list & casual tone — **0 false positives** |
| D06 Chinese Marketing Hype | `100/100` (B=10) | 43.8 ms | Catches inflated launch/PR superlatives |
| D07 Heavy English AI Prose | `100/100` (A=6) | 39.1 ms | Catches `delve into`, `evolving landscape`, `Let that sink in` |
| D08 English Technical Passive | `100/100` (B=10, C=1) | 39.8 ms | Catches stacked hedges, 8 passive clauses, 2 sentences >35 words |
| D09 Bilingual `.docx` Document | `100/100` (`mixed`) | 45.2 ms | Extracts both languages, catches 5 Tier-A + 5 Tier-B tells |
| D10 Tampered Rewrite (`--compare`) | `fidelity_ok: false` | ~45 ms | Catches dropped `30`/`0.2`, fabricated `35`, and certainty drift |

- Average latency across D01–D09: **43.0 ms**
- `SKILL.md` footprint: **31 lines / 4.4 KB (~1,015 tokens)**; detailed references load on demand

## 30-Second Install & Quick Start

```bash
gh repo clone Hoodas101/crisp
cd crisp
bash install.sh
```

`install.sh` does two things:
1. Installs `de_ai_lint.py`, `de_ai_guard.py`, and `de-ai-upstream-sync` into `~/.local/bin/`.
2. Installs the Skill (`SKILL.md` + `references/`) into `~/.claude/skills/crisp` (pass `--target <dir>` for Codex or other agents).

### CLI Usage

```bash
# 1. Lint any file (.md, .txt, .docx, .pptx, .html) or stdin
de_ai_lint.py draft.md

# 2. Strict mode (lowers pass threshold from 35 to 25)
de_ai_lint.py --strict draft.md

# 3. Verify fact & certainty fidelity after rewriting
de_ai_lint.py --compare original.md revised.md
```

### Triggering in Claude Code / AI Agents

- `"Run crisp on this draft"` — default clean rewrite (`direct`)
- `"Use crisp to audit only, don't edit"` — graded report (`audit`)
- `"Use crisp in revision mode"` — four-tag undoable changelog (`revision`)
- `"Use crisp plain mode"` — strip hype, keep verifiable numbers (`plain`)
- `"Use crisp ste80 mode"` — technical clarity pass (`ste80`)

### Optional: Zero-Passive-Token `PostToolUse` Guard

Add to `hooks.PostToolUse` in `~/.claude/settings.json`:

```json
{
  "matcher": "Write|Edit",
  "hooks": [
    {
      "type": "command",
      "command": "python3 ~/.local/bin/de_ai_guard.py"
    }
  ]
}
```

## Honest Limitations

- **Not a "100% bypass every commercial AI detector" magic switch**: Crisp catches high-signal lexical, syntactic, structural, and fidelity issues. If a draft lacks real ideas or concrete specifics, polishing the surface will not turn it into good writing.
- **Never fabricates facts or anecdotes**: When an original draft lacks supporting material, Crisp stops and asks instead of inventing examples.
- **Early release (`v0.1.0`)**: Tuned for technical docs, blogs, essays, and business prose in English and Chinese. For literary fiction, classical Chinese, or formal legal/medical texts, pair with `audit` mode and manual review.

## Acknowledgements

Crisp synthesizes insights from 10 open-source de-AI writing projects (tracked in `references/upstream-sources.json`):
`lieflat-less-ai-tone`, `sepia`, `shuorenhua`, `human-writing`, `sloptrim`, `ste80-humanizer`, `cida`, `Humanizer-zh`, `blader/humanizer`, and `attention-span`.

## License

MIT
