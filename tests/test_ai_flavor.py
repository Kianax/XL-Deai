#!/usr/bin/env python3
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "ai_flavor.py"
spec = importlib.util.spec_from_file_location("ai_flavor", SCRIPT)
ai = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ai)


class AiFlavorTests(unittest.TestCase):
    def test_all_rule_patterns_compile(self):
        import re
        self.assertEqual(len(ai.RULES), 42)
        for rule in ai.RULES.values():
            for pattern in rule.get("patterns", []):
                re.compile(pattern, re.I)

    def test_humanizer_union_covers_every_pattern(self):
        mapping = ai.RULES_DOC["fusion_source"]["mapping"]
        self.assertEqual(len(mapping), 26)
        for index in range(1, 27):
            self.assertIn(f"§{index}", mapping)
        targets = set()
        for value in mapping.values():
            targets.update(value.split("+"))
        self.assertTrue(targets <= set(ai.RULES), targets - set(ai.RULES))

    def test_imperative_negation_becomes_candidate(self):
        text = "官方下载页是 codebuddy.cn/work/。别去第三方站找安装包，来源不对，后面登录和权限全说不清。"
        report = ai.scan_text(text, genre="nonfiction")
        r18 = next(rule for rule in report["rules"] if rule["id"] == "R18")
        self.assertEqual(len(r18["evidence"]), 1)
        self.assertFalse(r18["evidence"][0]["automatic"])
        self.assertEqual(report["assessment"]["rules"]["R18"]["score"], 0)

    def test_concrete_warning_is_not_a_candidate(self):
        text = "别动，警察在楼下。"
        report = ai.scan_text(text, genre="fiction")
        r18 = next(rule for rule in report["rules"] if rule["id"] == "R18")
        self.assertEqual(len(r18["evidence"]), 0)

    def test_self_annotation_opener_is_auto(self):
        text = "最后一句实话。一句话能说完的任务，不值得开它。"
        report = ai.scan_text(text, genre="nonfiction")
        r17 = next(rule for rule in report["rules"] if rule["id"] == "R17")
        self.assertTrue(r17["evidence"])
        self.assertTrue(r17["evidence"][0]["automatic"])
        self.assertGreaterEqual(report["assessment"]["rules"]["R17"]["score"], 1)

    def test_self_annotation_inside_sentence_is_not_auto(self):
        text = "他跟我说实话的时候，手一直在抖。"
        report = ai.scan_text(text, genre="fiction")
        r17 = next(rule for rule in report["rules"] if rule["id"] == "R17")
        self.assertFalse(any(e["automatic"] for e in r17["evidence"]))

    def test_repeated_closing_line_is_confirmed(self):
        text = "\n".join([
            "缓存减少了重复包装的开销。",
            "这才是真正的胜利。",
            "重试掩盖了短暂故障。",
            "这才是真正的胜利。",
            "日志补齐了缺失的链路。",
        ])
        report = ai.scan_text(text, genre="nonfiction")
        r19 = next(rule for rule in report["rules"] if rule["id"] == "R19")
        kinds = {e["kind"] for e in r19["evidence"]}
        self.assertIn("repeated-closing", kinds)
        self.assertTrue(r19["evidence"][0]["automatic"])

    def test_same_subject_run_is_candidate(self):
        text = "他把门推开。他看见桌上有一封信。他没有立刻去拿。"
        report = ai.scan_text(text, genre="fiction")
        r21 = next(rule for rule in report["rules"] if rule["id"] == "R21")
        self.assertEqual(len(r21["evidence"]), 1)
        self.assertFalse(r21["evidence"][0]["automatic"])

    def test_bold_label_list_is_confirmed(self):
        text = "\n".join([
            "更新说明",
            "- **体验**：界面换了新样子。",
            "- **性能**：加载速度变快。",
            "- **安全**：加了端到端加密。",
        ])
        report = ai.scan_text(text, genre="nonfiction")
        r27 = next(rule for rule in report["rules"] if rule["id"] == "R27")
        self.assertTrue(any(e["kind"] == "bold-label-list" for e in r27["evidence"]))

    def test_english_hyphen_density_needs_copula(self):
        bad = "The team is cross-functional. The report is high-quality. The method is data-driven. " * 6
        report = ai.scan_text(bad, genre="general")
        r31 = next(rule for rule in report["rules"] if rule["id"] == "R31")
        self.assertTrue(any(e["kind"] == "hyphen-density" for e in r31["evidence"]))
        quiet = "中文为主的一小段说明文字，里面只出现 cross-functional 一个词。"
        report = ai.scan_text(quiet, genre="general")
        r31 = next(rule for rule in report["rules"] if rule["id"] == "R31")
        self.assertFalse(r31["evidence"])

    def test_three_short_paragraphs_stay_candidate(self):
        text = "\n".join(["他停下。", "她没有回头。", "风还在吹。"])
        report = ai.scan_text(text, genre="fiction")
        r19 = next(rule for rule in report["rules"] if rule["id"] == "R19")
        choppy = [e for e in r19["evidence"] if e["kind"].startswith("choppy")]
        self.assertEqual(len(choppy), 1)
        self.assertFalse(choppy[0]["automatic"])

    def test_normal_short_text_has_zero_score(self):
        text = "昨晚我把钥匙落在店里。今早回去取，门锁着，老板还没来。我在台阶上坐了十分钟，后来隔壁阿姨把他的电话给了我。"
        report = ai.scan_text(text, genre="fiction")
        self.assertEqual(report["assessment"]["score"], 0)
        self.assertEqual(report["assessment"]["level"], "无明显")
        self.assertTrue(report["assessment"]["finalized"])

    def test_template_density_is_scored(self):
        text = "\n".join([
            "他攥紧拳头。", "她指节发白。", "他后背发凉。",
            "她眸光微沉。", "他喉结滚动了一下。", "她深吸一口气。",
        ])
        report = ai.scan_text(text, genre="fiction")
        r06 = report["assessment"]["rules"]["R06"]
        self.assertEqual(r06["confirmed_occurrences"], 6)
        self.assertEqual(r06["coefficient"], 3)
        self.assertEqual(r06["score"], 9)

    def test_semantic_candidate_is_pending_not_scored(self):
        text = "这不是下雨，而是天在下雨。他走进院子，收起伞。"
        report = ai.scan_text(text, genre="general")
        r01 = next(rule for rule in report["rules"] if rule["id"] == "R01")
        self.assertEqual(len(r01["evidence"]), 1)
        self.assertFalse(r01["evidence"][0]["automatic"])
        self.assertEqual(report["assessment"]["rules"]["R01"]["score"], 0)
        self.assertFalse(report["assessment"]["finalized"])

    def test_confirmation_changes_score(self):
        text = "这不是下雨，而是天在下雨。他走进院子，收起伞。"
        report = ai.scan_text(text, genre="general")
        candidate = next(rule for rule in report["rules"] if rule["id"] == "R01")["evidence"][0]
        rejected = ai.assess(report, {candidate["id"]: {"status": "rejected"}})
        self.assertTrue(rejected["finalized"])
        self.assertEqual(rejected["score"], 0)
        confirmed = ai.assess(report, {candidate["id"]: {"status": "confirmed"}})
        self.assertEqual(confirmed["rules"]["R01"]["score"], 3)
        self.assertEqual(confirmed["level"], "无明显")

    def test_five_equal_sentences_trigger_rhythm(self):
        text = "他慢慢走向门口。她慢慢走向窗口。他慢慢回到桌边。她慢慢回到椅边。他慢慢看向墙角。"
        report = ai.scan_text(text, genre="fiction")
        kinds = [e["kind"] for r in report["rules"] if r["id"] == "R04" for e in r["evidence"]]
        self.assertIn("sentence-window", kinds)

    def test_code_heading_and_url_are_masked(self):
        text = "---\ntitle: 赋能\n---\n# 值得注意的是\n```python\nx = '这不是失败，而是成功'\n```\nhttps://example.com/仿佛某种\n正文只有一件普通小事。"
        masked = ai.protected_mask(text)
        self.assertNotIn("赋能", masked)
        self.assertNotIn("这不是失败", masked)
        self.assertNotIn("值得注意的是", masked)
        self.assertNotIn("仿佛某种", masked)
        self.assertIn("普通小事", masked)

    def test_pre_2022_is_not_applicable(self):
        report = ai.scan_text("他攥紧拳头。她指节发白。他后背发凉。", written_before=True)
        self.assertEqual(report["status"], "not_applicable")
        self.assertEqual(report["assessment"]["score"], 0)

    def test_cli_workflow_and_invariants(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = tmp / "source.txt"
            scan = tmp / "scan.json"
            final = tmp / "final.json"
            original = tmp / "original.txt"
            revised = tmp / "revised.txt"
            source.write_text("他攥紧拳头。", encoding="utf-8")
            subprocess.run(["python", str(SCRIPT), "scan", str(source), "--genre", "fiction", "-o", str(scan)], check=True)
            subprocess.run(["python", str(SCRIPT), "finalize", str(scan), "-o", str(final)], check=True)
            data = json.loads(final.read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "final")
            original.write_text("价格是12元。`x=1`", encoding="utf-8")
            revised.write_text("价格面议。", encoding="utf-8")
            result = subprocess.run(["python", str(SCRIPT), "invariants", str(original), str(revised)], check=True, capture_output=True, text=True)
            check = json.loads(result.stdout)
            self.assertFalse(check["passed"])
            self.assertIn("12元", check["groups"]["numbers"]["missing"])
            self.assertIn("`x=1`", check["groups"]["code"]["missing"])
    def test_dialogue_is_not_counted_as_emphasis_quotes(self):
        text = "\n".join(["“好。”", "他说：“走。”", "“为什么？”她问。"] * 4)
        report = ai.scan_text(text, genre="fiction")
        r03 = next(rule for rule in report["rules"] if rule["id"] == "R03")
        self.assertFalse(any(e["kind"] == "emphasis-quotes" for e in r03["evidence"]))

    def test_rewrite_prompt_contains_only_confirmed_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = tmp / "source.txt"
            scan = tmp / "scan.json"
            final = tmp / "final.json"
            prompt = tmp / "rewrite.md"
            source.write_text("他攥紧拳头。她指节发白。他后背发凉。", encoding="utf-8")
            subprocess.run(["python", str(SCRIPT), "scan", str(source), "--genre", "fiction", "-o", str(scan)], check=True)
            subprocess.run(["python", str(SCRIPT), "finalize", str(scan), "-o", str(final)], check=True)
            subprocess.run(["python", str(SCRIPT), "prompt", str(final), "--mode", "rewrite", "-o", str(prompt)], check=True)
            value = prompt.read_text(encoding="utf-8")
            self.assertIn('"id": "R06"', value)
            self.assertIn("只输出完整改写稿", value)
            self.assertIn("改写权限：重构级（structural）", value)

    def test_default_scope_allows_structural_rewrite(self):
        policy = ai.POLICY
        self.assertEqual(policy["default_scope"], "structural")
        self.assertEqual(ai.SCOPES, ["local", "sentence", "structural"])
        structural = policy["scopes"]["structural"]["allow"]
        self.assertTrue(any("段落顺序" in item for item in structural))
        self.assertTrue(any("任意句子" in item for item in structural))

    def test_local_scope_keeps_verbatim_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = tmp / "source.txt"
            scan = tmp / "scan.json"
            final = tmp / "final.json"
            prompt = tmp / "rewrite.md"
            source.write_text("他攥紧拳头。她指节发白。他后背发凉。", encoding="utf-8")
            subprocess.run(["python", str(SCRIPT), "scan", str(source), "--genre", "fiction", "-o", str(scan)], check=True)
            subprocess.run(["python", str(SCRIPT), "finalize", str(scan), "-o", str(final)], check=True)
            subprocess.run(["python", str(SCRIPT), "prompt", str(final), "--mode", "rewrite",
                            "--scope", "local", "-o", str(prompt)], check=True)
            value = prompt.read_text(encoding="utf-8")
            self.assertIn("校对级（local）", value)
            self.assertIn("未命中文字逐字保留", value)
            self.assertNotIn("调整章内段落顺序", value)

    def test_every_rule_has_rewrite_direction(self):
        markers = ("改写", "改成", "重组", "合并", "换")
        for rule in ai.RULES.values():
            blob = " ".join(rule["solutions"])
            self.assertTrue(any(marker in blob for marker in markers), rule["id"])

    def test_criteria_documents_every_rule_and_scope(self):
        text = (ROOT / "references" / "criteria.md").read_text(encoding="utf-8")
        for rid in ai.RULES:
            self.assertIn(rid, text)
        for scope in ai.SCOPES:
            self.assertIn(f"`{scope}`", text)
        self.assertIn("结构改写", text)

    def test_new_quantifiable_rules(self):
        text = (
            "这个方案经过了充分的论证，共 100 次实验验证了它的有效性。这意味着方向正确。\n"
            "他站在门口，声音不大，却不容置疑地说出了那句话。\n"
            "高效的执行能够带来显著的提升。高效的执行能够带来显著的提升。高效的执行能够带来显著的提升。"
        )
        report = ai.scan_text(text, genre="general")
        by_rule = {r["id"]: r for r in report["rules"]}
        self.assertTrue(any("共 1" in e["match"] for e in by_rule["R32"]["evidence"]))
        self.assertTrue(any(e["kind"] == "repetition" for e in by_rule["R34"]["evidence"]))
        self.assertTrue(any("声音不大" in e["match"] for e in by_rule["R35"]["evidence"]))
        self.assertTrue(any("这意味着" in e["match"] for e in by_rule["R36"]["evidence"]))

    def test_webnovel_baseline_exempts_r19(self):
        short = "他来了。\n她看见了。\n他没说话。\n她也没说话。\n风停了。\n他转身走了。"
        fiction = ai.scan_text(short, genre="fiction")
        webnovel = ai.scan_text(short, genre="webnovel")

        def r19_choppy(report):
            r = next(x for x in report["rules"] if x["id"] == "R19")
            return any(e.get("kind") in ("choppy-run", "choppy-candidate") for e in r["evidence"])

        self.assertTrue(r19_choppy(fiction))
        self.assertFalse(r19_choppy(webnovel))

    def test_r39_only_nonfiction(self):
        text = "该方案彻底解决了这一问题，充分证明其有效性。"
        general = ai.scan_text(text, genre="general")
        nonfiction = ai.scan_text(text, genre="nonfiction")

        def has_r39(report):
            r = next(x for x in report["rules"] if x["id"] == "R39")
            return len(r["evidence"]) > 0

        self.assertFalse(has_r39(general))
        self.assertTrue(has_r39(nonfiction))

    def test_de_le_ratio(self):
        unit = "这个方案的核心的价值的意义的体现是非常的充分的，"
        text = "他说了这句话。" + unit * 30
        report = ai.scan_text(text, genre="general")
        r33 = next(x for x in report["rules"] if x["id"] == "R33")
        self.assertTrue(any(e["kind"] == "de-le-ratio" for e in r33["evidence"]))

    def test_oral_proverb_and_short_tail(self):
        text = (
            "跑任务前先建独立目录，目录选错右边看到的文件就不是你以为那批。一个任务一个目录，免得互相污染。\n"
            "下指令要说清交付格式，说清要表格还是要文档，省事太多。"
        )
        report = ai.scan_text(text, genre="general")
        r20 = next(x for x in report["rules"] if x["id"] == "R20")
        r19 = next(x for x in report["rules"] if x["id"] == "R19")
        self.assertTrue(any("免得" in e["match"] for e in r20["evidence"]))
        tails = [e["excerpt"] for e in r19["evidence"] if e["kind"] == "short-tail"]
        self.assertTrue(any("省事太多" in t for t in tails))
        # 含口语格言词的短句不进 R19，归 R20，避免重复计分
        self.assertFalse(any("免得" in t for t in tails))

    def test_conditional_overmarking(self):
        text = (
            "下指令要说清交付格式，只说整理一下，右侧可能给你个看不懂的半成品。\n"
            "如果只说一句，那么结果会跑偏。只要选错目录，就会看到错误文件。一旦出错，就难以挽回。\n"
            "倘若你忽略这一点，就会白费功夫。"
        )
        report = ai.scan_text(text, genre="general")
        r40 = next(x for x in report["rules"] if x["id"] == "R40")
        self.assertTrue(any(e["kind"] == "conditional-density" for e in r40["evidence"]))
        self.assertTrue(any(e["kind"] == "implicit-conditional" for e in r40["evidence"]))

    def test_isocolon_equal_length_clauses(self):
        hit = ai.scan_text("风掠过回廊，花落在肩头，人立在庭中，心事沉沉。", genre="fiction")
        r41 = next(x for x in hit["rules"] if x["id"] == "R41")
        self.assertTrue(any(e["automatic"] and e["kind"] == "isocolon" for e in r41["evidence"]))
        candidate = ai.scan_text("他走进屋子，她抬起头来，灯还亮着。", genre="fiction")
        r41c = next(x for x in candidate["rules"] if x["id"] == "R41")
        self.assertTrue(any(not e["automatic"] for e in r41c["evidence"]))
        for clean in (
            "晚风很凉。细碎花瓣簌簌往下掉，落了满身，她站在原地，什么也没说。",
            "他说：“你来，我走，灯灭，茶凉。”",
            "桌上摆着苹果、香蕉、橘子、葡萄。",
            "他先检查了门窗，又翻出抽屉里的信件，最后把钥匙交给了楼下等着的警察。",
        ):
            miss = ai.scan_text(clean, genre="fiction")
            r41m = next(x for x in miss["rules"] if x["id"] == "R41")
            self.assertEqual(len(r41m["evidence"]), 0, clean)

    def test_compare_flags_introduced_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            before = ai.scan_text("他握住杯子，手指停了一下。她把窗推开。", genre="fiction")
            after = ai.scan_text("他攥紧拳头。她指节发白。他后背发凉。", genre="fiction")
            left, right, out = tmp / "before.json", tmp / "after.json", tmp / "diff.json"
            left.write_text(json.dumps(before, ensure_ascii=False), encoding="utf-8")
            right.write_text(json.dumps(after, ensure_ascii=False), encoding="utf-8")
            subprocess.run(["python", str(SCRIPT), "compare", str(left), str(right), "-o", str(out)], check=True)
            diff = json.loads(out.read_text(encoding="utf-8"))
            self.assertIn("R06", diff["introduced"])
            self.assertFalse(diff["passed"])


    def test_r42_repeated_imagery_is_auto(self):
        text = "\n".join([
            "药力第二次冲撞心脉时，他听见了一个女子在哭。",
            "哭声极远，隔着雨和山壁传来，细得随时会断。",
            "魂睁开眼问身边的人。",
            "那哭声仍在，贴着破损的心脏。",
            "铁链拖过石面。",
            "雨里那一缕哭声，比先前近了一线。",
            "只有那缕哭声，从谷底缠上来。",
        ])
        report = ai.scan_text(text, genre="fiction")
        r42 = next(x for x in report["rules"] if x["id"] == "R42")
        self.assertTrue(any(e["automatic"] and e["kind"] == "imagery-echo" for e in r42["evidence"]))
        self.assertGreaterEqual(report["assessment"]["rules"]["R42"]["score"], 2)

    def test_r42_single_mention_is_not_flagged(self):
        text = "他推门进来，屋里有一股腥气。桌上摆着两把刀。"
        report = ai.scan_text(text, genre="fiction")
        r42 = next(x for x in report["rules"] if x["id"] == "R42")
        self.assertEqual(len(r42["evidence"]), 0)

    def test_r42_stop_words_are_ignored(self):
        text = "\n".join([
            "他运气冲开穴道。",
            "别运气，心会裂。",
            "魂没有运气驱寒。",
        ])
        report = ai.scan_text(text, genre="fiction")
        r42 = next(x for x in report["rules"] if x["id"] == "R42")
        self.assertEqual(len(r42["evidence"]), 0)

    def test_program_precedence_policy_present(self):
        policy = ai.RULES_DOC["strictness_policy"]["program_precedence"]
        self.assertTrue(policy["relabel_instead_of_reject"])
        self.assertTrue(any("不得因" in item or "不降级" in item for item in policy["model_must_not_reject"]))

    def test_project_identity_is_xl_deai(self):
        report = ai.scan_text("先保存文件，再关闭窗口。", genre="nonfiction")
        self.assertEqual(ai.TOOL_NAME, "XL-Deai")
        self.assertEqual(ai.RULES_DOC["name"], "XL-Deai")
        self.assertEqual(report["tool_name"], "XL-Deai")

    def test_detection_policy_partitions_all_rules(self):
        auto = set(ai.DETECTION_POLICY["auto_rule_ids"])
        mixed = set(ai.DETECTION_POLICY["mixed_rule_ids"])
        review = set(ai.DETECTION_POLICY["review_rule_ids"])
        self.assertEqual((len(auto), len(mixed), len(review)), (14, 14, 14))
        self.assertEqual(auto | mixed | review, set(ai.RULES))
        self.assertFalse(auto & mixed or auto & review or mixed & review)
        self.assertEqual(ai.QUANTITATIVE_RULE_IDS, auto | mixed)
        self.assertEqual(ai.QUALITATIVE_RULE_IDS, mixed | review)

    def test_genre_and_full_qualitative_prompts(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = tmp / "source.txt"
            genre_prompt = tmp / "genre.md"
            scan = tmp / "scan.json"
            review_prompt = tmp / "review.md"
            source.write_text("他走进院子，收起伞。", encoding="utf-8")
            subprocess.run(["python", str(SCRIPT), "genre-prompt", str(source), "-o", str(genre_prompt)], check=True)
            self.assertIn("只判断文本题材", genre_prompt.read_text(encoding="utf-8"))
            subprocess.run(["python", str(SCRIPT), "scan", str(source), "--genre", "fiction", "-o", str(scan)], check=True)
            subprocess.run(["python", str(SCRIPT), "prompt", str(scan), "--mode", "review", "-o", str(review_prompt)], check=True)
            value = review_prompt.read_text(encoding="utf-8")
            self.assertIn("全文定性检查", value)
            self.assertIn('"semantic_reviews"', value)
            self.assertIn('"id": "R14"', value)
            self.assertIn("即使某条规则没有程序候选", value)

    def test_semantic_findings_close_full_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = tmp / "source.txt"
            scan = tmp / "scan.json"
            review = tmp / "review.json"
            final = tmp / "final.json"
            source.write_text("这件事很有价值。", encoding="utf-8")
            subprocess.run(["python", str(SCRIPT), "scan", str(source), "--genre", "general", "-o", str(scan)], check=True)
            semantic_reviews = []
            for rid in sorted(ai.QUALITATIVE_RULE_IDS):
                entry = {"rule_id": rid, "status": "not_detected", "reason": "全文未见该定性问题", "findings": []}
                if rid == "R08":
                    entry = {
                        "rule_id": "R08", "status": "confirmed", "reason": "价值判断没有对象或后果",
                        "findings": [{"match": "这件事很有价值", "excerpt": "这件事很有价值。", "chapter": 0,
                                      "reason": "抽象评价可移到其他主题，原文无具体后果"}],
                    }
                elif rid == "R39":
                    entry["status"] = "not_applicable"
                    entry["reason"] = "general基线未启用声称强度规则"
                semantic_reviews.append(entry)
            review.write_text(json.dumps({"decisions": [], "semantic_reviews": semantic_reviews}, ensure_ascii=False), encoding="utf-8")
            subprocess.run(["python", str(SCRIPT), "finalize", str(scan), "--review", str(review),
                            "--require-semantic-review", "-o", str(final)], check=True)
            data = json.loads(final.read_text(encoding="utf-8"))
            self.assertTrue(data["semantic_review_completed"])
            self.assertEqual(data["assessment"]["qualitative_rules_reviewed"], 28)
            self.assertEqual(data["assessment"]["rules"]["R08"]["score"], 2)
            r08 = next(rule for rule in data["rules"] if rule["id"] == "R08")
            self.assertEqual(r08["evidence"][0]["kind"], "semantic-full-text")

    def test_finalize_rejects_candidate_only_review_when_full_review_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = tmp / "source.txt"
            scan = tmp / "scan.json"
            review = tmp / "review.json"
            final = tmp / "final.json"
            source.write_text("他走进院子。", encoding="utf-8")
            review.write_text(json.dumps({"decisions": []}), encoding="utf-8")
            subprocess.run(["python", str(SCRIPT), "scan", str(source), "-o", str(scan)], check=True)
            result = subprocess.run(["python", str(SCRIPT), "finalize", str(scan), "--review", str(review),
                                     "--require-semantic-review", "-o", str(final)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("定性全文检查缺少", result.stderr)


if __name__ == "__main__":
    unittest.main()
