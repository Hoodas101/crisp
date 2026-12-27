<p align="center">
  <img src="./assets/hero-banner.svg" alt="Crisp · 清辞 — Bilingual De-AI Writing Skill & Zero-Dependency Offline L1 Engine" width="100%" />
</p>

<p align="center">
  <a href="./README.md">简体中文</a> · <strong>English</strong> · <code>v0.3.0</code> · <code>25 Domains · 105 Articles</code> · <code>0.3ms Offline L1</code> · <code>11-Persona Verified</code> · <code>MIT</code>
</p>

<h3 align="center">Clarity first. Zero fabricated facts. Zero flattened voice. Only minimal edits where AI habits actually show.</h3>

<p align="center">
  Layered architecture (lean core + 25-domain writing DNA matrix + on-demand 105-article corpus) for <strong>Claude Code, Codex, Gemini, Cursor, and WorkBuddy</strong>.<br />
  Zero dependencies · Zero cloud calls · 19 reproducible local regression tests in milliseconds.
</p>

```bash
# Install and verify locally in 30 seconds (no API key, no pip install)
gh repo clone Hoodas101/crisp && cd crisp && bash install.sh && python3 tests/test_crisp.py -v
```

## What's New in `v0.3.0`

- **Clarity > De-AI**: Anti-pretension and anti-fake-authenticity guardrails, plus a zero-edit permit for already-clean prose.
- **Layered 25-Domain Architecture**: Distilled craft patterns across 25 bilingual domains (105 verified human articles) with on-demand loading.
- **Upgraded Offline L1 & Two-Sided Guard**: 8 venues (adding `speech`), 12 new ZH/EN domain rules, rule-specific inline suppressions (`<!-- crisp-disable-next-line rule_id -->`) with unknown-rule warnings, and an 8-region Markdown structure guard in `--compare`.
- **Engineering Hardening**: Standalone `scripts/check_upstreams.py`, automated version-consistency test, single-char perturbation invariance test, and 16 behavioral eval cases (`tests/eval_cases.md`).

## Why Crisp?

| Common Failure | Prompt-Only Skills | Single-Language Scripts | **Crisp `v0.3.0`** |
| :--- | :--- | :--- | :--- |
| **Silent fact or structure drift** | Turns `"might drop 30%"` into `"definitely drops 35%"` | No post-edit check | **Two-sided `--compare`**: guards signed numbers, limits, quotes & 8 Markdown regions |
| **False positives on real writing** | Chops fluent prose into fragments | Flags LaTeX, emoji headings & speech rhetoric | **8 `--venue` profiles + repeat thresholds + Tier-X whitelist**: 0 false positives across 11 personas |
| **Token & latency tax** | 3,000–8,000 tokens per turn | Breaks on bilingual or short text | **Layered on-demand design + stdlib Python script**, 0.3 ms/doc |
| **Hallucinating missing context** | Invents anecdotes and stats | No drafting mode | **`draft` mode**: zero fabrication, inserts `[TBD]` when facts are missing |

## Proof Over Promises

### 1. Stripping AI Clichés Without Flattening Meaning

| Before (Raw AI Draft · Risk `100/100`) | After Crisp (Minimal High-Leverage Edit) |
| :--- | :--- |
| In today's rapidly evolving digital landscape, leveraging generative AI is not just a tactical advantage—it is a pivotal paradigm shift. Let's delve into why this matters. Let that sink in. | Generative AI does more than speed up drafting; it changes how teams ship docs and posts. The real risk isn't adoption—it's publishing generic copy that readers tune out immediately. |

### 2. Catching Silent Drift (`--compare`)

When an edit turns `-3.2%` into `3.2%`, drops `up to`, alters a direct quote, or drops a table row/heading anchor, `crisp.py --compare` exits non-zero:

```json
{
  "version": "0.3.0",
  "fidelity_ok": false,
  "findings": [
    { "side": "dropped", "type": "numbers", "value": "-3.2%" },
    { "side": "added", "type": "numbers", "value": "3.2%" },
    { "side": "weakened_hedge", "type": "certainty", "value": "up to" }
  ]
}
```

## How Crisp Works

<p align="center">
  <img src="./assets/how-crisp-works.svg" alt="Crisp Pipeline: 0.3ms Scan, Venue & Domain Routing, Minimal Edit, Two-Sided --compare" width="100%" />
</p>

## Six Focused Modes

| Mode | Example Prompt | Output |
| :--- | :--- | :--- |
| **`direct` (Default)** | `"Run crisp on this draft"` | L1 scan → venue-aware minimal edit → `--compare` check → one final draft |
| **`draft`** | `"Draft from these notes"` | Fact-grounded drafting from raw notes; marks missing details `[TBD]` |
| **`audit`** | `"Audit only, don't rewrite"` | Line-numbered report without modifying your original text |
| **`revision`** | `"Run in revision mode"` | 4-tag changelog (`guessed` first) with selective byte-exact undo |
| **`plain`** | `"Strip the marketing hype"` | Removes empty superlatives while preserving concrete metrics |
| **`ste80`** | `"Rewrite for technical clarity"` | De-AI pass + active voice + split >35-word sentences + clear steps |

## 30-Second Install & CLI

```bash
gh repo clone Hoodas101/crisp && cd crisp

# Claude Code (default: ~/.claude/skills/crisp + ~/.local/bin/crisp.py)
bash install.sh

# Codex / Gemini CLI / other Agent Skills clients
bash install.sh --target ~/.codex/skills/crisp
bash install.sh --target ~/.gemini/skills/crisp
```

> **Using web chat?** Paste [`SKILL.md`](./SKILL.md) directly into custom instructions or your chat.

```bash
crisp.py --venue academic paper.md          # 8-venue scan (.md/.txt/.docx/.pptx/.html/stdin)
crisp.py --strict draft.md                  # Strict threshold (25 instead of 35)
crisp.py --compare original.md revised.md   # Two-sided semantic + Markdown structure check
crisp.py --list-rules                       # List all rule IDs (use with --select / --ignore)
python3 scripts/check_upstreams.py          # Standalone upstream update checker
```

<details>
<summary><strong>Optional: Claude Code Auto-Guard (Write / Edit / Bash)</strong></summary>

Add to `hooks.PostToolUse` in `~/.claude/settings.json`:

```json
{
  "matcher": "Write|Edit|Bash",
  "hooks": [
    {
      "type": "command",
      "command": "python3 ~/.local/bin/crisp.py --guard"
    }
  ]
}
```

Silent unless risk reaches 35+. Set `DE_AI_GUARD=off` to bypass once, or add `<!-- crisp-disable-next-line zh-hype -->` to exempt a specific rule on one line.

</details>

## Honest Boundaries & Acknowledgements

- **Not a "100% bypass every AI detector" switch**, and **zero fabricated facts**.
- Tracks 10 open-source de-AI projects (see [`references/upstream-sources.json`](./references/upstream-sources.json)): `lieflat-less-ai-tone` · `sepia` · `shuorenhua` · `human-writing` · `sloptrim` · `ste80-humanizer` · `cida` · `Humanizer-zh` · `blader/humanizer` · `attention-span`.

## License

MIT
