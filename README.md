<p align="center">
  <img src="./assets/hero-banner.svg" alt="Crisp · 清辞 — 中英双语去 AI 味 Skill 与零依赖离线 L1 引擎" width="100%" />
</p>

<p align="center">
  <strong>简体中文</strong> · <a href="./README_EN.md">English</a> · <code>v0.3.0</code> · <code>25域 105篇语料</code> · <code>0.3ms 离线检测</code> · <code>11 角色 0 误杀</code> · <code>MIT</code>
</p>

<h3 align="center">清晰工整第一，不瞎编事实，不毁你的声音——只精准摘掉真正露馅的 AI 味。</h3>

<p align="center">
  采用「轻量主档 + 25 域写作基因矩阵 + 按需加载百篇语料」分层架构，原生支持 <strong>Claude Code / Codex / Gemini / Cursor / WorkBuddy</strong>。<br />
  0 外部依赖 · 0 联网上传 · 本地毫秒级复现全部 19 项回归测试。
</p>

```bash
# 30 秒安装并立刻在本地验证（无需 API Key、无需 pip install）
gh repo clone Hoodas101/crisp && cd crisp && bash install.sh && python3 tests/test_crisp.py -v
```

## v0.3.0 核心升级

- **清晰工整第一（Clarity > De-AI）**：加入反故弄玄虚、反“伪活人感”护栏与零改动许可（`clean` 原文不硬改）。
- **25 域 105 篇分层架构**：沉淀 25 大中英领域人类范文基因，主档瘦身提速，长语料按需加载。
- **L1 引擎与双向守卫升级**：新增 8 类文体（含 `speech`）、12 条中英领域规则、按规则 ID 精准豁免（拼错自动告警），以及 `--compare` Markdown 8 类骨架守卫。
- **工程化治理**：新增独立上游巡检脚本 `scripts/check_upstreams.py`、版本一致性测试、单字符扰动测试与 16 项行为评估用例（`tests/eval_cases.md`）。

## 为什么选清辞？

| 常见痛点 | 纯 Prompt 类 Skill | 传统脚本/单语工具 | **清辞 Crisp `v0.3.0`** |
| :--- | :--- | :--- | :--- |
| **悄悄篡改数据或结构** | 常把 `可能降 30%` 改成 `确定降 35%` | 不做改后校验 | **`--compare` 语义 + 结构双向硬拦截**：守住数字、上限词、引语与 Markdown 8 类骨架 |
| **误杀正常人话** | 乱拆自然对举与「一、二、三」标题 | 论文 LaTeX、小红书 Emoji、演讲排比全报红 | **8 类 `--venue` + 高频阈值 + X 级白名单**：11 类创作者 0 误杀 |
| **上下文冗长拖慢响应** | 塞入数千 Token 拖慢每轮对话 | 仅单语或拒检短文 | **分层按需加载 + 零依赖 Python 离线脚本**，单篇 0.3 ms |
| **原创缺料时硬编** | 替你虚构经历与数据 | 不支持起草 | **`draft` 模式严格零编造**：缺项标 `[待补：具体项]`，料少就写短 |

## 眼见为实

### 1. 去公文腔（只动高杠杆病灶）

| 改前（AI 原稿 · 风险分 `100/100`） | 清辞改后（保留原意，清晰自然） |
| :--- | :--- |
| 在数字化浪潮席卷全球的今天，AI 写作工具的本质并不是简单的效率替代，而是对内容生产力范式的深层赋能。值得注意的是，技术本身是一把双刃剑。总而言之，唯有守住人的温度，方能行稳致远。 | AI 写作工具省下来的不只是码字时间，它也在改变内容生产流程。用得越顺手，越容易写出千篇一律的套话——读者买单的，终究还是具体的事实和真实的判断。 |

### 2. 当场抓获改稿时的隐形篡改（`--compare`）

当改写把 `-3.2%` 改成 `3.2%`、删掉 `最多`、改了引语，或漏掉表格行/标题锚点时，`crisp.py --compare` 直接返回非零退出码并逐项定位：

```json
{
  "version": "0.3.0",
  "fidelity_ok": false,
  "findings": [
    { "side": "dropped", "type": "numbers", "value": "-3.2%" },
    { "side": "added", "type": "numbers", "value": "3.2%" },
    { "side": "weakened_hedge", "type": "certainty", "value": "最多" }
  ]
}
```

## 它是怎么工作的

<p align="center">
  <img src="./assets/how-crisp-works.svg" alt="清辞流水线：0.3ms 离线体检 → 文体与领域路由 → 最小改动 → 双向保真校验" width="100%" />
</p>

## 六种实用模式

| 模式 | 直接这样说 | 你会拿到什么 |
| :--- | :--- | :--- |
| **`direct`（默认）** | `用清辞改自然` / `去AI味` | 体检 → 最小改动 → 双向复检，直接交付唯一可发成稿 |
| **`draft`（按笔记起草）** | `按笔记帮我写个通知` | 只用给定事实写稿，缺项标 `[待补：具体项]`，绝不编经历 |
| **`audit`（只检不改）** | `只体检不改写` | 输出带行号的问题清单与改法，一字不动原稿 |
| **`revision`（可撤销修订）** | `出修订稿` / `彻底清理` | `【猜的】` 置顶的四标签清单，支持按编号逐字节撤销 |
| **`plain`（去宣传腔）** | `写平实` / `别吹` | 删空口号与纯夸饰，保留真实数字与物理机制 |
| **`ste80`（技术清晰）** | `按技术文档/STE80 重写` | 去 AI 味 + 主动语态 + 拆超长复句 + 步骤与说明分离 |

## 30 秒安装与常用命令

```bash
gh repo clone Hoodas101/crisp && cd crisp

# Claude Code（默认安装到 ~/.claude/skills/crisp 与 ~/.local/bin/crisp.py）
bash install.sh

# Codex / Gemini CLI / 其他客户端
bash install.sh --target ~/.codex/skills/crisp
bash install.sh --target ~/.gemini/skills/crisp
```

> **只用网页版 ChatGPT / Claude / Gemini？** 直接复制 [`SKILL.md`](./SKILL.md) 贴进自定义指令或对话开头即可。

```bash
crisp.py --venue academic paper.md          # 8 类文体体检（支持 .md/.txt/.docx/.pptx/.html/stdin）
crisp.py --strict draft.md                  # 严格模式（阈值从 35 收紧到 25）
crisp.py --compare original.md revised.md   # 语义 + Markdown 8 类骨架双向校验
crisp.py --list-rules                       # 查看全部内置规则 ID（配合 --select / --ignore）
python3 scripts/check_upstreams.py          # 独立检查 10 个上游仓库更新（不污染主离线引擎）
```

<details>
<summary><strong>可选：开启 Claude Code 自动守卫（支持 Write / Edit / Bash）</strong></summary>

在 `~/.claude/settings.json` 的 `hooks.PostToolUse` 中加入：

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

仅在写入正文且风险分 ≥ 35 时提示。设 `DE_AI_GUARD=off` 可单次关闭，正文中加 `<!-- crisp-disable-next-line zh-hype -->` 可按规则精准豁免单行。

</details>

## 诚实边界与上游致谢

- **不承诺「100% 绕过商业 AI 检测器」**，也**绝不替你编造事实与案例**。
- 持续追踪并吸收 10 个开源项目（同步基线见 [`references/upstream-sources.json`](./references/upstream-sources.json)）：`lieflat-less-ai-tone` · `sepia` · `shuorenhua` · `human-writing` · `sloptrim` · `ste80-humanizer` · `cida` · `Humanizer-zh` · `blader/humanizer` · `attention-span`。

## License

MIT
