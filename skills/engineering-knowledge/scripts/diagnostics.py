"""Local setup and evidence checks. Do not launch a hook or inspect unrelated sessions."""
import json
import os
from pathlib import Path
import shlex
import sys
import tempfile

import events
import telemetry


def hook(root):
    def quote(path):
        value = str(path)
        if any(c in value for c in '\r\n"'):
            raise ValueError("unsafe command path")
        return "'" + value.replace("'", "''") + "'" if os.name == "nt" else shlex.quote(value)

    script = Path(__file__).resolve().with_name("observer.py")
    command = f"{quote(sys.executable)} -B -X utf8 {quote(script)} observe {quote(root)}"
    if os.name == "nt":
        command = "& " + command
    return {"hooks": {"Stop": [{"hooks": [
        {"type": "command", "command": command, "async": False, "timeout": 5}
    ]}]}}


def _hook_state(root, file):
    if not file:
        return "UNCHECKED"
    try:
        if not file.is_absolute() or events.ordinary(file).st_size > 1024 * 1024:
            return "INVALID"
        cfg = json.loads(file.read_text(encoding="utf-8-sig"))
        expected = hook(root)["hooks"]["Stop"][0]["hooks"][0]
        hits = [h for group in cfg["hooks"]["Stop"] for h in group["hooks"]
                if h.get("type") == "command" and h.get("command") == expected["command"]]
        return "MATCH" if len(hits) == 1 and hits[0].get("async", False) is False else "CHECK_CONFIG"
    except (OSError, TypeError, KeyError, ValueError, AttributeError):
        return "INVALID"


def _disk(path, hardlinks=False):
    try:
        events.ordinary(path, folder=True)
        with tempfile.TemporaryDirectory(dir=path) as tmp:
            probe = Path(tmp) / "test"
            probe.write_bytes(b"")
            if hardlinks:
                os.link(probe, probe.with_suffix(".link"))
            else:
                os.replace(probe, probe.with_suffix(".md.tmp"))
        return "OK"
    except (OSError, ValueError):
        return "FAILED"


def doctor(root, cfg, scopes, hooks_file=None, probe=None):
    checks = {"python": "OK" if sys.version_info >= (3, 10) else "UNSUPPORTED",
              "runtime_hardlinks": _disk(root, True),
              "notes_write": _disk(Path(cfg["vault"]) / "经验", True),
              "scopes": ("OK" if len(scopes) == len(cfg["scopes"]) else "INACTIVE")
                        if cfg["scopes"] else "NONE",
              "hook_config": _hook_state(root, hooks_file)}
    sessions = cfg.get("sessions")
    checks["sessions"] = "DISABLED"
    if sessions:
        try:
            events.ordinary(Path(sessions), folder=True)
            checks["sessions"] = "OK"
        except (ValueError, OSError):
            checks["sessions"] = "UNAVAILABLE"
    if probe:
        import source
        try:
            paths = events.live_paths(root, scopes, probe[0], probe[1:])
            source.fetch(root, sessions, paths, scopes, probe=True)
            checks["probe"] = "OK"
        except source.Unavailable as error:
            checks["probe"] = str(error)
        except (OSError, ValueError):
            checks["probe"] = "INVALID"

    stages = telemetry.health(root).get("stages", {})
    for stage in ("hook", "source", "capture", "index"):
        checks[stage] = stages.get(stage, {}).get("last_code", "UNVERIFIED")
    checks["verified_writes"] = sum(stages.get("capture", {}).get("counts", {}).get(k, 0)
                                    for k in ("checked_added", "checked_updated"))
    backlog = events.batches(root, scopes)
    checks.update(pending=backlog["pending"], unavailable=backlog["unavailable"],
                  unlocated=backlog["unlocated"],
                  plans=len(list(events.directory(root, "changes").glob("*.json"))))
    if any(checks[k] != "OK" for k in ("python", "runtime_hardlinks", "notes_write")):
        state = "LOCAL_ERROR"
    elif checks["scopes"] == "NONE" and not checks["unavailable"] and not checks["plans"]:
        state = "MANUAL"
    elif (checks["scopes"] != "OK" or checks["sessions"] != "OK" or checks["unavailable"]
          or checks["plans"] or checks["unlocated"]
          or checks.get("probe", "OK") != "OK" or checks["hook_config"] not in ("MATCH", "UNCHECKED")
          or any(checks[k] in telemetry.ERRORS for k in ("hook", "source", "capture", "index"))):
        state = "CHECK_REQUIRED"
    elif (checks["verified_writes"] and checks["index"] == "OK" and checks["source"] == "OK"
          and stages.get("hook", {}).get("successes")):
        state = "WRITE_OBSERVED"
    else:
        state = "UNVERIFIED"
    backup = "NOT_CONFIGURED"
    if (root / "backup.json").exists():
        backup = stages.get("backup", {}).get("last_code", "UNVERIFIED")
    return {"state": state, "checks": checks, "schedule": "UNCHECKED", "sync": "UNCHECKED",
            "backup_last_result": backup}
