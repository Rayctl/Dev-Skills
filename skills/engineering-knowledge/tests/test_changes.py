import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import changes


TEXT = "---\nstatus: 已验证\n---\n# 示例\n\n## 当前判断\n\n同一请求重试前，需要确认重复执行的影响。\n"


class ChangeTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.root = base / "runtime"
        self.root.mkdir()
        self.vault = base / "vault"
        self.folder = self.vault / "经验"
        self.folder.mkdir(parents=True)
        self.sid = "secret-session"
        self.turns = ["private-turn", "second"]
        self.args = self.root, self.vault, self.sid, self.turns
        self.note = "请求重试.md"
        self.path = self.folder / self.note

    def test_exact_targets_are_rechecked_and_replay_is_idempotent(self):
        (self.folder / "子").mkdir()
        self.path.write_text("## 当前判断\n\n旧结论", encoding="utf8")
        other = "子/并发.md"
        targets = [other, self.note]
        self.assertEqual(changes.prepare(*self.args, targets)["prepared"], 2)
        changes.write(*self.args, self.note, TEXT)
        self.assertRaises(ValueError, changes.verify, *self.args)
        self.assertTrue(changes.prepare(*self.args, targets)["resumed"])
        self.assertFalse(changes.write(*self.args, self.note, TEXT)["written"])
        changes.write(*self.args, other, TEXT)
        (self.folder / "手写.md").write_bytes(b"\xff")
        self.assertEqual(changes.verify(*self.args), {"added": 1, "updated": 1})
        manifest = next((self.root / "changes").iterdir())
        persisted = str(json.loads(manifest.read_bytes()))
        self.assertIn(self.note, persisted)
        self.assertIn(other, persisted)
        for secret in (self.sid, *self.turns, TEXT, "runtime", "vault/"):
            self.assertNotIn(secret, persisted)
        self.path.write_text(TEXT + "外部改动", encoding="utf8")
        self.assertRaises(ValueError, changes.verify, *self.args)
        self.assertRaises(ValueError, changes.write, *self.args, self.note, TEXT)
        self.assertRaises(ValueError, changes.cancel, self.root, self.sid, self.turns)

    def test_no_claim_for_external_edits_or_noop(self):
        self.path.write_bytes(TEXT.encode())
        changes.prepare(*self.args, [self.note])
        self.assertRaises(ValueError, changes.write, *self.args, self.note, TEXT)
        self.assertRaises(ValueError, changes.write, *self.args, "孤立.md", TEXT)
        self.path.write_bytes((TEXT + "用户手改").encode())
        changes.prepare(*self.args, [self.note])
        self.assertRaises(ValueError, changes.write, *self.args, self.note, TEXT + "新增")
        self.assertRaises(ValueError, changes.verify, *self.args)
        self.assertIn("用户手改", self.path.read_text(encoding="utf8"))

    def test_plan_claims_and_cancellation(self):
        self.assertRaises(ValueError, changes.verify, *self.args)
        changes.prepare(*self.args, [self.note])
        root, vault, sid, turns = self.args
        self.assertTrue(changes.has_plan(root, sid, ["second", "new"]))
        self.assertFalse(changes.has_plan(root, sid, ["new"]))
        self.assertEqual(changes.resume(root, sid, turns + ["new"]), turns)
        self.assertRaises(ValueError, changes.prepare, root, vault, sid, ["second"], [self.note])
        self.assertRaises(ValueError, changes.cancel, root, sid, ["second"])
        self.assertRaises(ValueError, changes.prepare, *self.args, ["另.md"])
        self.assertTrue(changes.cancel(root, sid, turns)["cancelled"])
        self.assertEqual(changes.resume(root, sid, turns), [])

    def test_failed_publication_does_not_credit_same_text_elsewhere(self):
        changes.prepare(*self.args, [self.note])
        with patch.object(os, "link", side_effect=FileExistsError):
            self.assertRaises(FileExistsError, changes.write, *self.args, self.note, TEXT)
        self.path.write_bytes(TEXT.encode())
        self.assertRaises(ValueError, changes.verify, *self.args)
        self.assertRaises(ValueError, changes.cancel, self.root, self.sid, self.turns)

    def test_retry_after_interrupted_publication(self):
        changes.prepare(*self.args, [self.note])
        with patch.object(os, "link", side_effect=OSError):
            self.assertRaises(OSError, changes.write, *self.args, self.note, TEXT)
        self.assertTrue(changes.write(*self.args, self.note, TEXT)["written"])
        state = json.loads(next((self.root / "changes").iterdir()).read_bytes())
        token = next(iter(state["plan"]["notes"].values()))["token"]
        os.link(self.path, self.folder / (".ek-" + token + ".tmp"))
        self.assertEqual(changes.verify(*self.args), {"added": 1, "updated": 0})
        self.assertEqual(self.path.stat().st_nlink, 1)
        changes.cleanup(self.root, self.sid, self.turns)
        self.assertRaises(ValueError, changes.verify, *self.args)

    def test_corrupt_plan_cannot_release_turns(self):
        changes.prepare(*self.args, [self.note])
        path = next((self.root / "changes").iterdir())
        state = json.loads(path.read_bytes())
        state["plan"]["turns"].pop()
        path.write_text(json.dumps(state), encoding="utf8")
        self.assertRaises(ValueError, changes.has_plan, self.root, self.sid, self.turns)

    def test_only_fully_acknowledged_orphan_is_cleaned_on_next_session_batch(self):
        changes.prepare(*self.args, [self.note])
        changes.write(*self.args, self.note, TEXT)
        self.assertEqual(changes.verify(*self.args)["added"], 1)
        state = json.loads(next((self.root / "changes").iterdir()).read_bytes())
        receipts = self.root / "receipts"
        receipts.mkdir(exist_ok=True)
        a, b = state["plan"]["turns"]
        (receipts / (a + ".json")).write_bytes(b"{}")
        self.assertTrue(changes.has_plan(self.root, self.sid, self.turns))
        (receipts / (b + ".json")).write_bytes(b"{}")
        self.assertEqual(changes.resume(self.root, self.sid, ["next"]), [])
        self.assertFalse(list((self.root / "changes").iterdir()))

    def test_invalid_and_sensitive_content_cannot_publish(self):
        self.assertRaises(ValueError, changes.prepare, *self.args, ["Token=sample.md"])
        changes.prepare(*self.args, [self.note])
        for text in ("", "仅有原文", "## 当前判断\n", TEXT + "\n## 旧观点\n\npassword=private"):
            self.assertRaises(ValueError, changes.write, *self.args, self.note, text)
        self.assertFalse(list(self.folder.iterdir()))

    def test_hard_link_added_after_publication_blocks_verification(self):
        changes.prepare(*self.args, [self.note])
        changes.write(*self.args, self.note, TEXT)
        os.link(self.path, self.vault / "other.md")
        self.assertRaises(ValueError, changes.verify, *self.args)
        self.assertEqual(self.path.stat().st_nlink, 2)

    def test_unsafe_target_and_parent_rejected(self):
        for name in ("../x.md", r"a\..\x.md", "/x.md", "C:x.md", "x:ads.md", "x.txt",
                     "NUL.md", "./x.md", ".git/x.md", "x.md."):
            self.assertRaises(ValueError, changes.prepare, *self.args, [name])
        other = self.vault / "outside.md"
        other.write_bytes(TEXT.encode())
        os.link(other, self.path)
        self.assertRaises(ValueError, changes.prepare, *self.args, [self.note])
        link = self.folder / "redirect"
        try:
            link.symlink_to(self.vault, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                raise
            import _winapi
            _winapi.CreateJunction(str(self.vault), str(link))
        self.assertRaises(ValueError, changes.prepare, *self.args, ["redirect/outside.md"])


if __name__ == "__main__":
    unittest.main()
