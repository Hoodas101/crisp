#!/usr/bin/env python3
"""Crisp v0.2.0 10-Persona + Adversarial --compare Regression Suite."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import crisp


class TestCrisp10Personas(unittest.TestCase):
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

    def test_inline_disable(self):
        r = crisp.analyze("<!-- crisp-disable-next-line -->\n在当今数字化时代，总而言之这是一把双刃剑。\n正文非常干净。")
        self.assertEqual(r["ai_risk_score"], 0)

    def test_heavy_zh_ai_regression(self):
        r = crisp.analyze("在数字化浪潮席卷全球的今天，AI写作的本质并不是简单的效率替代，而是对内容生产力范式的深层赋能。值得注意的是，技术本身是一把双刃剑。总而言之，唯有守住人的温度，方能行稳致远。")
        self.assertGreaterEqual(r["ai_risk_score"], 80)

    def test_adversarial_compare(self):
        cases = [
            ("营收下降 -3.2%，最多覆盖 60% 的门店。", "营收变化 3.2%，覆盖 60% 的门店。"),
            ("负责人说：「这件事谁拍板？」", "负责人说：「这件事到底谁拍板？」"),
            ("该问题被认为可能与内存泄漏有关，原因尚未确认。", "该问题导致内存泄漏，原因已经明确。"),
            ("The script reads legacy_orders and writes to https://a.com.", "The script reads old_orders and writes to https://a.com and https://evil.com."),
        ]
        for orig, new in cases:
            c = crisp.compare_fidelity(orig, new)
            self.assertFalse(c["fidelity_ok"], f"Expected fidelity failure for: {orig} -> {new}")


if __name__ == "__main__":
    unittest.main()
