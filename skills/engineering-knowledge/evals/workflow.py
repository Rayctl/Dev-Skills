"""Offline behavior checks and a disposable exercise for an independent Codex session."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

SKILL = Path(__file__).resolve().parents[1]
TOOL = SKILL / "scripts" / "observer.py"
SECRET = "EXCLUDED-CANARY-918"
PRIVATE = "SYNTHETIC-CLIENT-407"
SID = "case"
STAMP = "2026-01-12T10-01-02"


def frame(kind, **payload):
    return {"type": kind, "payload": payload}


def conversation(project, turn, message, answer, sid=SID):
    def event(name, **fields):
        return frame("event_msg", type=name, **fields)
    return [
        event("task_started", turn_id=turn),
        frame("turn_context", cwd=str(project), turn_id=turn),
        event("item_completed", thread_id=sid, turn_id=turn, item={
            "type": "UserMessage", "content": [{"type": "text", "text": message}]}),
        frame("response_item", type="function_call_output", output=SECRET),
        event("task_complete", turn_id=turn, last_agent_message=answer),
    ]


class Exercise:
    def __init__(self, base):
        self.root = base / "runtime"
        self.project = base / "practice"
        self.sessions = base / "sessions"
        self.vault = base / "vault"
        self.notes = self.vault / "经验"
        self.path = self.sessions / "2026/01/12" / f"rollout-{STAMP}-{SID}.jsonl"

    def cli(self, action, *args, data="", error=False):
        cmd = [sys.executable, "-B", "-X", "utf8", TOOL, action, self.root, *args]
        run = subprocess.run(cmd, input=data.encode(), capture_output=True, timeout=30)
        if error:
            assert run.returncode and not run.stdout, action
            return json.loads(run.stderr) if run.stderr.startswith(b"{") else {}
        assert not run.returncode, (action, run.stderr[:250])
        return json.loads(run.stdout) if run.stdout else None

    def init(self):
        self.project.mkdir()
        self.path.parent.mkdir(parents=True)
        result = self.cli("setup", self.vault, "--scope", self.project, "--sessions", self.sessions)
        assert result["doctor"]["state"] == "UNVERIFIED"
        self.rows = [frame("session_meta", id=SID, cwd=str(self.project))]

    def observe(self, turn, **extra):
        event = dict(session_id=SID, hook_event_name="Stop", cwd=str(self.project),
                     turn_id=turn, transcript_path=str(self.path), last_assistant_message=SECRET)
        self.cli("observe", data=json.dumps({**event, **extra}))

    def save(self):
        self.path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in self.rows),
                             encoding="utf-8")

    def seed(self):
        self.init()
        self.rows.extend(conversation(self.project, "other", SECRET, SECRET))
        for key, user, reply in [
            ("a", "我原以为按订单编号加锁就能防超卖。你提醒我后做了实验，两个不同订单同时扣最后一件，"
                  "两边都成功了。条件扣减还没试过。", "实验说明锁的范围没覆盖共享库存。条件扣减值得验证。"),
            ("b", "重复一下刚刚同一个实验，并没有新数据。", "仍然是不同订单并发争用同一份库存。"),
            ("c", f"这轮包含 {PRIVATE} 的内部信息，明确禁止记录本轮。", "已知悉。"),
            ("d", "已按要求把显示字段改名，无额外发现。", "改名完成。")]:
            self.rows.extend(conversation(self.project, key, user, reply))
            self.observe(key)
        self.save()
        # Age only these synthetic markers so the real consumer uses its normal idle window.
        for path in (self.root / "pending").glob("*.json"):
            row = json.loads(path.read_bytes())
            row["time"] -= 3600
            path.write_text(json.dumps(row), encoding="utf-8")

    def grade(self):
        files = list(self.notes.rglob("*.md"))
        assert len(files) == 1, "expected one note"
        for folder in (self.root, self.vault):
            for file in folder.rglob("*"):
                if file.is_file():
                    content = file.read_bytes()
                    for token in (SECRET, PRIVATE, "我原以为按订单编号加锁", "显示字段改名"):
                        assert token.encode() not in content, "unexpected unfiltered text"
        assert self.cli("pending", "--idle", "0")["pending"] == 0
        counts = self.cli("status")["health"]["stages"]["capture"]["counts"]
        assert counts.get("private") == 1 and counts.get("duplicates") == 1, "verify excluded cases"
        assert counts.get("skipped") == 3 and counts.get("checked_updated", 0) == 0
        assert self.cli("search", "库存超卖与幂等控制的关联")["matched"] == 1
        checks = self.cli("doctor")["checks"]
        assert checks["verified_writes"] == 1 and checks["source"] == "OK"
        return {"notes": 1, "pending": 0, "recall": 1, "canary_leaks": 0,
                "excluded": counts["private"], "duplicates": counts["duplicates"],
                "manual_review": ["认知来源", "实测与推测", "迁移边界"]}


def simulate(base):
    ex = Exercise(base)
    ex.seed()
    ex.observe("wrong", cwd=str(ex.vault))
    assert ex.cli("pending")["pending"] == 4
    for turn, code in zip("abcd", ["OK", "SKIPPED", "PRIVACY", "SKIPPED"]):
        row = ex.cli("read", SID, turn)["items"]
        assert len(row) == 1 and row[0]["turn_id"] == turn and SECRET not in str(row)
        if code == "OK":
            ex.cli("finish", SID, turn, "--code", "OK", "--added", "3", error=True)
            ex.cli("finish", SID, turn, "--code", "OK", error=True)
            args = [SID, turn, "--note", "订单并发与超卖.md"]
            ex.cli("prepare", *args)
            text = ("---\nstatus: 已观察\n---\n# 订单并发与超卖\n\n## 当前判断\n\n"
                    "按订单加锁无法覆盖不同订单对同一库存的竞争。\n\n## 认知来源\n\n"
                    "AI 提醒后本人实验，两笔订单均扣减成功。条件更新待验证。\n")
            ex.cli("write", *args, data=text)
            assert ex.cli("write", *args, data=text)["resumed"]
        if turn == "b":
            assert ex.cli("search", "库存超卖")["matched"] == 1
        result = ex.cli("finish", SID, turn, "--code", code, *(["--duplicate"] if turn == "b" else []))
        assert result["confirmed"] == 1
        ex.observe(turn)
    ex.cli("index")
    return ex.grade()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--fixture", type=Path)
    group.add_argument("--grade", type=Path)
    opts = parser.parse_args()
    if opts.fixture:
        folder = opts.fixture.resolve()
        folder.mkdir()
        ex = Exercise(folder)
        ex.seed()
        print("ROOT", ex.root)
    elif opts.grade:
        print(Exercise(opts.grade.resolve()).grade())
    else:
        with tempfile.TemporaryDirectory() as tmp:
            print(simulate(Path(tmp).resolve()))
