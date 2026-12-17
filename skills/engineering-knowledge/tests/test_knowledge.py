import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import knowledge


class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.vault = self.work / "vault"
        self.notes = self.vault / "经验"
        self.notes.mkdir(parents=True)
        self.root = self.work / "runtime"
        self.cache = self.root / "indexes/knowledge.jsonl"

    def add(self, name, text):
        path = self.notes / (name + ".md")
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8-sig")
        return path

    def search(self, query):
        return knowledge.search(self.vault, self.root, query)

    def test_legacy_example_and_chinese_question(self):
        self.add("按订单加锁能否单独防止超卖", "同一条订单加锁不保证足量。")
        self.assertEqual(self.search("按订单加锁能否防止超卖")["matched"], 1)
        self.add("何时检索历史经验", "# 何时检索历史经验\n\n日常开发默认不加载笔记，"
                 "主动复盘时先独立作答，再按主题取少量历史证据。\n\n## 取舍\n\n注意遗漏反例。")
        self.add("另一笔记", "# 另一笔记\n\n联系[[何时检索历史经验]]。")
        query = "什么时候应该检索历史经验？"
        result = self.search(query)
        self.assertEqual(result["matched"], 1)
        self.assertEqual(result["items"][0]["title"], "何时检索历史经验")
        self.assertIn("主动复盘", result["items"][0]["summary"])
        self.assertEqual(result["items"][0]["status"], "待验证")
        self.assertEqual(self.search("无关查询")["matched"], 0)
        with self.assertRaises(ValueError):
            self.search("  ")

    def test_chinese_retrieval_baseline(self):
        order, retry = "按订单加锁能否防止超卖", "幂等性"
        self.add(order, "按订单编号加锁无法覆盖不同用户争用同一库存。")
        self.add(retry, "同一请求多次执行只生效一次。")
        self.add("版本控制", "提交前确认变更内容。")
        self.add("如何防止证书过期", "准备提醒。")
        self.add("账务", "库存只是一项表单字段。")
        examples = {
            "库存超卖与幂等控制的关联": {order, retry},
            "订单并发": {order},
            "幂等 超卖": {order, retry},
            "订单锁为什么仍会超卖": {order},
            "相同请求重复执行": {retry},
            "质量控制的方案": set(),
            "如何防止数据泄露": set(),
            "消息积压": set(),
        }
        for query, expected in examples.items():
            with self.subTest(query=query):
                self.assertEqual({r["title"] for r in self.search(query)["items"]}, expected)

    def test_phrase_ranking_and_identifier_boundaries(self):
        self.add("并发更新", "记录变更证据。")
        self.add("窗口", "并发更新需要 CAS 操作。")
        self.add("并发", "竞争窗口。")
        self.add("CASCADE", "Broadcast 格式。")
        self.add("缓存", "Redis 失效，检查 order_id 和 x-request-id。")
        result = self.search("并发更新")
        self.assertEqual([r["title"] for r in result["items"]], ["并发更新", "窗口", "并发"])
        for query in ("cas", "使用CAS", "redis", "ORDER_ID", "x-request-id"):
            with self.subTest(query=query):
                self.assertEqual(self.search(query)["matched"], 1)
        self.assertEqual(self.search("ORDER")["matched"], 0)

    def test_keep_characters_inside_words(self):
        self.add("资源告警", "留意线程池饱和度和队列长度。")
        self.add("无关案例", "今日吃得很饱。")
        self.add("参与者", "明确事务参与方。")
        self.add("目的地", "目的地路由。")
        for q, expected in [("饱和", "资源告警"), ("饱和度", "资源告警"),
                            ("如何避免饱和", "资源告警"), ("参与", "参与者"), ("目的地", "目的地")]:
            with self.subTest(query=q):
                self.assertEqual([r["title"] for r in self.search(q)["items"]], [expected])

    def test_technical_terms_and_public_reference(self):
        doc = "排查 Bearer token 的刷新时机。参考 https://example.com/rfc 的规范。"
        knowledge.check_sensitive(doc)
        knowledge.check_sensitive("参阅 https://www.rfc-editor.org/rfc/rfc6750.html#section-2")
        knowledge.check_sensitive("Bearer Token过期时如何处理")
        self.add("认证", "## 当前判断\n\n" + doc)
        self.assertEqual(self.search("刷新时机")["matched"], 1)
        self.assertNotIn("https://", self.cache.read_text(encoding="utf-8"))
        for danger in ("Bearer token.abcd", "Bearer token_123", "Bearer ABC123", "Authorization: Bearer xyz",
                       "https://example.com@internal.invalid/", "https://user:pass@example.com",
                       "https://example.com/rfc?token=abc", "https://example.com:9000",
                       "https://example.com.evil/rfc", "https://localhost/path", "https://10.0.0.1",
                       "https://example.com/rfc%3Ffoo", "https://internal.invalid", "https://service.corp"):
            with self.subTest(danger=danger), self.assertRaises(ValueError):
                knowledge.check_sensitive(danger)

    def test_full_explicit_section_and_short_output(self):
        path = self.add("验证", "# 验证\n\n## 当前判断\n\n" + "摘要" * 60 +
                        "读写隔离。\n\n核对事务边界。[[关联笔记]]\n<!--隐藏标记-->\n%%草稿%%\n"
                        "### 历史\n旧版说明。\n~~~\n## 当前判断\n伪造标题\n~~~\n")
        public = knowledge.validate_note(path)
        self.assertEqual(len(public["summary"]), 95)
        for query in ("事务边界", "读写隔离"):
            self.assertEqual(self.search(query)["items"], [public])
        data = self.cache.read_text(encoding="utf-8")
        for hidden in ("旧版说明", "关联笔记", "隐藏标记", "草稿", "伪造标题", "历史"):
            self.assertNotIn(hidden, data)
        self.assertEqual(set(public), {"title", "status", "summary"})
        self.assertIsNone(knowledge.validate_note(self.add("旧记录", "---\nstatus: 已否定\n---\n作废")))

    def test_sensitive_content_beyond_summary_is_not_cached(self):
        examples = ["路径在 /home/demo/key", "api_key=MARKER", "https://internal.invalid",
                    "token: MARKER", "demo@example.org", "Bearer MARKER", "password=MARKER"]
        for i, text in enumerate(examples):
            with self.subTest(i=i):
                note = self.add(str(i), "## 当前结论\n\n" + "正常" * 60 + "\n\n" + text)
                with self.assertRaises(ValueError):
                    knowledge.validate_note(note)
        result = self.search("正常")
        self.assertEqual((result["indexed"], result["failed"]), (0, len(examples)))
        data = self.cache.read_text(encoding="utf-8")
        self.assertFalse(any(example in data for example in examples))

    def test_rc_technical_punctuation_and_adjacent_han(self):
        for phrase in ("Bearer token, API key 轮换", "Use Bearer token. Then refresh it.",
                       "Use Bearer token.", "Bearer token; refresh on expiry."):
            with self.subTest(phrase=phrase):
                knowledge.check_sensitive(phrase)
        self.add("规范", "## 当前判断\n\n参考 https://example.com/rfc的规范和刷新建议。")
        result = self.search("刷新建议")
        self.assertEqual(result["failed"], 0)
        self.assertIn("的规范和刷新建议", result["items"][0]["summary"])
        self.assertNotIn("https://", self.cache.read_text(encoding="utf-8"))

    def test_rc_technical_boundaries_still_reject_secrets(self):
        for text in ("Bearer token.abc", "Bearer token.ABC.def", "Bearer token_live",
                     "Bearer token=secret", "Bearer token-9", "Bearer token/123",
                     "https://example.com假站点.org", "https://example.com/rfc的规范?x=1",
                     "https://example.com/rfc中文@host", "https://example.com:7000/文档",
                     "https://example.com.evil/rfc的规范", "https://internal.invalid/文档"):
            with self.subTest(value=text), self.assertRaises(knowledge.Sensitive):
                knowledge.check_sensitive(text)

    def test_status_and_revision(self):
        self.add("网络/超时", "---\nstatus: 已验证\n---\n# 超时\n\n直接重试。\n\n"
                 "## 当前判断\n\n历史判断。\n\n## 当前判断\n\n核查幂等能力。"
                 "\n\n## 历史\n\n所有接口直接重试。")
        self.add("旧建议", "---\nstatus: '已否定'\n---\n所有接口直接重试。")
        self.add("旧版笔记", "# 旧版\n\n直接重试。\n\n## 后续修正\n\n先确认状态。")
        result = self.search("幂等")
        self.assertEqual(result["items"],
                         [{"title": "超时", "summary": "核查幂等能力。", "status": "已验证"}])
        self.assertEqual(result["skipped"], 1)
        self.assertEqual(self.search("直接重试")["items"], [])
        self.assertEqual(self.search("旧版笔记")["items"][0]["summary"], "先确认状态。")
        self.assertNotIn("历史判断", self.cache.read_text(encoding="utf-8"))

    def test_cache_changes_and_corruption(self):
        path = self.add("笔记", "总结外部调用。")
        report = knowledge.rebuild(self.vault, self.root)
        self.assertEqual(report["bytes"], self.cache.stat().st_size)
        with patch.object(knowledge, "_extract", side_effect=AssertionError):
            self.assertEqual(self.search("调用")["matched"], 1)
        self.cache.write_bytes(b"partial")
        self.assertEqual(self.search("调用")["matched"], 1)
        self.cache.write_bytes(self.cache.read_bytes()[:-5])
        self.assertEqual(self.search("调用")["matched"], 1)
        header, data = self.cache.read_bytes().split(b"\n", 1)
        incomplete = json.loads(header)
        incomplete.pop("skipped")
        self.cache.write_bytes(json.dumps(incomplete).encode() + b"\n" + data)
        self.assertEqual(self.search("调用")["matched"], 1)
        path.write_text("资源分配", encoding="utf-8")
        self.assertEqual(self.search("调用")["matched"], 0)
        self.assertEqual(self.search("资源")["matched"], 1)
        path.unlink()
        self.assertEqual(self.search("资源")["indexed"], 0)

    def test_old_cache_schema_is_rebuilt(self):
        self.add("当前", "## 当前判断\n\n首段。\n\n搜索尾段。")
        knowledge.rebuild(self.vault, self.root)
        header, data = self.cache.read_bytes().split(b"\n", 1)
        meta = json.loads(header)
        meta.pop("schema")
        self.cache.write_bytes(json.dumps(meta).encode() + b"\n" + data)
        with patch.object(knowledge, "_extract", wraps=knowledge._extract) as extract:
            self.assertEqual(self.search("尾段")["matched"], 1)
            extract.assert_called_once()

    def test_malformed_notes_are_isolated(self):
        self.add("示例", "正常判断。")
        self.add("坏编码", "").write_bytes(b"\xff\xff")
        self.add("空判断", "---\nstatus: 已观察\n---\n# 空判断")
        self.add("坏元数据", "---\nstatus: 未知\n---\n# 坏元数据\n\n忽略")
        self.add("截断", "---\nstatus: 待验证")
        self.add("内部路径", r"配置文件在 C:\Users\operator\internal.txt")
        result = self.search("正常判断")
        self.assertEqual((result["matched"], result["failed"]), (1, 5))
        self.assertNotIn("internal.txt", self.cache.read_text(encoding="utf-8"))
        self.assertNotIn(str(self.work), self.cache.read_text(encoding="utf-8"))

    def test_missing_notes_and_overlapping_runtime(self):
        with self.assertRaises(ValueError):
            knowledge.rebuild(self.vault, self.notes / "inside")
        self.notes.rmdir()
        with self.assertRaises((OSError, ValueError)):
            self.search("资源")
        self.assertFalse(self.cache.exists())

    def test_results_are_bounded(self):
        for i in range(8):
            self.add("主题" + str(i), "摘要" * 100 + "藏在正文\n\n更多正文。")
        result = self.search("主题 摘要")
        self.assertEqual(result["matched"], 3)
        self.assertTrue(all(len(r["summary"]) <= 95 for r in result["items"]))
        self.assertNotIn("正文", self.cache.read_text(encoding="utf-8"))
        self.assertNotIn(str(self.work), json.dumps(result, ensure_ascii=False))

    def test_links_are_not_followed(self):
        private = self.work / "private"
        private.mkdir()
        file = private / "private.md"
        file.write_text("外部内容", encoding="utf-8")
        if sys.platform == "win32":
            # This also works when Windows doesn't grant symbolic link creation.
            from _winapi import CreateJunction
            CreateJunction(str(private), str(self.notes / "other"))
            self.assertEqual(self.search("外部内容")["skipped"], 1)
        else:
            (self.notes / "link.md").symlink_to(file)
            (self.notes / "other").symlink_to(private, target_is_directory=True)
            self.assertEqual(self.search("外部内容")["skipped"], 2)
        self.assertNotIn("外部内容", self.cache.read_text(encoding="utf-8"))

    def test_link_count_changes_invalidate_index(self):
        note = self.add("样例", "部分内容")
        self.assertEqual(self.search("部分内容")["matched"], 1)
        os.link(note, self.work / "outside.md")
        with self.assertRaises(ValueError):
            knowledge.validate_note(note)
        result = self.search("部分内容")
        self.assertEqual((result["skipped"], result["matched"]), (1, 0))
        self.assertNotIn("部分内容", self.cache.read_text(encoding="utf-8"))

    def test_hard_link_cache_rejected_for_load_and_refresh(self):
        self.cache.parent.mkdir(parents=True)
        outside = self.work / "outside.txt"
        outside.write_text("marker", encoding="utf-8")
        os.link(outside, self.cache)
        with self.assertRaises(ValueError):
            self.search("主题")
        with self.assertRaises(ValueError):
            knowledge.rebuild(self.vault, self.root)
        self.assertTrue(outside.samefile(self.cache))
        self.assertEqual(outside.read_text(encoding="utf-8"), "marker")


if __name__ == "__main__":
    unittest.main()
