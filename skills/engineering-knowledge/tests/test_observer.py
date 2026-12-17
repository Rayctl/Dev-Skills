import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import events
import observer


class ObserverTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.root = base / "运行状态"
        self.scope = base / "项目"
        self.vault = base / "资料"
        self.scope.mkdir()
        (self.vault / "经验").mkdir(parents=True)
        self.call("init", self.vault, "--scope", self.scope)

    def command(self, action, *args):
        return [sys.executable, "-B", str(SCRIPTS / "observer.py"), action, self.root, *args]

    def call(self, action, *args, raw=b"", expected=0):
        r = subprocess.run(self.command(action, *args), input=raw, capture_output=True, timeout=20)
        self.assertEqual(r.returncode, expected, r.stderr)
        return json.loads(r.stdout) if r.stdout else None

    def event(self, sid, turn, scope=None):
        return dict(session_id=sid, turn_id=turn, hook_event_name="Stop",
                    cwd=str(scope or self.scope), last_assistant_message="private-answer-388")

    def send(self, sid, turn, scope=None):
        return self.call("observe", raw=json.dumps(self.event(sid, turn, scope)).encode())

    def test_scoped_concurrent_hooks_and_redaction(self):
        sub = self.scope / "sub"
        sub.mkdir()
        self.send("ignore", "t0", sub)
        children = [subprocess.Popen(self.command("observe"), stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(5)]
        for i, child in enumerate(children):
            child.stdin.write(json.dumps(self.event(f"sid-{i}", "t1")).encode())
            child.stdin.flush()
            child.stdin.close()
            child.stdin = None
        for child in children:
            self.assertEqual(child.communicate(timeout=30), (b"", b""))
            self.assertEqual(child.returncode, 0)
        self.assertEqual(len(self.call("pending", "--idle", "0")["items"]), 5)
        self.assertFalse(self.call("pending")["items"])
        self.assertEqual(self.call("status")["queue"]["pending"], 5)
        for p in self.root.rglob("*"):
            if p.is_file():
                data = p.read_bytes()
                self.assertNotIn(b"private-answer-388", data)
                self.assertNotIn(b"ignore", data)
                if p.parent.name != "pending":
                    self.assertNotIn(b"sid-0", data)

    def test_turn_scope_and_replay_after_confirmation(self):
        self.send("s", "old", self.vault)
        self.send("s", "a")
        self.send("s", "a")
        first = self.call("pending", "--idle", "0")["items"][0]
        self.assertEqual(first, {"session_id": "s", "turn_ids": ["a"]})
        self.send("s", "b")
        self.call("finish", "s", "a", "--code", "OK", "--added", "1", expected=2)
        self.call("finish", "s", "a", "--code", "OK", expected=1)
        self.assertEqual(self.call("finish", "s", "a", "--code", "PRIVACY")["confirmed"], 1)
        self.send("s", "a")
        self.assertTrue(self.call("finish", "s", "a", "--code", "OK")["stale"])
        self.assertEqual(self.call("pending", "--idle", "0")["items"][0]["turn_ids"], ["b"])

    def test_privacy_and_work_in_progress(self):
        self.send("s", "t")
        self.assertTrue(self.call("finish", "s", "t", "--code", "NO_SOURCE")["retained"])
        self.assertEqual(self.call("status")["queue"]["pending"], 1)
        self.call("finish", "s", "t", "--code", "PRIVACY", "--added", "1", expected=2)
        self.assertEqual(self.call("finish", "s", "t", "--code", "PRIVACY")["confirmed"], 1)
        before = self.call("status")["health"]
        self.assertTrue(self.call("finish", "s", "t", "--code", "FAILED")["stale"])
        self.assertEqual(self.call("status")["health"], before)
        self.assertEqual(self.call("status")["queue"]["pending"], 0)

    def test_unreadable_and_later_jobs_not_starved(self):
        scope = {events.scope_hash(self.scope)}
        for i in range(11):
            events.observe(self.root, scope, self.event(f"s{i:02}", "t"))
        (self.root / "pending" / "broken.json").write_text("?", encoding="utf-8")
        first = self.call("pending", "--idle", "0")
        self.assertEqual(len(first["items"]), 10)
        self.assertEqual(first["unavailable"], 1)
        tail = self.call("pending", "--idle", "0", "--after", first["after"])
        self.assertEqual(tail["items"][0]["session_id"], "s10")
        self.assertIsNone(tail["after"])

    def test_no_write_on_reinit_or_scope_revocation(self):
        self.call("init", self.vault, expected=1)
        self.send("s", "a")
        config_path = self.root / "config.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        config["scopes"] = []
        config_path.write_text(json.dumps(config), encoding="utf-8")
        self.assertFalse(self.call("pending", "--idle", "0")["items"])
        self.call("finish", "s", "a", "--code", "OK", expected=1)
        self.assertEqual(self.call("status")["queue"]["unavailable"], 1)

    def test_redirected_scope_and_overlapping_vault(self):
        target = self.scope.parent / "unapproved"
        self.scope.rename(target)
        try:
            self.scope.symlink_to(target, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                raise
            import _winapi
            _winapi.CreateJunction(str(target), str(self.scope))
        self.send("s", "t", target)
        status = self.call("status")
        self.assertEqual(status["active_scopes"], 0)
        self.assertEqual(status["queue"]["pending"], 0)
        with self.assertRaises(ValueError):
            observer.init_runtime(self.root.parent / "new", self.vault, [self.vault], "normal")

    def test_runtime_inside_repo_is_refused_with_fixed_hint(self):
        repo = self.root.parent / "private-example"
        (repo / ".git").mkdir(parents=True)
        self.root = repo / "runtime"
        r = subprocess.run(self.command("init", self.vault), capture_output=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("Git", json.loads(r.stderr)["hint"])
        self.assertNotIn(b"private-example", r.stderr)
        self.assertFalse(self.root.exists())

    def test_logging_failure_independent_of_queue(self):
        with patch.object(observer.telemetry, "record", side_effect=OSError):
            observer.metrics(self.root, "hook", time.monotonic())
        logs = self.root / "logs"
        if logs.exists():
            logs.rename(self.root / "old-logs")
        logs.write_text("not a directory", encoding="utf-8")
        self.send("s", "t")
        self.assertEqual(self.call("finish", "s", "t", "--code", "PRIVACY")["confirmed"], 1)
        self.assertEqual(self.call("status")["queue"]["pending"], 0)
        self.assertTrue(logs.is_file())

    def test_bad_input_never_stops_work_or_copies_message(self):
        self.call("observe", raw=b"bad")
        self.send("s", "../unsafe")
        self.assertEqual(self.call("status")["queue"]["pending"], 0)

    def test_expired_receipts_only(self):
        scopes = {events.scope_hash(self.scope)}
        events.observe(self.root, scopes, self.event("s", "t"))
        events.acknowledge(self.root, scopes, "s", ["t"])
        other = self.root / "receipts" / "user.json"
        other.touch()
        with patch.object(events.time, "time", return_value=time.time() + 31 * 86400):
            self.assertEqual(events.maintain(self.root), 1)
        self.assertTrue(other.exists())

    def test_mode_change_stops_writing_and_report_is_content_free(self):
        self.call("mode", "silent")
        files = list((self.root / "logs").glob("*.jsonl"))
        before = [f.read_bytes() for f in files]
        self.send("secret-thread", "t")
        self.call("finish", "secret-thread", "t", "--code", "PRIVACY")
        self.assertEqual([f.read_bytes() for f in (self.root / "logs").glob("*.jsonl")], before)
        report = subprocess.check_output(self.command("report")).decode()
        self.assertIn("silent", report)
        self.assertIn("更新 0", report)
        self.assertIn("隐私排除 1", report)
        self.assertNotIn("secret-thread", report)
        self.call("mode", "debug")
        self.assertIn(b'"attempts"', list((self.root / "logs").glob("*.jsonl"))[-1].read_bytes())

    def test_unknown_external_duration_not_in_averages(self):
        for sid, extra in (("s1", []), ("s2", ["--elapsed-ms","150"]), ("s3", ["--elapsed-ms","250"])):
            self.send(sid, "turn")
            self.call("finish", sid, "turn", "--code", "PRIVACY", *extra)
        stage = self.call("status")["health"]["stages"]["capture"]
        self.assertEqual((stage["duration_samples"], stage["duration_sum_ms"]), (2,400))
        self.assertIn("平均 200.0 ms", subprocess.check_output(self.command("report")).decode())

    def test_end_to_end_current_judgment(self):
        path = self.vault / "经验" / "资源竞争.md"
        path.write_text("---\nstatus: 待验证\n---\n# 资源竞争\n\n## 当前判断\n\n按订单加锁不能单独防止超卖。\n"
                        "\n## 旧观点\n\n总是无条件重试。\n", encoding="utf-8")
        self.assertEqual(self.call("index")["indexed"], 1)
        self.assertIn("超卖", self.call("search", "资源竞争")["items"][0]["summary"])
        self.assertFalse(self.call("search", "总是无条件重试")["items"])
        self.assertFalse(self.call("sync-result", "--code", "SKIPPED")["executes_git"])
        self.assertIn("expired_receipts", self.call("maintain"))


if __name__ == "__main__":
    unittest.main()
