#!/usr/bin/env python3
"""清辞 Crisp v0.3.0 — 零依赖中英 L1 引擎（25域防AI腔 / 精准豁免 / 语义+结构双向保真 / 自动守卫）
用法:
  crisp.py [file|-] [--venue general|academic|tech|social|fiction|news|copy|speech] [--strict]
  crisp.py --compare <原文> <改后文>          # 双向事实/引语/确定度 + Markdown 8类结构守卫
  crisp.py --guard                            # 进程内 PostToolUse 自动守卫（支持 Write/Edit/Bash）
"""
import argparse, json, os, re, statistics, sys, xml.etree.ElementTree as ET, zipfile

VERSION = "0.3.0"

def _c(pats): return [(re.compile(p, re.I), tag, lbl) for p, tag, lbl in pats]

ZH_A = _c([
    (r"在(当今|当前|数字化|这个)[^，。；\n]{0,12}(时代|社会|背景下|世界|浪潮|今天)", "zh-era", "万能时代背景"),
    (r"随着[^，。；\n]{0,16}(发展|进步|普及|演变)[，,]", "zh-runup", "起跑式背景铺垫"),
    (r"(总而言之|综上所述|归根结底|由此可见|简而言之|换句话说)[，,:：]?", "zh-summary", "套话总结"),
    (r"(值得注意的是|需要指出的是|不可否认的是|毫无疑问|显而易见|众所周知)[，,:：]?", "zh-filler", "空洞提示语"),
    (r"让我们(一起|共同|拭目以待|来看)[^。！？\n]{0,12}[。！？!]?", "zh-call", "号召式套话结尾"),
    (r"是一把双刃剑", "zh-sword", "双刃剑陈词"),
    (r"(?:一方面[^，。；\n]{2,24}另一方面[^，。；\n]{2,24}(?:辩证看待|综合考量|平衡|兼顾)|既带来(?:了)?机遇[，,]?又带来(?:了)?挑战|既是机遇也是挑战)", "zh-bothsides", "四平八稳各打五十大板"),
    (r"(?:历史的车轮滚滚向前|在历史的长河中|不仅是?个案[，,]?更是时代的缩影)", "zh-hist-cliche", "历史/公共评论套话"),
    (r"(?:拥抱变化[，,、]?(?:坚持长期主义)?|坚持长期主义[，,]?终将|迎来更加光明的(?:未来|明天)|终将迎来更好的明天|未来可期|携手共创[^，。！？\n]{0,8})", "zh-future", "空洞展望/鸡汤收尾"),
    (r"(这启示我们|必须认识到|我们要深刻|必须深刻认识到|这不仅关乎)", "zh-preach", "拔高说教"),
    (r"(希望这对你有所帮助|如果你还有任何问题|很乐意为你解答|好问题[！!])", "chatbot", "聊天助手残留"),
])
EN_A = _c([
    (r"\b(Great question|I hope this helps|Let'?s dive in|Let that sink in|Here'?s the thing)\b", "chatbot", "chatbot_or_runup"),
    (r"\b(At its core|In today'?s fast-paced world|In conclusion|In summary|To sum up|It is worth noting that)\b", "en-depth", "staged_depth"),
    (r"\b(it'?s important to note that|needless to say|at the end of the day|when all is said and done)\b", "en-throat", "throat_clearing_filler"),
    (r"\b(delve(?:s|d|ing)?|tapestry|testament to|beacon of|cornerstone of|ever[- ]evolving|evolving landscape|multifaceted|nuanced interplay|paradigm shift|realm of|treasure trove|unleash(?:es|ed|ing)?|pivotal (?:moment|strategies|paradigm)|game[- ]chang(?:er|ing)|unlock the power)\b", "en-buzz", "ai_buzzword"),
    (r"\b(?:crucial|vital|pivotal)\s+role\s+in\b", "en-role", "empty_role_intensifier"),
    (r"\b(?:seamless(?:ly)?|effortless(?:ly)?)\s+(?:integrat(?:e|ion|ing)|blend|transition)\b", "en-seamless", "empty_seamless_hype"),
    (r"\b(serves as a|boasts a|nestled within)\b", "en-is", "avoid_is_has"),
    (r"\b(?:Overall|Ultimately),\s+[^.!?\n]{10,80}\.", "en-verdict", "closing_verdict_restatement"),
])
ZH_B = _c([
    (r"(?:不是|并非|不在于|与其说)[^，。；\n]{1,22}[，,]?(?:而是|而在于|不如说)[^，。；\n]{1,28}", "zh-contrast", "高频对举「不是A而是B」(>=2次)"),
    (r"不仅(?:仅)?是[^，。；\n]{1,22}[，,]?(?:更是|而且是|也是|而是)[^，。；\n]{1,28}", "zh-flip", "高频翻案腔「不仅是…更是…」(>=2次)"),
    (r"(?:核心|本质|关键|残酷的现实|真相|问题|结论)在于?[:：]", "zh-colon", "结论提示冒号"),
    (r"(?:说白了|说穿了|先说结论)[，,]", "zh-opener", "高频口语起手式(>=2次)"),
    (r"当[^，。\n]{2,20}(?<!的时候)时[，,]", "zh-when", "高频欧化「当…时」(>=2次)"),
    (r"(?:对于[^，。\n]{2,15}来说|对[^，。\n]{2,15}而言|就[^，。\n]{2,15}而言)", "zh-shell", "高频前置话题壳(>=2次)"),
    (r"进行[\u4e00-\u9fff]{2,4}(?:处理|分析|优化|评估|调整|探讨|重构|升级)", "zh-bureau", "进行+动词官僚腔"),
    (r"(?:(?!的)[\u4e00-\u9fff]){18,}的[\u4e00-\u9fff]{2,8}", "zh-longmod", "超长前置定语(>18字)"),
    (r"(?:赋能|抓手|底层逻辑|组合拳|顶层设计|颗粒度|全方位矩阵|深度融合|高质量发展|生态闭环|行稳致远|价值闭环|心智占领|破圈增长|多维赋能|认知升维|商业闭环)", "zh-jargon", "黑话/公文词"),
    (r"(?:震撼发布|极致打磨|匠心工艺|前所未有的?完美|彻底颠覆|划时代|一键解锁|指数级增长|如丝般顺滑|重新定义[^，。！？\n]{0,8}标杆|行业新标杆|重磅推出|史诗级)", "zh-hype", "商业宣传腔/夸饰词"),
    (r"(?:开启[A-Za-z0-9\u4e00-\u9fff]{1,6}新纪元|万亿蓝海一触即发|未来已来|新能源下半场白热化|弯道超车势不可挡|驶向星辰大海|打造第二曲线|百年未有之大变局下|在全球化的浪潮中扬帆起航)", "zh-biz-cliche", "科技/产业/地缘宏大腔"),
    (r"(?:学会爱自己|双向奔赴|拥抱不完美的自己|只要沟通就能解决一切)", "zh-psy-cliche", "心理/情感鸡汤套话"),
    (r"(?:引发了广泛的社会共鸣|细腻的镜头语言刻画了人性|堪称视觉盛宴|看到了爱与救赎)", "zh-review-cliche", "影视书评空洞套话"),
    (r"(?:汗水浇灌荣耀|书写华丽篇章|永不言败的传奇|这一刻时间仿佛静止|诗意栖居的东方美学|焕发出勃勃生机)", "zh-sport-cliche", "体育/城市吹捧套话"),
    (r"(?:治愈系|满满的幸福感|人间烟火气十足|味蕾的极致盛宴|舌尖上的极致享受)", "zh-lifestyle", "网红生活/美食套话"),
    (r"(?:应当承担社会责任|必须摒弃[^，。；\n]{1,10}思维|我们要以更加开放的心态|值得我们每个人深思)", "zh-moralize", "AI导师腔/道德说教"),
    (r"(?:家人们谁懂啊|绝绝子|我真的会谢|狠狠共情了?|泪目了宝子)", "zh-fakehuman", "伪活人感/刻意玩梗腔"),
])
EN_B = _c([
    (r"\b(?:It(?:'s| is)|This is) not (?:just |merely |only |simply )[^.,;]{2,50}[;,]?\s*(?:it(?:'s| is)|but)\b", "en-contrast", "formulaic_not_just_x_but_y"),
    (r"\bThe (?:best|hard|tricky|crazy|real|wild) part(?:\s+is)?:", "en-reveal", "colon_reveal"),
    (r"\bthe (?:hard|best|key) part is\b", "en-part", "the_part_standin"),
    (r"\b(could potentially|might possibly|may potentially)\b", "en-hedge", "stacked_hedges"),
    (r",\s*(highlighting|showcasing|underscoring|reflecting|symbolizing|emphasizing|illustrating|cementing|fostering)\s+(?:the|a|an|its|their|how|that)\b", "en-ing", "shallow_ing_rider"),
    (r"\b(?:is|are|was|were|be|been|being)\s+(?:(?:also|not|never|always|usually|automatically|explicitly)\s+)*(?:[a-z]{3,}ed|lost|built|sent|made|done|kept|held|written|driven|given|taken|broken|chosen|spoken|shown|known)\b", "en-passive", "passive_voice"),
])
REPEAT_ONLY_TAGS = {"zh-contrast", "zh-flip", "zh-opener", "zh-when", "zh-shell"}
META_RE = re.compile(r"(?:\b(?:in this (?:article|post|guide) we'?ll|to recap|as we'?ve seen|in the next section|as mentioned (?:earlier|above))\b|在本文中我们将|接下来让我们|如前所述)", re.I)
ZH_X = _c([
    (r"(?:首先|其次|最后|此外|另外)[，,]", "x-trans", "常规过渡词(X级不扣分)"),
    (r"这意味着", "x-means", "「这意味着」(X级不扣分)"),
    (r"(?:^|\n)#{1,6}\s*[一二三四五六七八九十]+、", "x-ord", "序数词小标题(X级不扣分)"),
])
ALL_RULE_IDS = {tag for pats in (ZH_A, EN_A, ZH_B, EN_B, ZH_X) for _, tag, _ in pats} | {"emoji-heading", "meta-narration"}
HEDGES = [
    "可能", "或许", "大概", "尚未", "计划", "预计", "据称", "疑似", "不一定", "未必", "大约", "左右", "被认为", "正在",
    "最多", "至少", "不超过", "低于", "超过", "以上", "以下",
    "might", "may", "could", "possibly", "likely", "planned", "unconfirmed", "approximately", "around", "up to", "at least", "under", "over",
]
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF🚀✨💡🔥✅🎯]")
NORM_TRANS = str.maketrans({"\u2019": "'", "\u2018": "'", "\u00a0": " ", "\u200b": "", "\u200c": "", "\u200d": "", "\ufeff": ""})
DIRECTIVE_RE = re.compile(r"<!--\s*crisp-(disable-next-line|disable|enable)(?:\s+([a-z0-9_,\s-]+))?\s*-->", re.I)

def _blank(m): return "\n" * m.group(0).count("\n")

def extract_text(path):
    if path == "-": return sys.stdin.read()
    ext = os.path.splitext(path)[1].lower()
    if ext in (".docx", ".pptx"):
        with zipfile.ZipFile(path) as z:
            names = ["word/document.xml"] if ext == ".docx" else sorted(n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n))
            out = []
            for n in names:
                root = ET.fromstring(z.read(n))
                if ext == ".docx":
                    for p in root.iter():
                        if p.tag.endswith("}p") or p.tag == "p":
                            t = "".join(x.text for x in p.iter() if (x.tag.endswith("}t") or x.tag == "t") and x.text)
                            if t.strip(): out.append(t.strip())
                else:
                    t = " ".join(x.text for x in root.iter() if (x.tag.endswith("}t") or x.tag == "t") and x.text)
                    if t.strip(): out.append(t.strip())
            return "\n\n".join(out)
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        raw = f.read()
    if ext in (".html", ".htm"):
        raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", raw, flags=re.S | re.I)
        raw = re.sub(r"<[^>]+>", " ", raw)
    return raw

def mask_non_prose(text):
    t = text.translate(NORM_TRANS)
    for pat in (
        r"\A---\n.*?\n---\n",
        r"(?m)^([`~]{3,})[^\n]*\n.*?\n\1[ \t]*$",
        r"\\begin\{(?:tabular|equation|align|verbatim|lstlisting|code)\*?\}[\s\S]*?\\end\{(?:tabular|equation|align|verbatim|lstlisting|code)\*?\}",
        r"\$\$[\s\S]*?\$\$|\$[^$\n]+\$|\\(?:cite|ref|autoref|eqref|label)\{[^}]+\}",
        r"`[^`\n]+`",
        r"https?://\S+",
        r"(?m)^\|[\s:\-|]+\|$",
        r"\b\d{1,2}[:：]\d{1,2}(?::\d{2})?\b",
        r"\b\d+\s*[–-]\s*\d+\b",
        r"\[[A-Z]{2,}[0-9A-Z_-]*\]",
        r"\*\*(?:Note|Warning|Tip|注意|提示|Save|Settings[^*]{0,20})\*\*[:：]?",
        r"“[^”]{1,200}”|「[^」]{1,200}」|\"[^\"\n]{1,200}\"",
    ):
        t = re.sub(pat, _blank, t, flags=re.S)
    return t

def detect_language(text):
    zh = len(re.findall(r"[\u4e00-\u9fff]", text))
    en = len(re.findall(r"[A-Za-z]{2,}", text))
    return "mixed" if (zh >= 15 and en >= 10) else ("zh" if zh >= en * 0.6 else "en")

def _parse_directives(raw_text):
    """Parse inline HTML suppression comments (ignored inside fenced/inline code)."""
    cleaned = re.sub(r"(?m)^([`~]{3,})[^\n]*\n.*?\n\1[ \t]*$", _blank, raw_text, flags=re.S)
    cleaned = re.sub(r"`[^`\n]+`", _blank, cleaned)
    dis_map, warnings = {}, []
    active_all, active_rules = False, set()
    for idx, line in enumerate(cleaned.splitlines(), 1):
        for m in DIRECTIVE_RE.finditer(line):
            cmd = m.group(1).lower()
            raw_rules = m.group(2)
            rules = [r.strip() for r in re.split(r"[\s,]+", raw_rules.strip()) if r.strip()] if raw_rules else []
            for r in rules:
                if r not in ALL_RULE_IDS:
                    warnings.append({"line": idx, "rule": r, "message": f"未知豁免规则 ID: {r}"})
            if cmd == "disable-next-line":
                dis_map.setdefault(idx + 1, set()).update(rules if rules else {"*"})
            elif cmd == "disable":
                if rules: active_rules.update(rules)
                else: active_all = True
            elif cmd == "enable":
                if rules: active_rules.difference_update(rules)
                else: active_all, active_rules = False, set()
        if active_all:
            dis_map.setdefault(idx, set()).add("*")
        elif active_rules:
            dis_map.setdefault(idx, set()).update(active_rules)
    return dis_map, warnings

def _is_suppressed(dis_map, line_no, tag):
    sup = dis_map.get(line_no)
    return bool(sup and ("*" in sup or tag in sup))

def analyze(raw_text, strict=False, venue="general", select=None, ignore=None, max_findings=20):
    dis_map, dir_warnings = _parse_directives(raw_text)
    masked = mask_non_prose(raw_text)
    lang = detect_language(masked)
    headings, prose_lines = [], []
    for idx, line in enumerate(masked.splitlines(), 1):
        s = line.strip()
        if re.match(r"^#{1,6}\s+", s): headings.append((idx, s)); prose_lines.append("")
        elif re.match(r"^(\|.*\|$|[-*]\s*$)", s): prose_lines.append("")
        else: prose_lines.append(line)
    prose = "\n".join(prose_lines)
    char_count = len(re.sub(r"\s+", "", prose))
    k_chars = max(char_count / 1000.0, 0.5)
    sents = [s.strip() for s in re.split(r"[。！？!?;\n]+", prose) if len(s.strip()) >= 4]

    skip = set(ignore or ())
    if venue == "academic": skip |= {"en-passive", "zh-bureau"}
    if venue == "social": skip |= {"emoji-heading"}
    if venue == "fiction": skip |= {"zh-opener"}
    if venue == "speech": skip |= {"zh-call", "zh-contrast", "zh-when"}

    a_pats = (ZH_A + EN_A) if lang == "mixed" else (ZH_A if lang == "zh" else EN_A)
    b_pats = (ZH_B + EN_B) if lang == "mixed" else (ZH_B if lang == "zh" else EN_B)
    a_hits, b_hits, x_hits = [], [], []

    def _scan(pats, tier, out):
        for cre, tag, lbl in pats:
            if tag in skip or (select and tag not in select): continue
            matched = []
            for m in cre.finditer(prose):
                ln = prose.count("\n", 0, m.start()) + 1
                if not _is_suppressed(dis_map, ln, tag):
                    matched.append({"tier": tier, "id": tag, "rule": lbl, "line": ln, "match": m.group(0)[:60]})
            if tier == "B" and tag in REPEAT_ONLY_TAGS and not strict and len(matched) < 2:
                continue
            out.extend(matched)

    _scan(a_pats, "A", a_hits); _scan(b_pats, "B", b_hits)
    if "emoji-heading" not in skip and (not select or "emoji-heading" in select):
        for ln, h in headings:
            if not _is_suppressed(dis_map, ln, "emoji-heading") and EMOJI_RE.search(h):
                a_hits.append({"tier": "A", "id": "emoji-heading", "rule": "装饰性Emoji标题", "line": ln, "match": h[:50]})
    meta_matches = list(META_RE.finditer(prose))
    if len(meta_matches) >= 2 and "meta-narration" not in skip:
        for m in meta_matches:
            ln = prose.count("\n", 0, m.start()) + 1
            if not _is_suppressed(dis_map, ln, "meta-narration"):
                b_hits.append({"tier": "B", "id": "meta-narration", "rule": "元叙事自述(>=2处)", "line": ln, "match": m.group(0)[:50]})
    if lang in ("zh", "mixed"):
        for cre, tag, lbl in ZH_X:
            cnt = len(cre.findall(masked))
            if cnt: x_hits.append({"tier": "X", "id": tag, "rule": lbl, "count": cnt})

    slens = [len(re.sub(r"\s+", "", s)) for s in sents] if lang in ("zh", "mixed") else [len(s.split()) for s in sents]
    avg_len = round(statistics.mean(slens), 1) if slens else 0.0
    cv = round(statistics.stdev(slens) / avg_len, 2) if len(slens) >= 5 and avg_len > 0 else None
    heading_per_k = round(len(headings) / max(char_count / 1000.0, 0.2), 2)
    em_dashes = len(re.findall(r"—{2,}|—", prose))
    semicolons, dunhao, questions = prose.count("；") + prose.count(";"), prose.count("、"), prose.count("？") + prose.count("?")
    de_per_k = round(prose.count("的") / k_chars, 1)

    c_notes = []
    if cv is not None and len(sents) >= 8 and cv < 0.32: c_notes.append(f"句长过于均匀(CV={cv}, 勿机械造参差)")
    if char_count >= 800 and heading_per_k >= 1.3: c_notes.append(f"小标题切分过碎({heading_per_k}/千字)")
    if lang in ("zh", "mixed") and char_count >= 200 and (dunhao / k_chars) >= 12: c_notes.append(f"顿号密集罗列({round(dunhao/k_chars,1)}/千字)")
    if lang in ("en", "mixed"):
        long_en = [s for s in re.split(r"[.!?\n]+", prose) if len(re.findall(r"[A-Za-z]+", s)) > 35]
        if long_en: c_notes.append(f"英文超长复句({len(long_en)}句>35词，建议按STE80拆短)")

    opus = (2 if (venue != "fiction" and char_count >= 200 and em_dashes / k_chars >= 2.5) else 0) + (1 if (char_count >= 200 and de_per_k >= 38) else 0)
    gpt = (2 if (char_count >= 200 and semicolons / k_chars >= 2.0) else 0) + (1 if (char_count >= 200 and dunhao / k_chars >= 10) else 0) + (1 if questions == 0 and len(sents) >= 12 else 0)
    fp = "偏向 Claude/Opus" if (opus > gpt and opus >= 2) else ("偏向 GPT" if (gpt > opus and gpt >= 2) else "混合或接近人类自然分布")

    risk = min(100, round((len(a_hits) / k_chars) * 14 + (len(b_hits) / k_chars) * 10 + len(c_notes) * 8))
    if char_count < 120 and (len(a_hits) + len(b_hits)) == 1 and all(h["id"] != "chatbot" for h in a_hits):
        risk = min(risk, 12)
    threshold = 25 if strict else 35
    band = "clean" if risk < 15 else ("light" if risk < threshold else ("mixed" if risk < 60 else "heavy"))
    advice = (
        "原文已清晰自然，允许零改动直接保留，切勿为改而改。" if band == "clean"
        else ("轻度套话，仅微调命中的 1-3 处，保留清晰结构与工整句式。" if band == "light"
              else "存在明显套话或高频模板，优先清 A 级废话与重复 B 级句式，严禁改出晦涩或文艺腔。")
    )
    out = {
        "version": VERSION, "lang": lang, "venue": venue, "chars": char_count, "sentences": len(sents),
        "avg_sentence_len": avg_len, "sentence_len_cv": cv, "em_dashes": em_dashes,
        "ai_risk_score": risk, "human_score": max(0, 100 - risk), "band": band, "pass": risk < threshold,
        "edit_advice": advice, "fingerprint": fp, "tier_A_hits": a_hits[:max_findings], "tier_B_hits": b_hits[:max_findings],
        "tier_C_structure_notes": c_notes, "tier_X_vetoed_no_penalty": x_hits,
    }
    if dir_warnings:
        out["directive_warnings"] = dir_warnings
    return out

def _structure_signature(text):
    """Extract 8 protected Markdown regions for deterministic structural comparison."""
    fm_m = re.match(r"\A---\n.*?\n---\n", text, flags=re.S)
    frontmatter = [fm_m.group(0)] if fm_m else []
    body = text[fm_m.end():] if fm_m else text
    fenced = [m.group(0) for m in re.finditer(r"(?m)^([`~]{3,})[^\n]*\n.*?\n\1[ \t]*$", body, flags=re.S)]
    no_fence = re.sub(r"(?m)^([`~]{3,})[^\n]*\n.*?\n\1[ \t]*$", _blank, body, flags=re.S)
    inline_code = re.findall(r"`[^`\n]+`", no_fence)
    headings = [m.group(0).strip() for m in re.finditer(r"(?m)^#{1,6}\s+.+$", no_fence)]
    link_targets = re.findall(r"!?\[[^\]]*\]\(([^)\s]+)", no_fence)
    table_rows = len(re.findall(r"(?m)^\|.+\|$", no_fence))
    ordered_steps = re.findall(r"(?m)^\s*(\d+)\.\s+", no_fence)
    explicit_ids = sorted(set(re.findall(r"\[[A-Z]{2,}[0-9A-Z_-]*\]|\{#[^}\s]+\}", no_fence)))
    return {
        "frontmatter": frontmatter, "fenced_code": fenced, "inline_code": inline_code,
        "headings": headings, "link_targets": link_targets, "table_rows": table_rows,
        "ordered_steps": ordered_steps, "explicit_ids": explicit_ids,
    }

def _fidelity_tokens(text):
    t = text.translate(NORM_TRANS)
    nums = set(re.findall(r"(?<![A-Za-z0-9_])[+-]?\d+(?:\.\d+)?%?(?:万|亿|GB|MB|ms|元|美元|\$)?", t))
    urls = {u.rstrip(".,;:!?。，；：！？") for u in re.findall(r"https?://[^\s\)\]>\"']+", t)}
    codes = set(re.findall(r"`([^`\n]+)`", t)) | set(re.findall(r"\b[a-z][a-z0-9]*_[a-z0-9_]+\b", t))
    quotes = set(re.findall(r"“[^”]{2,200}”|「[^」]{2,200}」|\"[^\"\n]{2,200}\"", text))
    hedges = {h: len(re.findall(re.escape(h), t, flags=re.I)) for h in HEDGES}
    return {"numbers": nums, "urls": urls, "code": codes, "quotes": quotes, "hedges": {k: v for k, v in hedges.items() if v > 0}}

def compare_fidelity(orig_text, new_text):
    o, n = _fidelity_tokens(orig_text), _fidelity_tokens(new_text)
    diffs = []
    for k in ("numbers", "urls", "code", "quotes"):
        for v in sorted(o[k] - n[k]): diffs.append({"side": "dropped", "type": k, "value": v})
        for v in sorted(n[k] - o[k]): diffs.append({"side": "added", "type": k, "value": v})
    for h, cnt in o["hedges"].items():
        if n["hedges"].get(h, 0) < cnt:
            diffs.append({"side": "weakened_hedge", "type": "certainty", "value": h, "before": cnt, "after": n["hedges"].get(h, 0)})
    so, sn = _structure_signature(orig_text), _structure_signature(new_text)
    for region in ("frontmatter", "fenced_code", "inline_code", "headings", "link_targets", "table_rows", "ordered_steps", "explicit_ids"):
        if so[region] != sn[region]:
            diffs.append({"side": "structure_drift", "type": region, "before": so[region], "after": sn[region]})
    return {
        "version": VERSION, "fidelity_ok": len(diffs) == 0, "findings": diffs,
        "before_risk": analyze(orig_text)["ai_risk_score"], "after_risk": analyze(new_text)["ai_risk_score"],
    }

def run_guard():
    if os.environ.get("DE_AI_GUARD", "on").lower() == "off": return 0
    try: payload = json.load(sys.stdin)
    except Exception: return 0
    ti = payload.get("tool_input") or {}
    paths = [ti.get("file_path") or ti.get("path") or ""]
    cmd = ti.get("command") or ""
    if cmd:
        paths += re.findall(r"(?:>|tee\s+(?:-a\s+)?|(?:cp|mv)\s+\S+\s+)[\"']?([^\s\"';|&]+\.(?:md|txt|docx))", cmd)
    skip_segs = ("/.claude/", "/.cc-switch/", "/.aistack/", "/.codex/", "/.gemini/", "/node_modules/", "/.git/", "/skills/", "/references/", "/tests/", "/CLAUDE.md", "/AGENTS.md", "/GEMINI.md", "/README.md", "/CHANGELOG.md")
    for fpath in [p for p in paths if p and os.path.isfile(p)]:
        norm = fpath.replace("\\", "/")
        if os.path.splitext(fpath)[1].lower() not in {".md", ".txt", ".docx"} or any(s in norm for s in skip_segs) or os.path.getsize(fpath) < 200:
            continue
        res = analyze(extract_text(fpath))
        if res["ai_risk_score"] >= 35:
            msg = f"[crisp-guard] {os.path.basename(fpath)} 检测到较明显 AI 味 (risk={res['ai_risk_score']}/100, A={len(res['tier_A_hits'])}, B={len(res['tier_B_hits'])}, {res['fingerprint']})。建议用清辞(crisp)最小改动清理并用 --compare 复检。"
            print(json.dumps({"systemMessage": msg}, ensure_ascii=False))
            break
    return 0


def main():
    ap = argparse.ArgumentParser(description=f"清辞 Crisp v{VERSION} 统一中英 L1 引擎")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--venue", default="general", choices=["general", "academic", "tech", "social", "fiction", "news", "copy", "speech"])
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--guard", action="store_true")
    ap.add_argument("--select", help="逗号分隔仅启用规则 ID")
    ap.add_argument("--ignore", help="逗号分隔忽略规则 ID")
    ap.add_argument("--max-findings", type=int, default=20)
    ap.add_argument("--list-rules", action="store_true")
    ap.add_argument("--version", action="version", version=f"crisp v{VERSION}")
    args = ap.parse_args()
    if args.list_rules:
        for tier, pats in (("A", ZH_A + EN_A), ("B", ZH_B + EN_B), ("X", ZH_X)):
            for _, tag, lbl in pats: print(f"[{tier}] {tag:<14} {lbl}")
        return
    if args.guard: sys.exit(run_guard())
    if args.compare:
        if len(args.files) != 2: sys.exit("用法: crisp.py --compare <原文> <改后文>")
        res = compare_fidelity(extract_text(args.files[0]), extract_text(args.files[1]))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        sys.exit(0 if res["fidelity_ok"] else 1)
    sel = set(args.select.split(",")) if args.select else None
    ign = set(args.ignore.split(",")) if args.ignore else None
    res = analyze(extract_text(args.files[0] if args.files else "-"), strict=args.strict, venue=args.venue, select=sel, ignore=ign, max_findings=args.max_findings)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["pass"] else 1)

if __name__ == "__main__":
    main()
