"""Telemetry black-box tests. Uses only isolated synthetic runtimes."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import telemetry as t


DAY = 86400
T0 = 1767225600  # 2026-01-01 UTC


class Telemetry(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.config = self.root / "config.json"
        self.logs = self.root / "logs"
        self.settings()

    def settings(self, **opts):
        self.config.write_text(json.dumps({"logging": opts}), encoding="utf8")

    def rows(self):
        return [json.loads(line) for f in sorted(self.logs.glob("ek-*.jsonl"))
                for line in f.read_text(encoding="utf8").splitlines()]

    def test_redacts_undeclared_or_non_integer_fields(self):
        self.settings(mode="debug")
        t.record(self.root, "capture", counts={"session_id": "private-token", "added": 2,
                 "links": True, "private-token": 1, "matched": -2, "failed": "private-token"},
                 duration_ms="private-token")
        t.record(self.root, "private-token")
        t.record(self.root, "hook", code="private-token")
        rows = self.rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["counts"], {"added": 2})
        self.assertIn("attempts", rows[0])
        self.assertNotIn("private-token", json.dumps([rows, t.health(self.root)]))

    def test_skips_do_not_clear_errors_or_forge_success(self):
        t.record(self.root, "capture", code="NO_SOURCE", now=T0, counts={"failed": 1})
        for code in ["STALE", "PRIVACY", "SKIPPED"]:
            t.record(self.root, "capture", code=code, counts={"skipped": 1}, now=T0 + 2)
        stage = t.health(self.root)["stages"]["capture"]
        self.assertNotIn("last_success_at", stage)
        self.assertEqual(stage["consecutive_failures"], 1)
        t.record(self.root, "capture", now=T0 + 5, duration_ms=450, counts={"pending": 3})
        state = t.health(self.root)
        stage = state["stages"]["capture"]
        self.assertEqual(state["pending"], 3)
        self.assertEqual(stage["counts"], {"failed": 1, "skipped": 3})
        self.assertEqual(stage["consecutive_failures"], 0)
        self.assertEqual(stage["last_duration_ms"], 450)
        self.assertEqual(stage["last_success_at"], "2026-01-01T00:00:05.000Z")
        self.assertEqual(stage["last_error_code"], "NO_SOURCE")
        self.assertNotIn("attempts", self.rows()[0])

    def test_utc_rotation_retention_and_review(self):
        t.record(self.root, "capture", now=T0, counts={"added": 3, "links": 7})
        t.record(self.root, "hook", now=T0 + DAY)
        t.record(self.root, "hook", now=T0 + 14 * DAY)
        self.assertEqual([r["at"][:10] for r in self.rows()], ["2026-01-02", "2026-01-15"])
        self.assertFalse(t.health(self.root)["review_due"])
        t.record(self.root, "maintenance", now=T0 + 30 * DAY)
        self.assertTrue(t.health(self.root)["review_due"])
        self.assertEqual(t.health(self.root)["mode"], "normal")
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(t.health(self.root)["stages"]["capture"]["counts"],
                         {"added": 3, "links": 7})

    def test_retries_separate_from_application_success(self):
        for code in ("FAILED", "RETRY", "RETRY", "OK"):
            t.record(self.root, "sync", code=code)
        stage = t.health(self.root)["stages"]["sync"]
        self.assertEqual(stage["retries"], 2)
        self.assertEqual(stage["failures"], 3)
        self.assertEqual(stage["successes"], 1)
        self.assertEqual(stage["consecutive_failures"], 0)
        self.assertEqual(stage["last_error_code"], "RETRY")

    def test_bad_snapshot_does_not_leak(self):
        self.settings(mode="debug")
        t.record(self.root, "sync")
        state = self.root / "state" / "health.json"
        data = t.health(self.root)
        data["stages"]["sync"]["attempts"] = "sensitive"
        state.write_text(json.dumps(data), encoding="utf8")
        self.assertEqual(t.health(self.root), {})
        t.record(self.root, "sync", code="OK")
        self.assertNotIn("sensitive", state.read_text(encoding="utf8"))
        self.assertNotIn("sensitive", json.dumps(self.rows()))

    def test_silent_prunes_only_reserved_files(self):
        t.record(self.root, "hook", now=T0)
        unrelated = self.logs / "other-2026-01-01-000001.jsonl"
        unrelated.write_text("untouched", encoding="utf8")
        folder = self.logs / "ek-2026-01-01-000002.jsonl"
        folder.mkdir()
        self.settings(mode="silent")
        t.record(self.root, "hook", now=T0 + 14 * DAY)
        self.assertEqual(set(self.logs.iterdir()), {unrelated, folder})
        self.assertEqual(t.health(self.root)["log_status"], "SILENT")
        self.assertEqual(t.health(self.root)["stages"]["hook"]["attempts"], 2)

    def test_size_caps_and_oversize_record(self):
        self.settings(max_file_bytes=205, max_total_bytes=470)
        for n in range(15):
            t.record(self.root, "sync", now=T0 + n)
        sizes = [f.stat().st_size for f in self.logs.iterdir()]
        self.assertGreater(len(sizes), 1)
        self.assertLessEqual(sum(sizes), 470)
        self.assertLessEqual(max(sizes), 205)
        self.assertEqual(self.rows()[-1]["at"], "2026-01-01T00:00:14.000Z")
        self.settings(max_total_bytes=10)
        t.record(self.root, "sync", now=T0 + 15)
        self.assertEqual(t.health(self.root)["log_status"], "OVERSIZE")
        self.assertFalse(self.rows())

    def test_unsafe_logging_settings_fail_closed(self):
        for opt in ({"mode":"typo"}, {"mode":"silent", "other":0}, {"retention_days":False},
                    {"max_total_bytes":0}, {"observation_days":-1}):
            self.settings(**opt)
            t.record(self.root, "hook")
            self.assertEqual(t.health(self.root)["log_status"], "INVALID")
        self.config.write_text("malformed", encoding="utf8")
        t.record(self.root, "maintenance")
        self.assertFalse(self.logs.exists())

    def test_unavailable_log_does_not_break_status(self):
        self.logs.write_text("untouched", encoding="utf8")
        t.record(self.root, "index", counts={"failed": 2})
        self.assertEqual(t.health(self.root)["log_status"], "IO_ERROR")
        self.assertEqual(t.health(self.root)["stages"]["index"]["last_error_code"], "FAILED")
        self.assertEqual(self.logs.read_text(encoding="utf8"), "untouched")

    def test_unavailable_state_does_not_break_logs(self):
        (self.root / "state").write_text("untouched", encoding="utf8")
        t.record(self.root, "hook")
        self.assertEqual(t.health(self.root), {})
        self.assertEqual(self.rows()[0]["event"], "hook")

    def test_linked_folder_and_files_are_not_followed(self):
        other = self.root / "other"
        other.mkdir()
        try:
            self.logs.symlink_to(other, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                raise
            import _winapi
            _winapi.CreateJunction(str(other), str(self.logs))
        t.record(self.root, "hook", now=T0)
        self.assertEqual(list(other.iterdir()), [])
        if not self.logs.is_symlink():
            self.logs.rmdir()
            return  # File hardlinks are covered below, even without symlink privileges.
        self.logs.unlink()
        self.logs.mkdir()
        external = other / "abc.txt"
        external.write_text("untouched", encoding="utf8")
        link = self.logs / "ek-2026-01-01-000001.jsonl"
        link.symlink_to(external)
        t.record(self.root, "hook", now=T0)
        t.record(self.root, "maintenance", now=T0 + 20 * DAY)
        self.assertTrue(link.is_symlink())
        self.assertEqual(external.read_text(encoding="utf8"), "untouched")

    def test_hardlink_is_not_modified_or_pruned(self):
        self.logs.mkdir()
        original = self.root / "other.txt"
        original.write_text("untouched", encoding="utf8")
        alias = self.logs / "ek-2026-01-01-000001.jsonl"
        os.link(original, alias)
        t.record(self.root, "hook", now=T0)
        t.record(self.root, "hook", now=T0 + 30 * DAY)
        self.assertTrue(alias.exists())
        self.assertEqual(original.read_text(encoding="utf8"), "untouched")

    def test_five_concurrent_processes(self):
        job = ("import sys;sys.path.insert(0,sys.argv[1]);import telemetry as t;"
               "[t.record(sys.argv[2], 'hook') for i in range(5)]")
        workers = [subprocess.Popen([sys.executable, "-B", "-c", job, str(SCRIPTS),
                                     str(self.root)]) for _ in range(5)]
        self.assertEqual([w.wait(timeout=25) for w in workers], [0] * 5)
        self.assertEqual(len(self.rows()), 25)
        self.assertEqual(t.health(self.root)["stages"]["hook"]["attempts"], 25)


if __name__ == "__main__":
    unittest.main()
