"""Synthetic local files and a temporary checkout. No network or external pushes."""
import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import backup
import observer
import knowledge
import telemetry


class BackupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.vault, self.root, self.repo = [base / v for v in ("vault", "runtime", "checkout")]
        observer.init_runtime(self.root, self.vault, [], "normal", create=True)
        self.note = self.vault / "经验" / "判断.md"
        self.note.write_bytes("第一条\n".encode())
        (self.vault / "首页.md").write_bytes(b"index")
        (self.vault / "photo.png").write_bytes(b"image")
        (self.vault / ".obsidian").mkdir()
        (self.vault / ".obsidian" / "private.md").write_bytes(b"hidden")

    def configure(self):
        def git(*args):
            subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True)
        self.repo.mkdir()
        git("init", "-b", "main")
        git("config", "user.name", "Test")
        git("config", "user.email", "example@users.noreply.github.com")
        git("config", "commit.gpgSign", "false")
        git("commit", "--allow-empty", "-m", "base")
        git("remote", "add", "origin", "git@github.com:example/test.git")
        git("update-ref", "refs/remotes/origin/main", "HEAD")
        git("branch", "--set-upstream-to=origin/main")
        for key in ("guard", "check_visibility"):
            p = patch.object(backup, key)
            setattr(self, key, p.start())
            self.addCleanup(p.stop)
        self.base = backup.git({"repo": str(self.repo)}, "rev-parse", "HEAD")
        self.guard.return_value = self.base
        args = SimpleNamespace(repo=self.repo, guard=Path(__file__).resolve(), folder="notes/个人",
                               branch="main", github="example/test", scope="vault", confirm_private=True)
        self.pin = backup.configure(self.root, args)["pin"]
        self.cfg = backup.read_json(self.root / "backup.json")

    def prepare(self):
        return backup.prepare(self.root, self.cfg, self.pin, write=True)

    def test_hidden_files_and_scopes(self):
        self.assertEqual(set(backup.snapshot(self.vault, "vault")), {"首页.md", "经验/判断.md"})
        self.assertEqual(set(backup.snapshot(self.vault, "notes")), {"经验/判断.md"})

    def test_content_outside_the_index_is_checked(self):
        self.note.write_text("## 当前判断\n可用\n## 历史\npassword=synthetic", encoding="utf8")
        with self.assertRaises(knowledge.Sensitive):
            backup.snapshot(self.vault, "notes")

    def test_links_and_unsafe_destinations(self):
        os.link(self.note, self.vault / "copy.md")
        with self.assertRaises(backup.Blocked):
            backup.snapshot(self.vault, "vault")
        for name in ("../vault", "/tmp", ".git", "a/./b", "D:/dir", "a\\b", "a//b"):
            with self.assertRaises(backup.Blocked):
                backup.components(name)

    def test_pinned_target_and_dirty_or_active_stop(self):
        self.configure()
        self.cfg["folder"] = "elsewhere"
        with self.assertRaisesRegex(backup.Blocked, "BINDING_CHANGED"):
            self.prepare()
        self.cfg["folder"] = "notes/个人"
        (self.repo / "stray.md").write_bytes(b"outside")
        with self.assertRaisesRegex(backup.Blocked, "CHECKOUT_CHANGED"):
            self.prepare()
        (self.repo / "stray.md").unlink()
        (self.root / "changes" / "active.json").write_bytes(b"{}")
        with self.assertRaisesRegex(backup.Blocked, "WRITER_ACTIVE"):
            self.prepare()

    def test_personal_identity_is_bound_and_company_email_blocks(self):
        self.configure()
        backup.git(self.cfg, "config", "user.email", "worker@company.invalid")
        with self.assertRaisesRegex(backup.Blocked, "IDENTITY_NOT_PRIVATE"):
            self.prepare()
        self.assertEqual(backup.git(self.cfg, "rev-parse", "HEAD"), self.base)
        backup.git(self.cfg, "config", "user.email", "changed@users.noreply.github.com")
        with self.assertRaisesRegex(backup.Blocked, "IDENTITY_CHANGED"):
            self.prepare()

    def test_unverified_push_and_recovery(self):
        self.configure()
        plan = self.prepare()
        self.assertTrue(plan["pending"])
        dest = self.repo / "notes/个人/经验/判断.md"
        self.assertEqual(dest.read_bytes(), self.note.read_bytes())
        self.assertEqual(self.prepare()["head"], plan["head"])
        self.note.unlink()
        with self.assertRaisesRegex(backup.Blocked, "PENDING_CHANGED"):
            self.prepare()
        self.guard.return_value = plan["head"]
        self.assertFalse(self.prepare()["pending"])
        self.assertTrue(dest.exists())
        self.note.write_bytes(b"updated")
        self.assertEqual(self.prepare()["changes"], 1)
        self.assertEqual(dest.read_bytes(), b"updated")

    def test_verify_is_mandatory_and_remote_must_match(self):
        self.configure()
        plan = self.prepare()
        self.guard.return_value = "0" * 40
        with patch.object(backup, "git", wraps=backup.git) as g:
            with self.assertRaisesRegex(backup.Blocked, "REMOTE_CHANGED"):
                backup.send(self.root, self.cfg, self.pin, plan)
            self.assertFalse(any("push" in c.args for c in g.call_args_list))
        with patch.object(backup, "git", return_value="wrong"), patch.object(backup, "check_target"):
            with self.assertRaisesRegex(backup.Blocked, "UNVERIFIED"):
                backup.send(self.root, self.cfg, self.pin, dict(plan, pending=False))
        self.assertIn("pending", backup.read_json(backup.state_path(self.root)))

    def test_public_and_unknown_visibility_block(self):
        from urllib.error import HTTPError
        with patch("urllib.request.build_opener") as opener:
            call = opener.return_value.open
            with self.assertRaisesRegex(backup.Blocked, "PUBLIC_ACCESS"):
                backup.check_visibility("example/test")
            for code in (403, 404, 500, 401):
                call.side_effect = HTTPError("test", code, "", {}, io.BytesIO(b""))
                with self.assertRaisesRegex(backup.Blocked, "VISIBILITY_UNKNOWN"):
                    backup.check_visibility("example/test")

    def test_guard_does_not_accept_unrelated_remote(self):
        self.configure()
        backup.git(self.cfg, "remote", "set-url", "--push", "origin", "git@github.com:other/test.git")
        with self.assertRaisesRegex(backup.Blocked, "WRONG_REMOTE"):
            self.prepare()

    def test_backup_report_independent_of_external_sync(self):
        telemetry.record(self.root, "sync", code="OK")
        with patch.object(sys, "argv", ["backup", "run", str(self.root), "--pin", "missing"]):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(backup.main(), 1)
        stages = telemetry.health(self.root)["stages"]
        self.assertEqual(stages["sync"]["last_code"], "OK")
        self.assertEqual(stages["backup"]["last_code"], "BLOCKED")
