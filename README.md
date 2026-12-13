# 清辞 Crisp (`v0.1.0`)

简体中文 | [English](./README_EN.md)

**先抓病灶、再最小改动、最后验事实——面向 Claude Code / Codex / AI Agent 的中英双语去 AI 味 Skill 与 L1 离线体检引擎。**

大多数「去 AI 味」工具绕不开两个坑：
- **纯 Prompt 类 Skill** 动辄吃掉 3,000+ 上下文 Token，改稿全靠模型临场发挥，一不小心就把原文的 `30%` 改成 `35%`，或者把「可能」写成了「确定」。
- **纯脚本类工具** 要么只支持单一语种（英文工具直接误杀中文双引号），要么硬性要求 500 字以上直接拒检，短文、邮件、双语 `.docx` 根本没法用。

**清辞（Crisp）** 把流程拆成三层：**L1 纯 Python 标准库确定性扫描（均值 43 ms，0 联网，0 Token）→ L2 篇章与句法最小改动 → L1 `--compare` 事实保真硬校验**。不追求把文章改得面目全非，只删掉真正露馅的机器痕迹，把你的原意、数字和声音留下来。

## 为什么值得装

- **中英双语 + 混排原生支持**：单篇纯中文、纯英文或中英混排自动路由，同时支持 `.md` / `.txt` / `.docx` / `.pptx` / `.html` 与标准输入。
- **零误杀非正文保护**：自动屏蔽代码块、YAML、`10:30` 时间戳、URL 与引号内原话；明确区分 **X 级已证伪伪规则**（如孤立的「首先/其次」「这意味着」只记录、不扣分），不乱改正常人话。
- **模型指纹分诊（F 级）**：区分偏向 Claude/Opus（破折号与「的」字偏密）还是偏向 GPT（分号/顿号连环罗列、少提问），对症下刀。
- **`--compare` 事实保真硬校验**：改稿前后自动比对数字、百分比、行内代码、URL 与不确定限定词（「可能/尚未/预计」），抓出模型偷改数据和抬高确定度的幻觉。
- **零被动 Token 的自动守卫**：附带 `de_ai_guard.py` PostToolUse 钩子，只在你写入正文且风险超阈值时介入提醒（实测 69–78 ms），日常会话零常驻 Prompt 开销。
- **五种实用模式**：默认直出（`direct`）、只体检不改写（`audit`）、可撤销四标签修订清单（`revision`）、去商业夸饰写平实（`plain`）、技术文档清晰度模式（`ste80`）。

## 10 维度实测数据（`v0.1.0`）

所有数据均在本机离线实测（Apple Silicon，Python 3 标准库，无联网）：

| 测试维度 | 实测结果 | 耗时 | 说明 |
| :--- | :--- | :--- | :--- |
| D01 中文重度 AI 腔 | `100/100` (A=4, B=3) | 43.2 ms | 检出时代背景、套话总结、双刃剑、对举与黑话 |
| D02 中文 GPT 风格 | `52/100` (B=1, C=1) | 44.3 ms | 命中顿号密集罗列与 GPT 指纹 |
| D03 中文 Claude 风格 | `85/100` (B=2, C=1) | 43.3 ms | 命中欧化对举与 Claude/Opus 指纹 |
| D04 中文技术排障真文 | **`0/100`** (X=1) | 44.4 ms | 含 `10:30`、引号与「这意味着」，**0 误杀** |
| D05 中文日常口语真文 | **`0/100`** | 44.2 ms | 正常三项清单与口语表达，**0 误杀** |
| D06 中文商业宣传腔 | `100/100` (B=10) | 43.8 ms | 检出「震撼发布/极致打磨/划时代/指数级增长」等夸饰 |
| D07 英文重度 AI 腔 | `100/100` (A=6) | 39.1 ms | 检出 `delve into`、`evolving landscape`、`Let that sink in` |
| D08 英文技术被动/长句 | `100/100` (B=10, C=1) | 39.8 ms | 检出堆叠限定词、8 处被动语态与 2 处 >35 词超长句 |
| D09 `.docx` 双语混排 | `100/100` (`mixed`) | 45.2 ms | 同时抽取出中英正文，命中 5 项 A 级 + 5 项 B 级 |
| D10 事实篡改对抗 | `fidelity_ok: false` | ~45 ms | 抓出漏掉的 `30`/`0.2`、编造的 `35` 及「可能→确定」偷换 |

- 9 项常规检测平均耗时：**43.0 ms**
- `SKILL.md` 体积：**31 行 / 4.4 KB（约 1,015 tokens）**，按需加载 `references/`

## 30 秒安装与上手

```bash
gh repo clone Hoodas101/crisp
cd crisp
bash install.sh
```

安装脚本会自动完成两件事：
1. 将 `de_ai_lint.py`、`de_ai_guard.py`、`de-ai-upstream-sync` 安装到 `~/.local/bin/`。
2. 将 Skill（`SKILL.md` + `references/`）安装到 `~/.claude/skills/crisp`（支持通过 `bash install.sh --target ~/.codex/skills/crisp` 指定其他 Agent 目录）。

### 命令行直接使用 L1 引擎

```bash
# 1. 体检单篇文档（支持 .md / .txt / .docx / .pptx / .html 或 stdin）
de_ai_lint.py draft.md

# 2. 严格模式（风险阈值从 35 收紧到 25）
de_ai_lint.py --strict draft.md

# 3. 改稿后做事实保真硬校验（抓出篡改数字、丢失代码/链接、偷换确定度）
de_ai_lint.py --compare original.md revised.md
```

### 在 Claude Code / Agent 中触发

直接对 Agent 说：
- `用清辞把这段改自然`（默认直出模式）
- `用 crisp 只体检不改写`（输出分级问题清单，不改原文）
- `用清辞出修订稿`（输出可按编号撤销的四标签清单）
- `用清辞写平实，别吹`（清理商业夸饰，保留真实数字与承诺）

### 可选：启用 PostToolUse 自动守卫

在 `~/.claude/settings.json` 的 `hooks.PostToolUse` 中加入一项（仅在 `Write`/`Edit` 写入正文后触发，无被动 Token 消耗）：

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

## 诚实边界（它不能做什么）

- **不是「100% 绕过所有商业 AI 检测器」的魔法开关**：L1 规则引擎抓的是高显著度的词汇、句法、结构与保真问题；如果原文空洞无物、缺乏真实观点或具体事例，只换壳无法变成好文章。
- **不替你编造经历与数据**：遇到缺少支撑材料的原创需求，清辞会停下来向你核实，而不是自行虚构案例。
- **目前为 `v0.1.0` 初始公开发布版**：规则集覆盖常见中文公众号/技术/商业文体与英文技术/博客文体，文学创作、古文或高度专业化的法律/医学文本建议搭配 `audit` 模式人工复核。

## 致谢与上游参考

清辞的设计与规则整理吸收了开源社区 10 个优秀去 AI 味项目的核心思路（详见 `references/upstream-sources.json`）：
`lieflat-less-ai-tone`、`sepia`、`shuorenhua`、`human-writing`、`sloptrim`、`ste80-humanizer`、`cida`、`Humanizer-zh`、`blader/humanizer`、`attention-span`。

## License

MIT
