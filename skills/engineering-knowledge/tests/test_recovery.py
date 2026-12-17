"""Fault-inject between durable state changes, then restart through the public CLI."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE / "scripts"), str(HERE / "evals")]
import changes
import events
import observer
from workflow import Exercise, SID, conversation

TEXT = "## 当前判断\n\n不同订单也会竞争同一份库存。\n"
NOTE = "资源竞争.md"


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        ex = self.ex = Exercise(Path(folder.name).resolve())
        ex.init()
        for turn in "abc":
            ex.rows.extend(conversation(ex.project, turn, "合成问题", "合成回答"))
            ex.observe(turn)
        ex.save()
        self.args = ex.root, ex.vault, SID, ["a", "b"]
        self.cfg = observer.read_config(ex.root)
        self.scopes = observer.active_scopes(ex.root, self.cfg)
        self.process("read", "a", "b")

    def process(self, action, *turns, code="OK"):
        args = SimpleNamespace(action=action, session=SID, turns=turns, duplicate=False,
                               tokens=None, elapsed_ms=None, code=code)
        return observer.process(args, self.ex.root, self.cfg, self.scopes, time.monotonic())

    def crash_cli(self, phase, *args):
        # Exercise actual process death: no finally blocks, no automatic temp cleanup.
        harness = r"""
import os, sys, json
from pathlib import Path
phase, script = sys.argv[1:3]
sys.path.insert(0, str(Path(script).parent))
import observer
link, replace = os.link, os.replace
def stop_link(src, dest):
    note = Path(dest).suffix == ".md"
    if note and phase == "intent":
        os._exit(71)
    link(src, dest)
    if (note and phase == "published") or (Path(dest).parent.name == "receipts" and phase == "receipt"):
        os._exit(71)
def stop_replace(src, dest):
    replace(src, dest)
    if (phase == "verified" and Path(dest).parent.name == "changes" and
            "verified" in json.loads(Path(dest).read_bytes())["plan"]):
        os._exit(71)
os.link, os.replace = stop_link, stop_replace
sys.argv = sys.argv[2:]
raise SystemExit(observer.main())
"""
        action, *rest = args
        child = subprocess.run([sys.executable, "-B", "-X", "utf8", "-c", harness,
                                phase, HERE / "scripts/observer.py", action, self.ex.root, SID,
                                "a", "b", *rest], input=TEXT.encode(), capture_output=True, timeout=30)
        self.assertEqual(child.returncode, 71, child.stderr)

    def test_process_death_during_note_publication(self):
        ex = self.ex
        changes.prepare(*self.args, [NOTE])
        self.crash_cli("intent", "write", "--note", NOTE)
        self.assertFalse((ex.notes / NOTE).exists())
        self.crash_cli("published", "write", "--note", NOTE)
        self.assertEqual(ex.cli("resume", SID, "a", "b")["state"], "READY")
        self.assertEqual(ex.cli("finish", SID, "a", "b", "--code", "OK")["added"], 1)
        self.assertFalse(list(ex.notes.glob("*.tmp")))
        self.assertEqual((ex.notes / NOTE).stat().st_nlink, 1)

    def test_process_death_after_sealing(self):
        self.start()
        self.crash_cli("verified", "finish", "--code", "OK")
        self.assertEqual(self.ex.cli("maintain")["recovered"], 1)
        self.assertEqual(self.ex.cli("pending", "--idle", "0")["pending"], 1)

    def test_process_death_between_receipt_link_and_unlink(self):
        self.start()
        self.crash_cli("receipt", "finish", "--code", "OK")
        ex = self.ex
        self.assertEqual(ex.cli("maintain")["recovered"], 1)
        self.assertEqual(ex.cli("maintain")["recovered"], 0)
        self.assertEqual(ex.cli("doctor")["checks"]["verified_writes"], 1)
        self.assertFalse(list((ex.root / "receipts").glob("*.tmp")))
        self.assertEqual(ex.cli("pending", "--idle", "0")["items"][0]["turn_ids"], ["c"])

    def start(self, *more):
        changes.prepare(*self.args, [NOTE, *more])
        changes.write(*self.args, NOTE, TEXT)

    def interrupt(self, stop="b"):
        original = events.publish

        def publish(path, data):
            if path.parent.name == "receipts" and path.name == events.key(SID, stop):
                raise OSError("simulated crash")
            return original(path, data)

        with patch.object(events, "publish", side_effect=publish), self.assertRaises(OSError):
            self.process("finish", "a", "b")

    def test_rc_verified_retry_guides_recovery_without_consuming_other_turns(self):
        ex = self.ex
        self.start()
        self.interrupt()
        stale = ex.cli("finish", SID, "a", "b", "--code", "OK")
        self.assertTrue(stale["stale"])
        self.assertEqual(stale["next"], "recover")
        retry = ex.cli("finish", SID, "b", "--code", "OK", error=True)
        self.assertEqual((retry["error"], retry["next"]), ("VERIFIED", "recover"))
        self.assertEqual(ex.cli("pending", "--idle", "0")["pending"], 2)
        self.assertEqual(ex.cli("recover", SID)["confirmed"], 1)
        self.assertNotIn("next", ex.cli("finish", SID, "b", "--code", "OK"))
        self.assertEqual(ex.cli("pending", "--idle", "0")["items"][0]["turn_ids"], ["c"])

    def test_rc_verified_before_first_receipt_can_recover_without_source(self):
        self.start()
        self.interrupt("a")
        self.ex.path.unlink()
        result = self.ex.cli("finish", SID, "a", "b", "--code", "OK", error=True)
        self.assertEqual(result.get("next"), "recover")
        self.assertEqual(self.ex.cli("recover", SID)["confirmed"], 2)

    def test_partial_receipts_recover_once_leave_new_turn(self):
        ex = self.ex
        self.start()
        self.interrupt()
        self.assertEqual(ex.cli("resume", SID, "b", "c")["turn_ids"], ["b"])
        self.assertEqual(ex.cli("resume", SID, "a", "b")["state"], "VERIFIED")
        self.assertEqual(ex.cli("recover", SID)["confirmed"], 1)
        self.assertEqual(ex.cli("recover", SID)["confirmed"], 0)
        self.assertTrue(ex.cli("finish", SID, "a", "b", "--code", "OK")["stale"])
        self.assertEqual(ex.cli("pending", "--idle", "0")["items"][0]["turn_ids"], ["c"])
        self.assertEqual(ex.cli("status")["health"]["stages"]["capture"]["counts"]["checked_added"], 1)
        ex.cli("read", SID, "c")
        ex.cli("prepare", SID, "c", "--note", "新经验.md")

    def test_maintain_repairs_before_receipt_expiry(self):
        ex = self.ex
        self.start()
        self.interrupt()
        p = ex.root / "receipts" / events.key(SID, "a")
        os.utime(p, (1, 1))
        self.assertEqual(ex.cli("maintain")["recovered"], 1)
        self.assertEqual(ex.cli("pending", "--idle", "0")["pending"], 1)
        self.assertFalse(list((ex.root / "changes").iterdir()))

    def test_failure_after_final_receipt_before_cleanup(self):
        self.start()
        with patch.object(Path, "unlink", autospec=True, side_effect=self.unlink_except_plan):
            with self.assertRaises(OSError):
                self.process("finish", "a", "b")
        ex = self.ex
        self.assertEqual(ex.cli("maintain")["recovered"], 1)
        self.assertEqual(ex.cli("maintain")["recovered"], 0)
        self.assertEqual(ex.cli("status")["health"]["stages"]["capture"]["counts"]["checked_added"], 1)

    original_unlink = staticmethod(Path.unlink)

    def unlink_except_plan(self, path, *args, **kwargs):
        if path.parent.name == "changes" and path.suffix == ".json":
            raise OSError("interrupted cleanup")
        return self.original_unlink(path, *args, **kwargs)

    def test_changed_marker_prevents_consumption_after_seal(self):
        self.start()
        self.interrupt("a")
        ex = self.ex
        path = ex.root / "pending" / events.key(SID, "b")
        row = json.loads(path.read_bytes())
        row["time"] += 1
        path.write_text(json.dumps(row), encoding="utf8")
        ex.cli("recover", SID, error=True)
        self.assertEqual(ex.cli("maintain")["blocked"], 1)
        self.assertEqual(ex.cli("pending", "--idle", "0")["pending"], 3)

    def test_restart_exposes_targets_without_note_bodies(self):
        ex = self.ex
        self.start("第二篇.md")
        info = ex.cli("resume", SID, "a", "b", "c")
        self.assertEqual({r["note"]: r["state"] for r in info["targets"]},
                         {NOTE: "WRITTEN", "第二篇.md": "PENDING"})
        self.assertNotIn("不同订单", str(info))
        for code in ("FAILED", "BLOCKED", "RETRY", "NO_SOURCE"):
            self.assertTrue(self.process("finish", "a", "b", code=code)["has_plan"])
        ex.cli("write", SID, "a", "b", "--note", "第二篇.md", data=TEXT + "\n第二个判断")
        self.assertEqual(ex.cli("finish", SID, "a", "b", "--code", "OK")["added"], 2)
        for file in (ex.root / "logs").glob("*"):
            self.assertNotIn(NOTE.encode(), file.read_bytes())

    def test_regenerated_text_allowed_only_if_no_publication(self):
        changes.prepare(*self.args, [NOTE])
        with patch.object(os, "link", side_effect=OSError), self.assertRaises(OSError):
            changes.write(*self.args, NOTE, TEXT)
        self.assertEqual(self.ex.cli("resume", SID, "a", "b")["targets"][0]["state"], "PENDING")
        self.ex.cli("write", SID, "a", "b", "--note", NOTE, data=TEXT + "新措辞")
        self.assertRaises(ValueError, changes.write, *self.args, NOTE, TEXT)
        self.assertEqual(self.process("finish", "a", "b")["added"], 1)

    def test_legacy_partial_needs_explicit_recovery(self):
        ex = self.ex
        self.start()
        path = next((ex.root / "changes").glob("*.json"))
        plan = json.loads(path.read_bytes())["plan"]
        for item in plan["notes"].values():
            item.pop("note", None)
            item.pop("published", None)
        path.write_text(json.dumps(changes._envelope(plan)), encoding="utf8")
        events.acknowledge(ex.root, self.scopes, SID, ["a"])
        self.assertEqual(ex.cli("resume", SID, "b")["state"], "LEGACY_PARTIAL")
        ex.cli("recover", SID, error=True)
        self.assertEqual(ex.cli("recover", SID, "--legacy")["confirmed"], 1)
        self.assertEqual(ex.cli("pending", "--idle", "0")["pending"], 1)

    def test_old_unlocated_discard_does_not_consume_new_turn(self):
        ex = self.ex
        ex.observe("old", transcript_path=None)
        ex.cli("discard", SID, "old", error=True)
        ex.cli("discard", SID, "old", "a", "--confirm", error=True)
        self.assertEqual(ex.cli("discard", SID, "old", "--confirm")["discarded"], 1)
        self.assertEqual(ex.cli("pending", "--idle", "0")["pending"], 3)

    def test_interrupted_link_publication_repaired_only_for_known_pair(self):
        self.start()
        ex = self.ex
        plan = changes._load(ex.root, SID)
        item = next(iter(plan["notes"].values()))
        target = ex.notes / NOTE
        temp = changes._staging(target, item)
        os.link(target, temp)
        self.assertEqual(ex.cli("resume", SID, "a", "b")["targets"][0]["state"], "LINKED")
        self.interrupt()
        self.assertFalse(temp.exists())
        receipt = ex.root / "receipts" / events.key(SID, "a")
        temp = receipt.with_name(".pub-" + receipt.name + "-example.tmp")
        os.link(receipt, temp)
        self.assertEqual(ex.cli("maintain")["recovered"], 1)
        self.assertFalse(temp.exists())

    def test_blocked_external_change_and_explicit_release_preserve_files(self):
        self.start()
        self.interrupt()
        ex = self.ex
        note = ex.notes / NOTE
        note.write_bytes(b"new personal text")
        self.assertEqual(ex.cli("maintain")["blocked"], 1)
        self.assertEqual(ex.cli("doctor")["checks"]["plans"], 1)
        ex.cli("release", SID, error=True)
        self.assertEqual(ex.cli("release", SID, "--confirm")["already_confirmed"], 1)
        self.assertEqual(ex.cli("pending", "--idle", "0")["pending"], 2)
        self.assertEqual(note.read_bytes(), b"new personal text")
        self.assertFalse(ex.cli("doctor")["checks"]["verified_writes"])

    def test_no_leaking_rejected_text_in_diagnostics(self):
        ex = self.ex
        changes.prepare(*self.args, [NOTE])
        result = ex.cli("write", SID, "a", "b", "--note", NOTE,
                        data=TEXT + "https://internal.invalid/NEVER-COPY", error=True)
        self.assertEqual(result["reason"], "URL_REVIEW")
        self.assertNotIn("NEVER-COPY", str(result))
        self.assertFalse((ex.notes / NOTE).exists())

    def test_scope_revocation_blocks_automatic_recovery(self):
        self.start()
        self.interrupt()
        ex = self.ex
        config = {**self.cfg, "scopes": []}
        (ex.root / "config.json").write_text(json.dumps(config), encoding="utf8")
        self.assertEqual(ex.cli("maintain")["blocked"], 1)
        self.assertEqual(ex.cli("status")["queue"]["unavailable"], 2)
        self.assertEqual(ex.cli("doctor")["state"], "CHECK_REQUIRED")
        self.assertEqual(ex.cli("doctor")["checks"]["verified_writes"], 0)
