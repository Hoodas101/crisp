#!/usr/bin/env python3
"""清辞 Crisp v0.2.0 — 统一零依赖 L1 引擎（体检 / 双向保真 / 自动守卫 / 上游追踪）
用法:
  crisp.py [file|-] [--venue general|academic|tech|social|fiction|news|copy] [--strict]
  crisp.py --compare <原文> <改后文>          # 双向事实/符号数/上限词/引语/代码/确定度硬校验
  crisp.py --guard                            # 进程内 PostToolUse 自动守卫（支持 Write/Edit/Bash）
  crisp.py --sync [--save]                    # 10 大上游 GitHub 仓库更新追踪
"""
import argparse, json, os, re, statistics, sys, urllib.request, xml.etree.ElementTree as ET, zipfile

VERSION = "0.2.0"

def _c(pats): return [(re.compile(p, re.I), tag, lbl) for p, tag, lbl in pats]

ZH_A = _c([
    (r"在(当今|当前|数字化|这个)[^，。；\n]{0,12}(时代|社会|背景下|世界|浪潮|今天)", "zh-era", "万能时代背景"),
    (r"随着[^，。；\n]{0,16}(发展|进步|普及|演变)[，,]", "zh-runup", "起跑式背景铺垫"),
    (r"(总而言之|综上所述|归根结底|由此可见|简而言之|换句话说)[，,:：]?", "zh-summary", "套话总结"),
    (r"(值得注意的是|需要指出的是|不可否认的是|毫无疑问|显而易见|众所周知)[，,:：]?", "zh-filler", "空洞提示语"),
    (r"让我们(一起|共同|拭目以待|来看)[^。！？\n]{0,12}[。！？!]?", "zh-call", "号召式套话结尾"),
    (r"是一把双刃剑", "zh-sword", "双刃剑陈词"),
    (r"(这启示我们|必须认识到|我们要深刻|必须深刻认识到|这不仅关乎)", "zh-preach", "拔高说教"),
    (r"(希望这对你有所帮助|如果你还有任何问题|很乐意为你解答|好问题[！!])", "chatbot", "聊天助手残留"),
])
EN_A = _c([
    (r"\b(Great question|I hope this helps|Let'?s dive in|Let that sink in|Here'?s the thing)\b", "chatbot", "chatbot_or_runup"),
    (r"\b(At its core|In today'?s fast-paced world|In conclusion|It is worth noting that)\b", "en-depth", "staged_depth"),
    (r"\b(delve into|testament to|evolving landscape|pivotal (?:moment|strategies|paradigm)|game[- ]changer|unlock the power)\b", "en-buzz", "ai_buzzword"),
    (r"\b(serves as a|boasts a|nestled within)\b", "en-is", "avoid_is_has"),
    (r"\b(?:Overall|Ultimately),\s+[^.!?\n]{10,80}\.", "en-verdict", "closing_verdict_restatement"),
])
ZH_B = _c([
    (r"(?:不是|并非|不在于|与其说)[^，。；\n]{1,22}[，,]?(?:而是|而在于|不如说)[^，。；\n]{1,28}", "zh-contrast", "欧化对举「不是A而是B」"),
    (r"不仅(?:仅)?是[^，。；\n]{1,22}[，,]?(?:更是|而且是|也是|而是)[^，。；\n]{1,28}", "zh-flip", "递进翻案腔「不仅是…更是…」"),
    (r"(?:核心|本质|关键|残酷的现实|真相|问题|结论)在于?[:：]", "zh-colon", "结论提示冒号"),
    (r"(?:说白了|说穿了|先说结论)[，,]", "zh-opener", "口语起手式"),
    (r"当[^，。\n]{2,20}(?<!的时候)时[，,]", "zh-when", "欧化「当…时」从句"),
    (r"(?:对于[^，。\n]{2,15}来说|对[^，。\n]{2,15}而言|就[^，。\n]{2,15}而言)", "zh-shell", "前置话题壳"),
    (r"进行[\u4e00-\u9fff]{2,4}(?:处理|分析|优化|评估|调整|探讨|重构|升级)", "zh-bureau", "进行+动词官僚腔"),
    (r"[\u4e00-\u9fff]{18,}的[\u4e00-\u9fff]{2,8}", "zh-longmod", "超长前置定语(>18字)"),
    (r"(?:赋能|抓手|底层逻辑|组合拳|顶层设计|颗粒度|全方位矩阵|深度融合|高质量发展|生态闭环|行稳致远)", "zh-jargon", "黑话/公文词"),
    (r"(?:震撼发布|极致打磨|匠心工艺|前所未有的?完美|彻底颠覆|划时代|一键解锁|指数级增长|如丝般顺滑|重新定义[^，。！？\n]{0,8}标杆|行业新标杆|重磅推出|史诗级)", "zh-hype", "商业宣传腔/夸饰词"),
])
EN_B = _c([
    (r"\bIt(?:'s| is) not (?:just |merely )?[^.,;]{2,40}, it(?:'s| is)\b", "en-contrast", "not_x_but_y"),
    (r"\bThe (?:best|hard|tricky|crazy|real|wild) part(?:\s+is)?:", "en-reveal", "colon_reveal"),
    (r"\bthe (?:hard|best|key) part is\b", "en-part", "the_part_standin"),
    (r"\b(could potentially|might possibly|may potentially)\b", "en-hedge", "stacked_hedges"),
    (r",\s*(highlighting|showcasing|underscoring|reflecting|symbolizing)\b", "en-ing", "shallow_ing_rider"),
    (r"\b(?:is|are|was|were|be|been|being)\s+(?:(?:also|not|never|always|usually|automatically|explicitly)\s+)*(?:[a-z]{3,}ed|lost|built|sent|made|done|kept|held|written|driven|given|taken|broken|chosen|spoken|shown|known)\b", "en-passive", "passive_voice"),
])
META_RE = re.compile(r"(?:\b(?:in this (?:article|post|guide) we'?ll|to recap|as we'?ve seen|in the next section|as mentioned (?:earlier|above))\b|在本文中我们将|接下来让我们|如前所述)", re.I)
ZH_X = _c([
    (r"(?:首先|其次|最后|此外|另外)[，,]", "x-trans", "常规过渡词(X级不扣分)"),
    (r"这意味着", "x-means", "「这意味着」(X级不扣分)"),
    (r"(?:^|\n)#{1,6}\s*[一二三四五六七八九十]+、", "x-ord", "序数词小标题(X级不扣分)"),
])
HEDGES = [
    "可能", "或许", "大概", "尚未", "计划", "预计", "据称", "疑似", "不一定", "未必", "大约", "左右", "被认为", "正在",
    "最多", "至少", "不超过", "低于", "超过", "以上", "以下",
    "might", "may", "could", "possibly", "likely", "planned", "unconfirmed", "approximately", "around", "up to", "at least", "under", "over",
]
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF🚀✨💡🔥✅🎯]")
NORM_TRANS = str.maketrans({"\u2019": "'", "\u2018": "'", "\u00a0": " ", "\u200b": "", "\u200c": "", "\u200d": "", "\ufeff": ""})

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

def _disabled_lines(raw_text):
    dis, active = set(), False
    for idx, line in enumerate(raw_text.splitlines(), 1):
        if "crisp-disable-next-line" in line: dis.add(idx + 1)
        elif "crisp-disable" in line: active = True
        elif "crisp-enable" in line: active = False
        if active: dis.add(idx)
    return dis

def analyze(raw_text, strict=False, venue="general", select=None, ignore=None, max_findings=20):
    dis = _disabled_lines(raw_text)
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

    a_pats = (ZH_A + EN_A) if lang == "mixed" else (ZH_A if lang == "zh" else EN_A)
    b_pats = (ZH_B + EN_B) if lang == "mixed" else (ZH_B if lang == "zh" else EN_B)
    a_hits, b_hits, x_hits = [], [], []

    def _scan(pats, tier, out):
        for cre, tag, lbl in pats:
            if tag in skip or (select and tag not in select): continue
            for m in cre.finditer(prose):
                ln = prose.count("\n", 0, m.start()) + 1
                if ln not in dis:
                    out.append({"tier": tier, "id": tag, "rule": lbl, "line": ln, "match": m.group(0)[:60]})

    _scan(a_pats, "A", a_hits); _scan(b_pats, "B", b_hits)
    if "emoji-heading" not in skip and (not select or "emoji-heading" in select):
        for ln, h in headings:
            if ln not in dis and EMOJI_RE.search(h):
                a_hits.append({"tier": "A", "id": "emoji-heading", "rule": "装饰性Emoji标题", "line": ln, "match": h[:50]})
    meta_matches = list(META_RE.finditer(prose))
    if len(meta_matches) >= 2 and "meta-narration" not in skip:
        for m in meta_matches:
            ln = prose.count("\n", 0, m.start()) + 1
            if ln not in dis: b_hits.append({"tier": "B", "id": "meta-narration", "rule": "元叙事自述(>=2处)", "line": ln, "match": m.group(0)[:50]})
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
    return {
        "version": VERSION, "lang": lang, "venue": venue, "chars": char_count, "sentences": len(sents),
        "avg_sentence_len": avg_len, "sentence_len_cv": cv, "em_dashes": em_dashes,
        "ai_risk_score": risk, "human_score": max(0, 100 - risk), "band": band, "pass": risk < threshold,
        "fingerprint": fp, "tier_A_hits": a_hits[:max_findings], "tier_B_hits": b_hits[:max_findings],
        "tier_C_structure_notes": c_notes, "tier_X_vetoed_no_penalty": x_hits,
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

def run_sync(save=False):
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cands = [os.path.join(base, "references/upstream-sources.json"), os.path.expanduser("~/.claude/skills/crisp/references/upstream-sources.json")]
    src = next((p for p in cands if os.path.exists(p)), None)
    if not src: print("未找到 upstream-sources.json", file=sys.stderr); return 2
    state = os.path.expanduser("~/.aistack/de-ai-upstream-state.json")
    cfg = json.load(open(src, encoding="utf-8"))
    prev = json.load(open(state, encoding="utf-8")) if os.path.exists(state) else {}
    curr, updates = {}, 0
    hdrs = {"User-Agent": "crisp-sync/0.2", "Accept": "application/vnd.github+json"}
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok: hdrs["Authorization"] = f"Bearer {tok}"
    for item in cfg["upstreams"]:
        repo = item["repo"]
        try:
            req = urllib.request.Request(f"https://api.github.com/repos/{repo}/commits?per_page=1", headers=hdrs)
            c = json.loads(urllib.request.urlopen(req, timeout=10).read().decode("utf-8"))[0]
            info = {"sha": c["sha"][:7], "date": c["commit"]["committer"]["date"][:10], "msg": c["commit"]["message"].splitlines()[0][:72]}
            curr[repo] = info
            old = prev.get(repo, {}).get("sha")
            tag = "INIT" if not old else ("NEW!" if old != info["sha"] else "SYNC")
            updates += (tag == "NEW!")
            print(f"  [{tag:4}] {repo:<38} {info['sha']} ({info['date']}) {info['msg']}")
        except Exception as e:
            print(f"  [ERR ] {repo:<38} {e}")
            if repo in prev: curr[repo] = prev[repo]
    if save or not os.path.exists(state):
        os.makedirs(os.path.dirname(state), exist_ok=True)
        json.dump(curr, open(state, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"已更新基线: {state}")
    else:
        print(f"发现 {updates} 个上游有更新。" if updates else "全部上游与基线一致。")
    return 0

def main():
    ap = argparse.ArgumentParser(description=f"清辞 Crisp v{VERSION} 统一 L1 引擎")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--venue", default="general", choices=["general", "academic", "tech", "social", "fiction", "news", "copy"])
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--guard", action="store_true")
    ap.add_argument("--sync", action="store_true")
    ap.add_argument("--save", action="store_true")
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
    if args.sync: sys.exit(run_sync(save=args.save))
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
