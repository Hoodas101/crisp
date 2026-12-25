<p align="center">
  <img src="./assets/hero-banner.svg" alt="Crisp · 清辞 — Bilingual De-AI Writing Skill & 43ms Offline L1 Linter" width="100%" />
</p>

<p align="center">
  <a href="./README.md">简体中文</a> · <strong>English</strong> · <code>v0.2.0</code> · <code>Single-File L1 (0.3ms)</code> · <code>10-Persona Verified</code> · <code>MIT</code>
</p>

---

## Why Most "Humanizer" Tools Make Drafts Worse

If you have tried de-AI writing tools before, you probably hit one of these two walls:

1. **Prompt-only skills burn 3,000+ tokens and silently rewrite your facts**  
   Give an LLM a giant style rubric and it gets creative — turning `"might drop 30%"` into `"definitely drops 35%"`, dropping inline code, or forcing choppy one-line paragraphs everywhere.
2. **Script-only linters break on real-world workflows**  
   English linters flag normal Chinese quotation marks as errors; Chinese linters refuse to run on anything under 500 characters — useless for short posts, emails, or bilingual `.docx` files.

**Crisp (清辞)** splits the job cleanly: **a 43ms Python stdlib scanner (0 network, 0 tokens) finds the tells and verifies facts, while a lightweight L2 Skill makes only the minimum edits needed.** Your voice, numbers, code, and nuance stay untouched.

---

## See It in 3 Seconds: Before vs. After

### 1. Stripping AI Slop Without Losing Meaning

| Before (Raw AI Draft · L1 Risk `100/100`) | After Crisp (Minimal, High-Leverage Edit) |
| :--- | :--- |
| In today's rapidly evolving digital landscape, leveraging generative AI is not just a tactical advantage—it is a pivotal paradigm shift. Let's delve into why this matters. Let that sink in. | Generative AI does more than speed up drafting; it changes how teams ship docs and posts. The real risk isn't adoption—it's publishing generic copy that readers tune out immediately. |

### 2. Two-Sided Hallucination & Certainty Guard (`--compare`)

When a rewrite drops a minus sign (`-3.2%` → `3.2%`), drops a limit (`up to 60%` → `60%`), or alters a direct quote, `crisp.py --compare` catches both sides immediately:

```json
{
  "version": "0.2.0",
  "fidelity_ok": false,
  "findings": [
    { "side": "dropped", "type": "numbers", "value": "-3.2%" },
    { "side": "added", "type": "numbers", "value": "3.2%" },
    { "side": "weakened_hedge", "type": "certainty", "value": "up to" }
  ]
}
```

---

## How Crisp Works

<p align="center">
  <img src="./assets/how-crisp-works.svg" alt="Crisp 4-Step Pipeline: L1 Scan, Fingerprint Triage, Minimal Edit, --compare Fact Check" width="100%" />
</p>

- **Native English, Chinese & Mixed Routing**: Automatically detects `en`, `zh`, or `mixed` inside a single file (including bilingual `.docx`, `.pptx`, `.md`, `.txt`, `.html`, and `stdin`).
- **Zero False Positives on Real Prose**: Masks code blocks, inline code, YAML, `10:30` timestamps, URLs, and quoted speech. Isolates **Tier-X disproven rules** (logged for visibility, never penalized).
- **Model Fingerprint Triage (Tier F)**: Distinguishes **Claude/Opus** tells (dense em-dashes and modifiers) from **GPT** tells (parallel list chains, semicolons, zero questions) so edits fix the actual pattern.
- **Zero-Passive-Token Guard Hook**: Optional `de_ai_guard.py` for Claude Code `PostToolUse` runs in 69–78 ms only after prose edits, stays completely silent on clean files, and injects **0 passive tokens** into normal sessions.

---

## Six Focused Modes

| Mode | Example Trigger | Output |
| :--- | :--- | :--- |
| **`direct` (Default)** | `"Run crisp on this draft"` | L1 scan → venue-aware minimal edit → two-sided `--compare` → one final draft |
| **`draft`** | `"Draft from these notes"` | Fact-grounded drafting from raw notes; marks missing info `[TBD]` without inventing |
| **`audit`** | `"Use crisp to audit only"` | Line-numbered A/B/C/F/X report without touching your text |
| **`revision`** | `"Use crisp in revision mode"` | 4-tag changelog (`guessed` sorted first) with selective byte-exact undo |
| **`plain`** | `"Use crisp plain mode"` | Strips launch/PR hype while preserving verifiable numbers and claims |
| **`ste80`** | `"Use crisp ste80 mode"` | De-AI pass + technical clarity (active voice, split >35-word sentences, clear steps) |

---

## 10-Dimension Local Benchmark (`v0.1.0`)

All numbers measured offline on Apple Silicon using Python 3 standard library only:

| Test Case | `v0.1.0` Result | Latency | What It Caught |
| :--- | :--- | :--- | :--- |
| **D01 Heavy Chinese AI Prose** | `100/100` (A=4, B=3) | 43.2 ms | Era clichés, summary fillers, buzzwords, antithesis |
| **D02 Chinese GPT-Style Lists** | `52/100` (B=1, C=1) | 44.3 ms | Dense enumeration + GPT fingerprint |
| **D03 Chinese Claude-Style Prose** | `85/100` (B=2, C=1) | 43.3 ms | Antithesis + Claude/Opus fingerprint |
| **D04 Clean Tech Postmortem** | **`0/100`** (X=1) | 44.4 ms | Contains `10:30`, quotes, logs — **0 false positives** |
| **D05 Clean Casual Human Note** | **`0/100`** | 44.2 ms | Natural 3-item list & casual tone — **0 false positives** |
| **D06 Chinese Marketing Hype** | `100/100` (B=10) | 43.8 ms | Inflated launch/PR superlatives |
| **D07 Heavy English AI Prose** | `100/100` (A=6) | 39.1 ms | `delve into`, `evolving landscape`, `Let that sink in` |
| **D08 English Tech Passive** | `100/100` (B=10, C=1) | 39.8 ms | Stacked hedges, 8 passive clauses, 2 sentences >35 words |
| **D09 Bilingual `.docx` Doc** | `100/100` (`mixed`) | 45.2 ms | Extracts both languages, catches 5 Tier-A + 5 Tier-B tells |
| **D10 Tampered Rewrite (`--compare`)** | `fidelity_ok: false` | ~45 ms | Catches dropped `30`/`0.2`, fabricated `35`, certainty drift |

- **Average latency (D01–D09)**: **43.0 ms**
- **Skill footprint**: `SKILL.md` is **31 lines / 4.4 KB (~1,015 tokens)**; detailed references load on demand

---

## 30-Second Install & Quick Start

```bash
gh repo clone Hoodas101/crisp
cd crisp
bash install.sh
```

`install.sh` installs the unified `crisp.py` engine (plus backward-compatible symlinks) into `~/.local/bin/` and mounts the Skill to `~/.claude/skills/crisp` (use `--target <dir>` for Codex or other agents).

```bash
# Scan any file with venue awareness (general/academic/tech/social/fiction/news/copy)
crisp.py --venue academic paper.md

# Strict mode / list rules
crisp.py --strict draft.md
crisp.py --list-rules

# Two-sided fact, quote, code, URL, and certainty check
crisp.py --compare original.md revised.md

# Check all 10 upstream repositories for updates
crisp.py --sync
```

<details>
<summary><strong>Optional: Enable Claude Code Zero-Passive-Token PostToolUse Guard (Write / Edit / Bash)</strong></summary>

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

</details>

---

## Honest Limitations

- **Not a "100% bypass every commercial AI detector" magic switch**: Crisp catches high-signal lexical, syntactic, structural, and fidelity issues. If a draft lacks substance or real specifics, polishing the surface will not turn it into good writing.
- **Never fabricates facts or anecdotes**: If an original request lacks supporting material, Crisp stops and asks instead of inventing examples.
- **Early public release (`v0.1.0`)**: Tuned for technical docs, blogs, essays, and business prose in English and Chinese. For literary fiction, classical Chinese, or formal legal/medical texts, pair with `audit` mode and manual review.

## Acknowledgements

Crisp synthesizes insights from 10 open-source de-AI writing projects (tracked in `references/upstream-sources.json`):  
`lieflat-less-ai-tone` · `sepia` · `shuorenhua` · `human-writing` · `sloptrim` · `ste80-humanizer` · `cida` · `Humanizer-zh` · `blader/humanizer` · `attention-span`

## License

MIT
