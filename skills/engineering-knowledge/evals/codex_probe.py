"""Exercise a real Codex CLI session and four resumes with a loopback model.

Only a fresh temporary CODEX_HOME contains the test hook and its hash. No user
profile, model credentials, or real conversation is needed.
"""
import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading

QUESTION = "Can two different requests compete for one seat?"
ANSWER = "A request key cannot serialize distinct requests for the same seat."


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if self.path != "/v1/responses":
            self.send_error(404)
            return
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        answer = getattr(self.server, "answer", ANSWER)
        item = {"id": "msg_1", "type": "message", "role": "assistant", "phase": "final_answer",
                "content": [{"type": "output_text", "text": answer}]}
        events = [
            {"type": "response.created", "response": {"id": "resp_1"}},
            {"type": "response.output_item.added", "output_index": 0, "item": {**item, "content": []}},
            {"type": "response.output_text.delta", "output_index": 0, "content_index": 0,
             "item_id": "msg_1", "delta": answer},
            {"type": "response.output_item.done", "output_index": 0, "item": item},
            {"type": "response.completed", "response": {"id": "resp_1", "output": [item]}}
        ]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for event in events:
            self.wfile.write(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode())


def trust_fixture(codex, project, env, home, command):
    """Pin only this exact, checked test command in the disposable Codex home."""
    requests = [
        {"method": "initialize", "id": 0, "params": {"clientInfo": {"name": "fixture", "version": "1.0.0"},
                                                     "capabilities": {"experimentalApi": True}}},
        {"method": "initialized"},
        {"method": "hooks/list", "id": 1, "params": {"cwds": [str(project)]}},
    ]
    with subprocess.Popen([codex, "app-server"], cwd=project, env=env, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as pipe:
        deadline = threading.Timer(15, pipe.kill)
        deadline.start()
        try:
            pipe.stdin.write("".join(json.dumps(s) + "\n" for s in requests).encode())
            pipe.stdin.flush()
            replies = map(json.loads, pipe.stdout)
            init = next(r for r in replies if r.get("id") == 0)
            if Path(init["result"]["codexHome"]) != home:
                raise RuntimeError("Codex did not use the disposable profile")
            reply = next(r for r in replies if r.get("id") == 1)
            pipe.stdin.close()
            pipe.wait(timeout=8)
        finally:
            deadline.cancel()
            if pipe.poll() is None:
                pipe.kill()
    row, = reply["result"]["data"]
    hook, = row["hooks"]
    if (row["errors"] or hook["command"] != command or hook["eventName"] != "stop" or hook["async"]
            or hook["handlerType"] != "command" or Path(hook["sourcePath"]) != home / "hooks.json"):
        raise RuntimeError("Unexpected hook in disposable environment")
    with (home / "config.toml").open("a", encoding="utf8") as config:
        config.write(f'\n[hooks.state.{json.dumps(hook["key"])}]\ntrusted_hash = {json.dumps(hook["currentHash"])}\n')


def run(base, server, skill):
    home, project, root = base / "home", base / "project", base / "测试 runtime"
    sessions = home / "sessions"
    sessions.mkdir(parents=True)
    project.mkdir()
    codex = shutil.which("codex")
    if not codex:
        raise RuntimeError("Install Codex CLI before running this optional integration check")
    keys = ("SYSTEMROOT", "COMSPEC", "PATH", "PATHEXT", "WINDIR", "LANG")
    env = {k: os.environ[k] for k in keys if k in os.environ}
    env.update(CODEX_HOME=str(home), HOME=str(base), USERPROFILE=str(base), TMP=str(base),
               TEMP=str(base), NO_PROXY="127.0.0.1")
    (home / "config.toml").write_text(f"""
model = "fixture"
model_provider = "fixture"
cli_auth_credentials_store = "file"
check_for_update_on_startup = false
[analytics]
enabled = false
[model_providers.fixture]
name = "Synthetic fixture"
base_url = "http://127.0.0.1:{server.server_port}/v1"
wire_api = "responses"
requires_openai_auth = false
request_max_retries = 0
stream_max_retries = 0
""", encoding="utf8")
    script = skill / "scripts" / "observer.py"
    python = [sys.executable, "-B", "-X", "utf8", script]

    def observer(action, *args, text=""):
        child = subprocess.run([*python, action, root, *args], input=text.encode(), env=env,
                               cwd=project, capture_output=True, timeout=20)
        if child.returncode:
            raise RuntimeError(f"{action} failed: {child.stderr.decode('utf8', 'replace')[:400]}")
        return json.loads(child.stdout)

    setup = observer("setup", base / "vault", "--scope", project, "--sessions", sessions)
    spec = setup["hook_config"]
    hooks_file = home / "hooks.json"
    hooks_file.write_text(json.dumps(spec), encoding="utf8")

    def quote(path):
        return "'" + str(path).replace("'", "''") + "'" if os.name == "nt" else shlex.quote(str(path))

    command = (("& " if os.name == "nt" else "")
               + f"{quote(sys.executable)} -B -X utf8 {quote(script)} observe {quote(root)}")
    trust_fixture(codex, project, env, home, command)
    session = None
    turns = []
    expected = []
    for i in range(5):
        prompt = f"Practice {i + 1}. {QUESTION}"
        server.answer = f"Reply {i + 1}. {ANSWER}"
        command = [codex, "exec", "--sandbox", "read-only"]
        if session:
            command.append("resume")
        command.extend(["--skip-git-repo-check", "--json"])
        if session:
            command.append(session)
        proc = subprocess.run([*command, prompt], env=env, cwd=project, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=45)
        if proc.returncode or server.answer.encode() not in proc.stdout:
            raise RuntimeError(f"Missing loopback reply at turn {i + 1}")
        if not session:
            session = next(r["thread_id"] for r in map(json.loads, proc.stdout.splitlines())
                           if r["type"] == "thread.started")
        queue = observer("pending", "--idle", "0")
        if (queue["pending"] != i + 1 or queue["sessions"] != 1
                or queue["unavailable"] or queue["unlocated"]):
            raise RuntimeError(f"Missing or unlocated Stop at turn {i + 1}")
        batch, = queue["items"]
        if batch["session_id"] != session or batch["turn_ids"][:-1] != turns:
            raise RuntimeError("Unexpected thread or inconsistent ordering after resume")
        turns.append(batch["turn_ids"][-1])
        expected.append({"turn_id": turns[-1], "user": [prompt], "assistant": server.answer})

    check = observer("doctor", "--hooks-file", hooks_file, "--probe", session, *turns)["checks"]
    if check["hook_config"] != "MATCH" or check["probe"] != "OK":
        raise RuntimeError(f"Hook or rollout check failed: {check}")
    for group in (slice(None, None, 2), slice(1, None, 2)):
        if observer("read", session, *turns[group])["items"] != expected[group]:
            raise RuntimeError("Scoped read included the wrong messages")
    args = [session, *turns[::2]]
    note = "并发保护.md"
    observer("prepare", *args, "--note", note)
    observer("write", *args, "--note", note, text="## 当前判断\n\n不同请求可能争用同一份共享资源。\n")
    if observer("finish", *args, "--code", "OK")["confirmed"] != 3:
        raise RuntimeError("Expected three nonconsecutive acknowledgements")
    if observer("pending", "--idle", "0")["items"] != [{"session_id": session, "turn_ids": turns[1::2]}]:
        raise RuntimeError("Unexpected pending turns after partial selection")
    if observer("finish", session, *turns[1::2], "--code", "SKIPPED")["confirmed"] != 2:
        raise RuntimeError("Could not acknowledge remaining turns")
    if observer("index")["indexed"] != 1 or not observer("search", "共享资源")["items"]:
        raise RuntimeError("Verified sample was not searchable")
    for file in root.rglob("*"):
        if file.is_file() and any(text.encode() in file.read_bytes() for text in (QUESTION, ANSWER)):
            raise RuntimeError("Raw source copied to runtime")
    result = observer("doctor", "--hooks-file", hooks_file)
    if result["state"] != "WRITE_OBSERVED" or result["checks"]["pending"] != 0:
        raise RuntimeError(f"Expected a verified write and no backlog: {result}")
    print(json.dumps({"provider": "loopback fixture", "codex_exec": "OK", "stop": "OK",
                      "turns": len(turns), "resumes": len(turns) - 1,
                      "scoped_read": "OK", "note": "fixed sample", **result}, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as td, ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(Path(td).resolve(), server, args.skill.resolve(strict=True))
        finally:
            server.shutdown()
