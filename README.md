<p align="center">
  <img src="./assets/hero-banner.svg" alt="Crisp · 清辞 — 中英双语去 AI 味 Skill 与 43ms 离线体检引擎" width="100%" />
</p>

<p align="center">
  <strong>简体中文</strong> · <a href="./README_EN.md">English</a> · <code>v0.2.0</code> · <code>单文件 L1 (0.3ms)</code> · <code>10 角色 0 误杀</code> · <code>MIT</code>
</p>

---

## 为什么大多数「去 AI 味」工具越改越别扭？

你大概率踩过这两个坑：

1. **纯 Prompt 类 Skill：改完像换了个人，还顺手篡改你的数据**  
   动辄塞进 3,000+ Token 的规则表，模型临场发挥过头——把原文的 `可能下降 30%` 改成了 `确定下降 35%`，或者把好好的排查记录硬拧成「短句装深沉」。
2. **纯脚本类工具：挑食、偏科，还误杀正常人话**  
   英文工具一扫描中文就把正常的 `“双引号”` 当成异常；中文工具硬性规定 `<500` 字直接拒检——短邮件、群公告、双语 `.docx` 统统罢工。

**清辞（Crisp）** 的思路很直接：**把「找病灶」和「验事实」交给 43 毫秒的纯 Python 离线脚本（0 联网、0 Token），把「精准下刀」交给克制的 L2 结构破模。** 不把你的文章改得面目全非，只摘掉真正露馅的机器痕迹。

---

## 3 秒看懂：改前 vs 改后

### 场景 1｜把「AI 公文腔」拉回人话（中文）

| 改前（AI 原稿 · L1 风险分 `100/100`） | 清辞改后（保留原意，只动 3 处高杠杆病灶） |
| :--- | :--- |
| 在数字化浪潮席卷全球的今天，AI 写作工具的本质并不是简单的效率替代，而是对内容生产力范式的深层赋能。值得注意的是，技术本身是一把双刃剑。总而言之，唯有守住人的温度，方能行稳致远。 | AI 写作工具省下来的不只是码字时间，它也在改变内容生产流程。但用得越顺手，越容易产出千篇一律的套话——读者买单的，终究还是具体的事实和真实的判断。 |

### 场景 2｜双向拦截大模型改稿时的「隐形幻觉」（`--compare` 实测）

当模型把原文的 `-3.2%`、`最多覆盖 60%` 或直接引语偷偷篡改时，`crisp.py --compare` 会立刻双向亮红灯拦截：

```json
{
  "version": "0.2.0",
  "fidelity_ok": false,
  "findings": [
    { "side": "dropped", "type": "numbers", "value": "-3.2%" },
    { "side": "added", "type": "numbers", "value": "3.2%" },
    { "side": "weakened_hedge", "type": "certainty", "value": "最多" }
  ]
}
```

---

## 清辞是怎么工作的

<p align="center">
  <img src="./assets/how-crisp-works.svg" alt="清辞四步流水线：L1 体检 → 模型指纹分诊 → 最小改动 → --compare 保真校验" width="100%" />
</p>

- **双语 + 混排原生路由**：自动识别 `zh` / `en` / `mixed`，一份 `.docx` 里中英混排也能同时跑双语规则；同时支持 `.md` / `.txt` / `.pptx` / `.html` 与管道输入。
- **零误杀非正文保护**：自动屏蔽代码块、YAML、`10:30` 时间戳、URL 与引号内原话；明确隔离 **X 级已证伪伪规则**（孤立的「首先/其次」「这意味着」只展示、不扣分）。
- **模型指纹分诊（F 级）**：识别稿件偏 **Claude/Opus**（破折号与「的」字偏密）还是偏 **GPT**（分号/顿号连环罗列、少提问），对症下刀而非一刀切。
- **零被动 Token 的自动守卫**：附带 `de_ai_guard.py` 钩子，仅在 Agent 写入正文且风险超阈值时介入提醒（实测 69–78 ms），日常会话零常驻上下文消耗。

---

## 六种实用模式

| 模式 | 典型触发词 | 你会得到什么 |
| :--- | :--- | :--- |
| **`direct`（默认）** | `用清辞改自然` / `去AI味` | L1 体检 → 分文体最小改动 → 双向复检，直接交付唯一可发成稿 |
| **`draft`（按笔记起草）** | `按笔记写` / `散记成稿` | 仅用给定事实成稿，缺项标 `[待补：具体项]`，绝不替人编经历 |
| **`audit`（只检不改）** | `只体检不改写` | 输出带精准行号的 A/B/C/F/X 分级问题清单与改法，一字不动原稿 |
| **`revision`（可撤销修订）** | `出修订稿` / `彻底清理` | `【猜的】` 置顶的四标签编号清单，支持 `只留稳妥的` / 按编号撤销 |
| **`plain`（去宣传腔）** | `写平实` / `别吹` | 删空口号与纯程度夸饰，保留真实卖点数字与可核查承诺 |
| **`ste80`（技术清晰）** | `技术文档` / `STE80` | 去 AI 痕迹 + 拆超长复句、转主动语态、步骤与说明分离 |

---

## 10 维度实测成绩单（`v0.1.0`）

以下全部数据在本机离线实测（Apple Silicon，Python 3 标准库，无联网、无模型调参）：

| 测试维度 | `v0.1.0` 实测结果 | 耗时 | 实际抓到了什么 |
| :--- | :--- | :--- | :--- |
| **D01 中文重度 AI 腔** | `100/100` (A=4, B=3) | 43.2 ms | 时代背景、套话总结、双刃剑、欧化对举与黑话 |
| **D02 中文 GPT 风格** | `52/100` (B=1, C=1) | 44.3 ms | 顿号密集罗列 + GPT 模型指纹 |
| **D03 中文 Claude 风格** | `85/100` (B=2, C=1) | 43.3 ms | 欧化对举 + Claude/Opus 模型指纹 |
| **D04 中文技术排障真文** | **`0/100`** (X=1) | 44.4 ms | 含 `10:30`、引号、英文日志与「这意味着」，**0 误杀** |
| **D05 中文日常口语真文** | **`0/100`** | 44.2 ms | 正常三项清单与口语吐槽，**0 误杀** |
| **D06 中文商业宣传腔** | `100/100` (B=10) | 43.8 ms | 震撼发布、极致打磨、划时代、指数级增长等夸饰 |
| **D07 英文重度 AI 腔** | `100/100` (A=6) | 39.1 ms | `delve into`、`evolving landscape`、`Let that sink in` |
| **D08 英文技术被动/长句** | `100/100` (B=10, C=1) | 39.8 ms | 堆叠限定词、8 处被动语态、2 处 >35 词超长句 |
| **D09 `.docx` 双语混排** | `100/100` (`mixed`) | 45.2 ms | 同时抽取出中英正文，命中 5 项 A 级 + 5 项 B 级 |
| **D10 事实篡改对抗** | `fidelity_ok: false` | ~45 ms | 拦截漏数 `30`/`0.2`、编造数 `35` 及「可能→确定」偷换 |

- **9 项常规检测平均耗时**：**43.0 ms**
- **上下文成本**：`SKILL.md` 仅 **31 行 / 4.4 KB（~1,015 tokens）**，`references/` 按需加载

---

## 30 秒安装与上手

```bash
gh repo clone Hoodas101/crisp
cd crisp
bash install.sh
```

安装脚本会自动将统一单文件引擎 `crisp.py`（及旧命令向后兼容软链）装入 `~/.local/bin/`，并将 Skill 挂载到 `~/.claude/skills/crisp`（支持 `--target ~/.codex/skills/crisp` 指定其他 Agent 目录）。

```bash
# 按文体体检单篇文档（支持 general/academic/tech/social/fiction/news/copy）
crisp.py --venue academic paper.md

# 严格模式 / 按规则筛选
crisp.py --strict draft.md
crisp.py --list-rules

# 改稿后做双向事实、符号数、上限词、引语与确定度硬校验
crisp.py --compare original.md revised.md

# 一键追踪 10 大上游仓库更新
crisp.py --sync
```

<details>
<summary><strong>可选：开启 Claude Code PostToolUse 零被动 Token 自动守卫（支持 Write / Edit / Bash）</strong></summary>

在 `~/.claude/settings.json` 的 `hooks.PostToolUse` 中添加：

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

## 诚实边界（它不能做什么）

- **不是「100% 绕过所有商业 AI 检测器」的魔法按钮**：清辞解决的是高显著度的套话、句法、结构与事实保真问题；如果原稿本身空洞无物，只换表达壳子无法变成好内容。
- **绝不替你编造经历与数据**：遇到缺少真实素材的原创需求，清辞会停下来追问，而不是自行虚构案例。
- **当前为 `v0.1.0` 初始公开发布版**：重点覆盖技术文档、博客、公众号与商业文本；文学创作、古文或高度严谨的法律/医学文本建议搭配 `audit` 模式人工复核。

## 致谢与上游参考

清辞吸收并整理了开源社区 10 个优秀去 AI 味项目的核心思路（完整追踪清单见 `references/upstream-sources.json`）：  
`lieflat-less-ai-tone` · `sepia` · `shuorenhua` · `human-writing` · `sloptrim` · `ste80-humanizer` · `cida` · `Humanizer-zh` · `blader/humanizer` · `attention-span`

## License

MIT
