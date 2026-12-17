import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "evals"))
sys.path.insert(0, str(HERE / "scripts"))
import events
import source
from workflow import Exercise, SID, SECRET, conversation, frame, simulate


class SourceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        ex = self.ex = Exercise(self.base)
        ex.init()
        ex.rows.extend(conversation(ex.project, "hidden", SECRET, SECRET))
        ex.rows.extend(conversation(ex.project, "t", "问", "答"))
        ex.save()
        ex.observe("t")
        self.scopes = {events.scope_hash(ex.project)}
        self.paths = events.live_paths(ex.root, self.scopes, SID, ["t"])

    def fetch(self, **kwargs):
        return source.fetch(self.ex.root, self.ex.sessions, self.paths, self.scopes, **kwargs)

    def test_modern_and_legacy_exact_selection(self):
        self.assertEqual(self.fetch(), [{"turn_id": "t", "user": ["问"], "assistant": "答"}])
        self.ex.rows[-3] = frame("event_msg", type="user_message", message="问")
        self.ex.save()
        self.assertEqual(self.fetch(require_read=True)[0]["user"], ["问"])
        self.ex.rows[-1]["payload"]["last_agent_message"] = "changed"
        self.ex.save()
        with self.assertRaises(source.Unavailable):
            self.fetch(require_read=True)

    def test_unavailable_input_never_yields_partial_content(self):
        ex = self.ex
        original = json.dumps(ex.rows)
        for index, fields in [(0, {"id": "other"}), (0, {"cwd": str(ex.vault)}),
                              (-4, {"turn_id": "hidden"}), (-4, {"cwd": str(ex.vault)}),
                              (-3, {"thread_id": "hidden"}), (-3, {"turn_id": "hidden"}),
                              (-3, {"item": {"type": "UserMessage", "content": [{"type": "image"}]}}),
                              (-1, {"turn_id": "hidden"}), (-1, {"type": "turn_aborted"}),
                              (-1, {"last_agent_message": "x" * source.MAX_TEXT})]:
            ex.rows = json.loads(original)
            ex.rows[index]["payload"].update(fields)
            ex.save()
            with self.assertRaises(source.Unavailable):
                self.fetch()
        for tail in [[], [frame("event_msg", type="thread_rolled_back")],
                     conversation(ex.project, "t", "不可混入", "不可混入")]:
            ex.rows = json.loads(original) + tail if tail else json.loads(original)[:-1]
            ex.save()
            with self.assertRaises(source.Unavailable):
                self.fetch()
        self.assertFalse((ex.root / "access").exists())

    @unittest.skipUnless(os.name == "nt", "Windows extended local path syntax")
    def test_rc_resumed_windows_turn_keeps_locator(self):
        ex = self.ex
        extended = "\\\\?\\" + str(ex.path)
        ex.rows.extend(conversation(ex.project, "second", "第二轮", "下一条"))
        ex.save()
        ex.observe("second", transcript_path=extended)
        checks = ex.cli("doctor", "--probe", SID, "t", "second")["checks"]
        self.assertEqual((checks["unlocated"], checks["probe"]), (0, "OK"))
        self.assertEqual(ex.cli("read", SID, "second")["items"],
                         [{"turn_id": "second", "user": ["第二轮"], "assistant": "下一条"}])
        self.assertEqual(ex.cli("finish", SID, "second", "--code", "SKIPPED")["confirmed"], 1)
        self.assertEqual(ex.cli("pending", "--idle", "0")["items"][0]["turn_ids"], ["t"])

    def test_rc_prefix_never_expands_session_access(self):
        ex = self.ex
        prefix = "\\\\?\\"
        for path in (prefix + "UNC\\host\\share\\" + ex.path.name,
                     prefix + "GLOBALROOT\\Device\\" + ex.path.name,
                     "\\\\.\\" + str(ex.path), prefix + str(ex.project / ex.path.name),
                     prefix + str(ex.path.with_name(ex.path.name.replace("-case.", "-other."))),
                     prefix + str(ex.path.parent / ".." / ex.path.parent.name / ex.path.name),
                     prefix + str(ex.path) + ":other"):
            with self.subTest(value=path):
                self.assertIsNone(source.locator(ex.sessions, SID, path))

    def test_untrusted_locator_and_links(self):
        ex = self.ex
        for value in (None, str(ex.path.name), str(ex.project / ex.path.name),
                      str(ex.path).replace(SID, "unknown"), str(ex.path).replace("2026-01", "2025-01")):
            self.assertIsNone(source.locator(ex.sessions, SID, value))
        os.link(ex.path, self.base / "other")
        with self.assertRaises(source.Unavailable):
            self.fetch()
        os.link(self.paths[0], self.base / "untrusted")
        self.assertEqual(ex.cli("status")["queue"]["unavailable"], 1)

    def test_doctor_probe_does_not_authorize_writes(self):
        ex = self.ex
        hook = self.base / "hooks.json"
        hook.write_text(json.dumps(ex.cli("hook-config")), encoding="utf-8")
        status = ex.cli("doctor", "--hooks-file", hook, "--probe", SID, "t")
        self.assertEqual(status["checks"]["hook_config"], "MATCH")
        self.assertEqual(status["checks"]["probe"], "OK")
        self.assertEqual(status["state"], "UNVERIFIED")
        self.assertNotIn("问", str(status))
        ex.cli("prepare", SID, "t", "--note", "sample.md", error=True)
        ex.cli("finish", SID, "t", "--code", "SKIPPED", error=True)
        self.assertEqual(ex.cli("pending")["pending"], 1)
        ex.cli("read", SID, "t")
        self.assertEqual(ex.cli("finish", SID, "t", "--code", "SKIPPED")["confirmed"], 1)
        self.assertEqual(ex.cli("read", SID, "t", error=True)["error"], "INVALID")

    def test_invalid_stop_and_retained_missing_source(self):
        ex = self.ex
        ex.observe(None)
        self.assertEqual(ex.cli("doctor")["checks"]["hook"], "INVALID")
        ex.observe("extra", transcript_path=None)
        self.assertEqual(ex.cli("doctor")["checks"]["hook"], "NO_SOURCE")
        self.assertEqual(ex.cli("read", SID, "extra", error=True)["error"], "NO_SOURCE")
        self.assertEqual(ex.cli("pending")["pending"], 2)
        ex.cli("read", SID, "t", "extra", error=True)
        for p in ex.root.rglob("*"):
            if p.is_file() and p.name != "config.json":
                self.assertNotIn(SECRET.encode(), p.read_bytes())
                self.assertNotIn(b"rollout-", p.read_bytes())

    def test_empty_setup_and_manual_mode(self):
        other = self.base / "manual"
        other.mkdir()
        ex = Exercise(other)
        self.assertEqual(ex.cli("setup", ex.vault)["doctor"]["state"], "MANUAL")
        self.assertTrue(ex.notes.is_dir())
        self.assertEqual(ex.cli("setup", ex.vault, error=True)["error"], "INVALID")
        link = other / "linked"
        os.link(ex.root / "config.json", link)
        self.assertEqual(ex.cli("doctor", error=True)["error"], "INVALID")

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(simulate(Path(tmp).resolve())["notes"], 1)
