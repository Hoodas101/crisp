#!/usr/bin/env python3
"""L1 确定性中英双语去AI味量化体检与事实保真校验引擎 (v0.1.0)
清辞 Crisp 核心 L1 引擎：纯 Python 标准库、0 联网、0 Token、毫秒级执行。

用法：
  de_ai_lint.py <file|->                    # 检测文本/文档 (.md/.txt/.docx/.pptx/.html)
  de_ai_lint.py --json <file>               # 输出完整 JSON
  de_ai_lint.py --compare orig.md new.md    # 事实/数字/代码/限定词保真硬校验
  de_ai_lint.py --strict <file>             # 严格模式（阈值 25 而非 35）
"""
import argparse, json, math, os, re, statistics, sys, xml.etree.ElementTree as ET, zipfile

VERSION = "0.1.0"

# --- A 级：机械套话/聊天残留/起跑铺垫（零语义风险）---
ZH_A_PATTERNS = [
    (r"在(当今|当前|数字化|这个)[^，。；\n]{0,12}(时代|社会|背景下|世界|浪潮|今天)", "万能时代背景"),
    (r"随着[^，。；\n]{0,16}(发展|进步|普及|演变)[，,]", "起跑式背景铺垫"),
    (r"(总而言之|综上所述|归根结底|由此可见|简而言之|换句话说)[，,:：]?", "套话总结"),
    (r"(值得注意的是|需要指出的是|不可否认的是|毫无疑问|显而易见|众所周知)[，,:：]?", "空洞提示语"),
    (r"让我们(一起|共同|拭目以待|来看)[^。！？\n]{0,12}[。！？!]?", "号召式套话结尾"),
    (r"是一把双刃剑", "双刃剑陈词"),
    (r"(这启示我们|必须认识到|我们要深刻|必须深刻认识到|这不仅关乎)", "拔高说教"),
    (r"(希望这对你有所帮助|如果你还有任何问题|很乐意为你解答|好问题[！!])", "聊天助手残留"),
]

EN_A_PATTERNS = [
    (r"\b(Great question|I hope this helps|Let'?s dive in|Let that sink in|Here'?s the thing)\b", "chatbot_or_runup"),
    (r"\b(At its core|In today'?s fast-paced world|In conclusion|It is worth noting that)\b", "staged_depth"),
    (r"\b(delve into|testament to|evolving landscape|pivotal (?:moment|strategies|paradigm)|game[- ]changer|unlock the power)\b", "ai_buzzword"),
    (r"\b(serves as a|boasts a|nestled within)\b", "avoid_is_has"),
]

# --- B 级：高显著度句法、宣传腔与结构信号 ---
ZH_B_PATTERNS = [
    (r"不是[^，。；\n]{1,22}[，,]?而是[^，。；\n]{1,28}", "欧化对举「不是A而是B」(δ+0.88)"),
    (r"不仅(仅)?是[^，。；\n]{1,22}[，,]?(更是|而且是|也是)[^，。；\n]{1,28}", "递进翻案腔「不仅是…更是…」"),
    (r"(核心|本质|关键|残酷的现实|真相|问题)在于?[:：]", "结论提示冒号(2.1x)"),
    (r"进行[\u4e00-\u9fff]{2,4}(处理|分析|优化|评估|调整|探讨|重构|升级)", "进行+动词官僚腔"),
    (r"[\u4e00-\u9fff]{18,}的[\u4e00-\u9fff]{2,8}", "超长前置定语(>18字)"),
    (r"(赋能|抓手|底层逻辑|组合拳|顶层设计|颗粒度|全方位矩阵|深度融合|高质量发展|生态闭环|行稳致远)", "黑话/公文词"),
    (r"(震撼发布|极致打磨|匠心工艺|前所未有的?完美|彻底颠覆|划时代|一键解锁|指数级增长|如丝般顺滑|重新定义[^，。！？\n]{0,8}标杆|行业新标杆|重磅推出|史诗级)", "商业宣传腔/夸饰词"),
]

EN_B_PATTERNS = [
    (r"\bIt(?:'?s| is) not (?:just |merely )?[^.,;]{2,40}, it(?:'?s| is)\b", "not_x_but_y"),
    (r"\b(could potentially|might possibly|may potentially)\b", "stacked_hedges"),
    (r",\s*(highlighting|showcasing|underscoring|reflecting|symbolizing)\b", "shallow_ing_rider"),
    (r"\b(?:is|are|was|were|be|been|being)\s+(?:(?:also|not|never|always|usually|automatically|explicitly|consequently|prematurely|unexpectedly)\s+)*(?:[a-z]{3,}ed|lost|built|sent|made|done|kept|held|written|driven|given|taken|broken|chosen|spoken|shown|known)\b", "passive_voice"),
]

# --- X 级：已证伪规则（只统计展示、不扣分，防误改）---
ZH_X_PATTERNS = [
    (r"(首先|其次|最后|此外|另外)[，,]", "常规过渡词(X级不扣分)"),
    (r"这意味着", "「这意味着」(实测人类更多,X级不扣分)"),
]

# --- 事实保真提取器（--compare）---
HEDGES = [
    "可能", "或许", "大概", "尚未", "计划", "预计", "据称", "疑似", "不一定", "未必", "大约", "左右",
    "might", "may", "could", "possibly", "likely", "planned", "unconfirmed", "approximately", "around",
]


def extract_text(path):
    if path == "-":
        return sys.stdin.read()
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        with zipfile.ZipFile(path) as z:
            root = ET.fromstring(z.read("word/document.xml"))
            paras = []
            for p in root.iter():
                if p.tag.endswith("}p") or p.tag == "p":
                    txt = "".join(t.text for t in p.iter() if (t.tag.endswith("}t") or t.tag == "t") and t.text)
                    if txt.strip():
                        paras.append(txt.strip())
            return "\n\n".join(paras)
    if ext == ".pptx":
        with zipfile.ZipFile(path) as z:
            slides = sorted(n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n))
            chunks = []
            for s in slides:
                root = ET.fromstring(z.read(s))
                txt = " ".join(t.text for t in root.iter() if (t.tag.endswith("}t") or t.tag == "t") and t.text)
                if txt.strip():
                    chunks.append(txt.strip())
            return "\n\n".join(chunks)
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        raw = f.read()
    if ext in (".html", ".htm"):
        raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", raw, flags=re.S | re.I)
        raw = re.sub(r"<[^>]+>", " ", raw)
    return raw


def mask_non_prose(text):
    """屏蔽代码块、YAML、URL、时间戳与引号对白，避免误报。"""
    t = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S)
    t = re.sub(r"```.*?```", "", t, flags=re.S)
    t = re.sub(r"`[^`\n]+`", "CODE", t)
    t = re.sub(r"https?://\S+", "URL", t)
    t = re.sub(r"\b\d{1,2}:\d{2}(:\d{2})?\b", "TIME", t)  # 豁免 10:30 冒号
    t = re.sub(r"“[^”]{1,120}”|「[^」]{1,120}」|\"[^\"\n]{1,120}\"", "QUOTE", t)
    return t


def detect_language(text):
    zh = len(re.findall(r"[\u4e00-\u9fff]", text))
    en = len(re.findall(r"[A-Za-z]{2,}", text))
    if zh >= 15 and en >= 10:
        return "mixed"
    return "zh" if zh >= en * 0.6 else "en"


def analyze(raw_text, strict=False):
    masked = mask_non_prose(raw_text)
    lang = detect_language(masked)
    char_count = len(re.sub(r"\s+", "", masked))
    k_chars = max(char_count / 1000.0, 0.2)

    # 句子与段落切分
    lines = [l.strip() for l in masked.splitlines() if l.strip()]
    headings = [l for l in lines if re.match(r"^#{1,6}\s+", l)]
    prose_lines = [l for l in lines if not re.match(r"^(#{1,6}\s+|\|.*\|$|[-*]\s*$)", l)]
    prose = "\n".join(prose_lines)
    sents = [s.strip() for s in re.split(r"[。！？!?;\n]+", prose) if len(s.strip()) >= 4]

    a_hits, b_hits, x_hits = [], [], []
    if lang == "mixed":
        a_pats = ZH_A_PATTERNS + EN_A_PATTERNS
        b_pats = ZH_B_PATTERNS + EN_B_PATTERNS
    elif lang == "zh":
        a_pats = ZH_A_PATTERNS
        b_pats = ZH_B_PATTERNS
    else:
        a_pats = EN_A_PATTERNS
        b_pats = EN_B_PATTERNS

    for pat, label in a_pats:
        for m in re.finditer(pat, prose, flags=re.I):
            a_hits.append({"tier": "A", "rule": label, "match": m.group(0)[:50]})
    for pat, label in b_pats:
        for m in re.finditer(pat, prose, flags=re.I):
            b_hits.append({"tier": "B", "rule": label, "match": m.group(0)[:60]})
    if lang in ("zh", "mixed"):
        for pat, label in ZH_X_PATTERNS:
            cnt = len(re.findall(pat, prose))
            if cnt:
                x_hits.append({"tier": "X", "rule": label, "count": cnt})

    # 装饰性标题与无效粗体
    deco_headings = [h for h in headings if re.search(r"[\U0001F300-\U0001FAFF🚀✨💡🔥✅🎯]", h)]
    for h in deco_headings:
        a_hits.append({"tier": "A", "rule": "装饰性Emoji标题", "match": h[:50]})

    # 句长统计与离散度 (CV)
    if lang in ("zh", "mixed"):
        slens = [len(re.sub(r"\s+", "", s)) for s in sents]
    else:
        slens = [len(s.split()) for s in sents]
    avg_len = round(statistics.mean(slens), 1) if slens else 0.0
    cv = round(statistics.stdev(slens) / avg_len, 2) if len(slens) >= 5 and avg_len > 0 else None

    # 结构密度与分模型指纹 (F 级)
    heading_per_k = round(len(headings) / k_chars, 2)
    em_dashes = prose.count("——") + prose.count("—")
    semicolons = prose.count("；") + prose.count(";")
    dunhao = prose.count("、")
    questions = prose.count("？") + prose.count("?")
    de_count = prose.count("的")
    de_per_k = round(de_count / k_chars, 1)

    c_notes = []
    if cv is not None and len(sents) >= 8 and cv < 0.32:
        c_notes.append(f"句长过于均匀(CV={cv}, 人类参考~0.54，勿机械强造参差)")
    if char_count >= 800 and heading_per_k >= 1.3:
        c_notes.append(f"小标题切分过碎({heading_per_k}/千字，AI典型值1.3-1.7)")
    if lang in ("zh", "mixed") and (dunhao / k_chars) >= 12:
        c_notes.append(f"顿号密集罗列({round(dunhao/k_chars,1)}/千字)")
    if lang in ("en", "mixed"):
        en_sents = [s.strip() for s in re.split(r"[.!?\n]+", prose) if len(re.findall(r"[A-Za-z]+", s)) >= 5]
        long_en = [s for s in en_sents if len(re.findall(r"[A-Za-z]+", s)) > 35]
        if long_en:
            c_notes.append(f"英文超长复句({len(long_en)}句>35词，建议按STE80拆短)")

    # 模型指纹推断
    opus_score = (2 if em_dashes / k_chars >= 2.5 else 0) + (1 if de_per_k >= 38 else 0)
    gpt_score = (2 if semicolons / k_chars >= 2.0 else 0) + (1 if dunhao / k_chars >= 10 else 0) + (1 if questions == 0 and len(sents) >= 12 else 0)
    if opus_score > gpt_score and opus_score >= 2:
        fingerprint = "偏向 Claude/Opus（破折号偏多/的字偏密）"
    elif gpt_score > opus_score and gpt_score >= 2:
        fingerprint = "偏向 GPT（分号顿号偏密/句长偏中档少提问）"
    else:
        fingerprint = "混合或接近人类自然分布"

    # 0-100 风险分（按千字归一化，防长文虚高）
    a_density = len(a_hits) / k_chars
    b_density = len(b_hits) / k_chars
    risk = min(100, round(a_density * 14 + b_density * 10 + len(c_notes) * 8))
    human_score = max(0, 100 - risk)
    threshold = 25 if strict else 35

    if risk < 15:
        band = "clean"
    elif risk < threshold:
        band = "light"
    elif risk < 60:
        band = "mixed"
    else:
        band = "heavy"

    return {
        "version": VERSION,
        "lang": lang,
        "chars": char_count,
        "sentences": len(sents),
        "avg_sentence_len": avg_len,
        "sentence_len_cv": cv,
        "heading_per_1k": heading_per_k,
        "ai_risk_score": risk,
        "human_score": human_score,
        "band": band,
        "pass": risk < threshold,
        "fingerprint": fingerprint,
        "tier_A_hits": a_hits[:20],
        "tier_B_hits": b_hits[:20],
        "tier_C_structure_notes": c_notes,
        "tier_X_vetoed_no_penalty": x_hits,
    }


def extract_fidelity_tokens(text):
    nums = set(re.findall(r"\b\d+(?:\.\d+)?%?(?:万|亿|GB|MB|ms|元|美元|\$)?\b", text))
    urls = set(re.findall(r"https?://[^\s\)\]>]+", text))
    codes = set(re.findall(r"`([^`\n]+)`", text))
    hedges = {h: len(re.findall(re.escape(h), text, flags=re.I)) for h in HEDGES}
    hedges = {k: v for k, v in hedges.items() if v > 0}
    return {"numbers": nums, "urls": urls, "inline_code": codes, "hedges": hedges}


def compare_fidelity(orig_text, new_text):
    o = extract_fidelity_tokens(orig_text)
    n = extract_fidelity_tokens(new_text)
    dropped_nums = sorted(o["numbers"] - n["numbers"])
    added_nums = sorted(n["numbers"] - o["numbers"])
    dropped_urls = sorted(o["urls"] - n["urls"])
    dropped_code = sorted(o["inline_code"] - n["inline_code"])
    dropped_hedges = {k: o["hedges"][k] for k in o["hedges"] if n["hedges"].get(k, 0) < o["hedges"][k]}
    ok = not (dropped_nums or added_nums or dropped_urls or dropped_code)
    return {
        "version": VERSION,
        "fidelity_ok": ok,
        "dropped_numbers": dropped_nums,
        "added_numbers_check_hallucination": added_nums,
        "dropped_urls": dropped_urls,
        "dropped_inline_code": dropped_code,
        "reduced_hedges_check_certainty": dropped_hedges,
        "before_risk": analyze(orig_text)["ai_risk_score"],
        "after_risk": analyze(new_text)["ai_risk_score"],
    }


def main():
    ap = argparse.ArgumentParser(description=f"清辞 Crisp L1 中英双语去AI味量化体检与保真校验引擎 v{VERSION}")
    ap.add_argument("files", nargs="*", help="待检测文件（或 - 读标准输入）；--compare 时传 原文 改后文")
    ap.add_argument("--compare", action="store_true", help="对比原文与改写稿的事实/数字/代码/限定词保真度")
    ap.add_argument("--strict", action="store_true", help="严格模式（风险阈值 25）")
    ap.add_argument("--json", action="store_true", help="强制 JSON 输出（默认即 JSON）")
    ap.add_argument("--version", action="version", version=f"crisp de_ai_lint v{VERSION}")
    args = ap.parse_args()

    if args.compare:
        if len(args.files) != 2:
            print("用法: de_ai_lint.py --compare <原文> <改后文>", file=sys.stderr)
            sys.exit(2)
        res = compare_fidelity(extract_text(args.files[0]), extract_text(args.files[1]))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        sys.exit(0 if res["fidelity_ok"] else 1)

    target = args.files[0] if args.files else "-"
    res = analyze(extract_text(target), strict=args.strict)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["pass"] else 1)


if __name__ == "__main__":
    main()
