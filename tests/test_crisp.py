#!/usr/bin/env python3
"""Crisp v0.3.0 Regression Suite: 11 Personas, 25-Domain Rules, Structure Guard, Perturbation & Version Consistency."""
import json, os, re, sys, unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import crisp


class TestCrispSuite(unittest.TestCase):
    def test_version_consistency(self):
        ver = crisp.VERSION
        with open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8") as f:
            skill_md = f.read()
        self.assertIn(f'version: "{ver}"', skill_md)
        self.assertIn(f"v{ver}", skill_md)
        for doc in ("README.md", "README_EN.md"):
            with open(os.path.join(ROOT, doc), encoding="utf-8") as f:
                txt = f.read()
            self.assertIn(f"`v{ver}`", txt, f"{doc} missing `v{ver}`")
        with open(os.path.join(ROOT, "references", "upstream-sources.json"), encoding="utf-8") as f:
            meta = json.load(f)
        self.assertEqual(meta["version"], ver)

    def test_p01_everyday_short_informal(self):
        r = crisp.analyze("今天加班到10:30才回家，顺便说一句，换句话说就是明天不想早起了，哈哈。")
        self.assertLessEqual(r["ai_risk_score"], 15)

    def test_p02_editor_tilde_fence_and_emdash(self):
        text = "这段文字里只用了一个破折号——而已。\n~~~~markdown\n在当今数字化时代，总而言之这是一把双刃剑。\n~~~~\n真正正文很干净，没有问题。"
        r = crisp.analyze(text)
        self.assertEqual(r["ai_risk_score"], 0)
        self.assertEqual(r["em_dashes"], 1)

    def test_p03_news_clean(self):
        r = crisp.analyze("据称第三季度营收下降 -3.2%，最多覆盖 60% 的试点门店。负责人表示：「这件事谁拍板？我们尚未确认。」", venue="news")
        self.assertEqual(r["ai_risk_score"], 0)

    def test_p04_social_emoji_heading(self):
        r = crisp.analyze("## 🔥 周末咖啡店实测\n\n点了两杯澳白，一共 68 块。**注意：**下午两点后基本没座，建议早点来。", venue="social")
        self.assertEqual(r["ai_risk_score"], 0)

    def test_p05_copywriter_clean_selling_points(self):
        r = crisp.analyze("320克，塞进外套口袋刚刚好。连续录制 4 小时不发烫，4K 60fps 夜景不糊。", venue="copy")
        self.assertEqual(r["ai_risk_score"], 0)

    def test_p06_screenwriter_dialogue_emdash(self):
        r = crisp.analyze("林晚盯着桌上冷掉的茶，没说话。\n陈默：你到底走不走？\n林晚：走——明天一早。", venue="fiction")
        self.assertEqual(r["ai_risk_score"], 0)
        self.assertEqual(r["em_dashes"], 1)
        self.assertNotIn("Claude", r["fingerprint"])

    def test_p07_columnist_ordinal_headings_x_tier(self):
        r = crisp.analyze("## 一、为什么老店活下来了\n柜台像一块被磨亮的旧石头。这意味着什么？\n## 二、搬迁之后的账本\n房租涨了 15%。")
        self.assertEqual(r["ai_risk_score"], 0)
        self.assertGreaterEqual(len(r["tier_X_vetoed_no_penalty"]), 2)

    def test_p08_academic_latex_and_passive(self):
        text = "The model is evaluated on 4 benchmarks [RFC2119] and was trained for 12 epochs.\n\\begin{tabular}{cc}\nIn conclusion & delve into \\\\\n\\end{tabular}"
        r = crisp.analyze(text, venue="academic")
        self.assertEqual(r["ai_risk_score"], 0)

    def test_p09_teacher_ratios_and_ranges(self):
        r = crisp.analyze("课时：20–25 分钟，师生比 1:1 或 3：2。\n目标：掌握立定跳远摆臂动作。\n步骤：先热身 5 分钟，再分组练习。")
        self.assertEqual(r["ai_risk_score"], 0)

    def test_p10_student_curly_apostrophe_and_colon_reveal(self):
        r = crisp.analyze("It’s not just a tool, it’s a revolution. Let’s dive in! The best part: it learns\u200b automatically.")
        self.assertGreaterEqual(r["ai_risk_score"], 50)
        self.assertTrue(all("line" in h for h in r["tier_A_hits"] + r["tier_B_hits"]))

    def test_single_normal_zh_structures_not_penalized(self):
        text = "问题不在于工具不够多，而在于团队没有统一规范。当数据量超过 1 万条时，查询速度会明显变慢。对于新入职的同事来说，先把目录跑通最省时间。"
        r = crisp.analyze(text)
        self.assertEqual(r["ai_risk_score"], 0)
        self.assertEqual(r["band"], "clean")
        self.assertIn("零改动", r["edit_advice"])

    def test_repeated_zh_b_templates_caught(self):
        text = "问题不在于速度，而在于方向。这并非偶然，而是必然结果。当用户打开页面时，当系统开始加载时，延迟就会暴露。"
        r = crisp.analyze(text)
        b_ids = [h["id"] for h in r["tier_B_hits"]]
        self.assertIn("zh-contrast", b_ids)
        self.assertIn("zh-when", b_ids)
        self.assertGreaterEqual(r["ai_risk_score"], 35)

    def test_p11_speech_rhetoric_exempt_and_slop_caught(self):
        clean_speech = "当照相机出现时，人人成了画家；当智能手机出现时，人人成了摄影师。企业AI化不是给我上，而是跟我上。不是增加功能，而是更换底层机制。让我们一起迎接2027年。"
        self.assertEqual(crisp.analyze(clean_speech, venue="speech")["ai_risk_score"], 0)
        slop_speech = "在数字化浪潮席卷全球的今天，值得注意的是，这是一把双刃剑，总而言之要深度赋能高质量发展。"
        self.assertGreaterEqual(crisp.analyze(slop_speech, venue="speech")["ai_risk_score"], 60)

    def test_v030_domain_and_en_rules(self):
        zh_slop = (
            "在历史的长河中，这既是机遇也是挑战，未来可期。"
            "开启AI新纪元，学会爱自己，堪称视觉盛宴，汗水浇灌荣耀，治愈系满满的幸福感。"
            "应当承担社会责任，家人们谁懂啊，绝绝子。"
        )
        r_zh = crisp.analyze(zh_slop)
        zh_ids = {h["id"] for h in r_zh["tier_A_hits"] + r_zh["tier_B_hits"]}
        for expected in ("zh-hist-cliche", "zh-bothsides", "zh-future", "zh-biz-cliche", "zh-psy-cliche", "zh-review-cliche", "zh-sport-cliche", "zh-lifestyle", "zh-moralize", "zh-fakehuman"):
            self.assertIn(expected, zh_ids)
        # zh-longmod must not cross an earlier 的
        clean_latepost = "理想面对市场竞争的态度已经从去年年中的实战增长碾压，调整为今年更务实的单店盈利。"
        self.assertEqual(crisp.analyze(clean_latepost)["ai_risk_score"], 0)
        en_slop = "It's important to note that this plays a crucial role in seamless integration."
        r_en = crisp.analyze(en_slop)
        en_ids = {h["id"] for h in r_en["tier_A_hits"] + r_en["tier_B_hits"]}
        self.assertTrue({"en-throat", "en-role", "en-seamless"}.issubset(en_ids))

    def test_selective_inline_disable_and_unknown_rule(self):
        text = "<!-- crisp-disable-next-line zh-hype -->\n这是一次史诗级升级，我们要全面赋能团队。\n正文正常。"
        r = crisp.analyze(text)
        b_ids = [h["id"] for h in r["tier_B_hits"]]
        self.assertNotIn("zh-hype", b_ids)
        self.assertIn("zh-jargon", b_ids)
        r_warn = crisp.analyze("<!-- crisp-disable-next-line zh-not-a-real-rule -->\n正文干净。")
        self.assertEqual(len(r_warn.get("directive_warnings", [])), 1)

    def test_single_char_perturbation_invariance(self):
        base = "服务员把一只杉木桶砸在桌上，米饭里下一坨熟猪油和一勺酱油，一拌香气就涌上来。"
        base_score = crisp.analyze(base)["ai_risk_score"]
        for ch in ("\u200b", "\u00a0", "\u2019", "\ufeff"):
            perturbed = base[:10] + ch + base[10:]
            self.assertLessEqual(abs(crisp.analyze(perturbed)["ai_risk_score"] - base_score), 5)

    def test_heavy_zh_ai_regression(self):
        r = crisp.analyze("在数字化浪潮席卷全球的今天，AI写作的本质并不是简单的效率替代，而是对内容生产力范式的深层赋能。值得注意的是，技术本身是一把双刃剑。总而言之，唯有守住人的温度，方能行稳致远。")
        self.assertGreaterEqual(r["ai_risk_score"], 80)

    def test_adversarial_compare_and_structure_guard(self):
        cases = [
            ("营收下降 -3.2%，最多覆盖 60% 的门店。", "营收变化 3.2%，覆盖 60% 的门店。"),
            ("负责人说：「这件事谁拍板？」", "负责人说：「这件事到底谁拍板？」"),
            ("该问题被认为可能与内存泄漏有关，原因尚未确认。", "该问题导致内存泄漏，原因已经明确。"),
            ("The script reads legacy_orders and writes to https://a.com.", "The script reads old_orders and writes to https://a.com and https://evil.com."),
            ("## 一、账本 {#ledger}\n\n| 项 | 数 |\n|---|---|\n| A | 1 |\n| B | 2 |", "## 一、账本\n\n| 项 | 数 |\n|---|---|\n| A | 1 |"),
            ("~~~python\nprint(1)\n~~~\n见[文档](https://a.com/doc)", "~~~python\nprint(2)\n~~~\n见[文档](https://a.com/other)"),
        ]
        for orig, new in cases:
            c = crisp.compare_fidelity(orig, new)
            self.assertFalse(c["fidelity_ok"], f"Expected fidelity failure for: {orig} -> {new}")


if __name__ == "__main__":
    unittest.main()
