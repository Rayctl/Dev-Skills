"""Best-effort, bounded observer telemetry. Only fixed labels and integers cross this boundary."""
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time


LOG_DEFAULTS = {
    "mode": "normal",
    "retention_days": 14,
    "max_file_bytes": 5 * 1024 * 1024,
    "max_total_bytes": 50 * 1024 * 1024,
    "observation_days": 30,
}
STAGES = {"hook", "source", "capture", "sync", "backup", "search", "index", "maintenance"}
SKIPS = {"SKIPPED", "STALE", "PRIVACY"}
ERRORS = {"INVALID", "IO_ERROR", "BUSY", "NO_SOURCE", "RETRY", "FAILED", "BLOCKED"}
COUNTERS = {"added", "updated", "skipped", "duplicates", "private", "failed", "sessions",
            "links", "matched", "tokens", "bytes", "pending", "reads", "checked_added", "checked_updated",
            "discarded"}
NAME = re.compile(r"ek-([0-9]{4}-[0-9]{2}-[0-9]{2})-([0-9]{6})\.jsonl")
MAX_INT = 2**63 - 1


def _safe(path, folder=False):
    """Only operate on ordinary files/directories. Never follow links or Windows junctions."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("reparse point")
    if not (stat.S_ISDIR(info.st_mode) if folder else
            stat.S_ISREG(info.st_mode) and info.st_nlink == 1):
        raise ValueError("unexpected file type")
    return True


def _folder(path):
    path.mkdir(exist_ok=True)
    if not _safe(path, True):
        raise ValueError("missing directory")


@contextmanager
def _locked(root):
    """Serialize small telemetry updates only. Never wait indefinitely on another hook."""
    if root.resolve() != root or not _safe(root, True):
        raise ValueError("invalid runtime")
    path = root / ".telemetry.lock"
    _safe(path)
    with path.open("a+b") as lock:
        lock.seek(0)
        deadline = time.monotonic() + 1.5
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.005)
        yield


def _settings(root):
    # Missing, malformed or unknown options must never turn diagnostics back on.
    try:
        path = root / "config.json"
        if not _safe(path):
            return None
        cfg = json.loads(path.read_text(encoding="utf-8-sig"))["logging"]
        if not isinstance(cfg, dict) or cfg.keys() - LOG_DEFAULTS.keys():
            return None
        opts = {**LOG_DEFAULTS, **cfg}
        if opts["mode"] not in ("normal", "debug", "silent"):
            return None
        for k, v in opts.items():
            if k != "mode" and (type(v) is not int or v < 1 or v > MAX_INT):
                return None
        if max(opts["retention_days"], opts["observation_days"]) > 36500:
            return None
        return opts
    except (OSError, KeyError, TypeError, ValueError):
        return None


def _counts(values):
    if not isinstance(values, dict):
        return {}
    return {k: v for k, v in values.items()
            if k in COUNTERS and type(v) is int and 0 <= v <= MAX_INT}


def _utc(dt):
    return dt.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _read(path):
    if not _safe(path) or path.stat().st_size > 32768:
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    # Do not echo unrecognized fields from a damaged snapshot into status or debug logs.
    dates = {"started_at", "review_due_at", "last_at", "last_success_at", "last_error_at"}
    numbers = {"attempts", "successes", "failures", "retries", "consecutive_failures",
               "last_duration_ms", "duration_sum_ms", "duration_samples", "pending"}

    def allowed(key, value):
        if key in dates:
            return type(value) is str and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", value)
        if key in numbers:
            return type(value) is int and 0 <= value <= MAX_INT
        if key == "stages":
            return all(name in STAGES and all(allowed(k, v) for k, v in stage.items())
                       for name, stage in value.items())
        if key == "counts":
            return value == _counts(value)
        if key == "review_due":
            return type(value) is bool
        if key == "mode":
            return value in ("normal", "debug", "silent")
        if key == "log_status":
            return value in ("OK", "SILENT", "INVALID", "IO_ERROR", "OVERSIZE")
        return key in ("last_code", "last_error_code") and value in ERRORS | SKIPS | {"OK"}

    return data if all(allowed(k, v) for k, v in data.items()) else {}


def health(root):
    """Read the latest fixed-size snapshot. Absence is not evidence of success."""
    try:
        root = Path(root).absolute()
        if root.resolve() == root and _safe(root / "state", True):
            return _read(root / "state" / "health.json")
    except Exception:
        pass
    return {}


def _update(root, opts, dt, row):
    data = health(root)
    start = datetime.fromisoformat(data.get("started_at", row["at"]).replace("Z", "+00:00"))
    due = start + timedelta(days=(opts or LOG_DEFAULTS)["observation_days"])
    data.update(started_at=_utc(start), review_due_at=_utc(due), review_due=dt >= due,
                mode=opts["mode"] if opts else "silent")
    stage = data.setdefault("stages", {}).setdefault(row["event"], {
        "attempts": 0, "successes": 0, "failures": 0, "consecutive_failures": 0, "counts": {},
    })
    stage.update(last_at=row["at"], last_code=row["code"])
    stage["attempts"] += 1
    if row["code"] == "OK":
        stage.update(last_success_at=row["at"], consecutive_failures=0)
        stage["successes"] += 1
    elif row["code"] in ERRORS:
        stage.update(last_error_at=row["at"], last_error_code=row["code"])
        stage["failures"] += 1
        stage["consecutive_failures"] += 1
        if row["code"] == "RETRY":
            stage["retries"] = stage.get("retries", 0) + 1
    if "duration_ms" in row:
        stage["last_duration_ms"] = row["duration_ms"]
        stage["duration_samples"] = stage.get("duration_samples", 0) + 1
        stage["duration_sum_ms"] = min(MAX_INT, stage.get("duration_sum_ms", 0) + row["duration_ms"])
    for k, v in row["counts"].items():
        if k == "pending":
            data["pending"] = v
        elif k == "bytes":
            stage["counts"][k] = v
        else:
            stage["counts"][k] = min(MAX_INT, stage["counts"].get(k, 0) + v)
    return data


def _snapshot(root, data):
    folder = root / "state"
    _folder(folder)
    target = folder / "health.json"
    _safe(target)
    tmp = tempfile.NamedTemporaryFile("w", dir=folder, encoding="utf-8", delete=False)
    try:
        with tmp:
            json.dump(data, tmp, indent=2, sort_keys=True)
        os.replace(tmp.name, target)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def _logs(root, opts, today, row):
    folder = root / "logs"
    silent = opts["mode"] == "silent"
    if silent and not folder.exists():
        return "SILENT"
    _folder(folder)
    limit = min(opts["max_file_bytes"], opts["max_total_bytes"])
    line = (json.dumps(row, separators=(",", ":")) + "\n").encode("ascii")
    oversize = len(line) > limit
    reserve = 0 if silent or oversize else len(line)
    first = today - timedelta(days=opts["retention_days"] - 1)

    # Never recurse or delete files outside the reserved, dated filename space.
    kept = []
    for path in folder.iterdir():
        match = NAME.fullmatch(path.name)
        if not match:
            continue
        try:
            day = date.fromisoformat(match[1])
            if not _safe(path):
                continue
        except ValueError:
            continue
        size = path.stat().st_size
        if day < first or size > limit:
            path.unlink()
        else:
            kept.append((path.name, path, size))
    kept.sort(reverse=True)
    total = sum(item[2] for item in kept)
    while kept and total + reserve > opts["max_total_bytes"]:
        _, path, size = kept.pop()
        path.unlink()
        total -= size
    if silent or oversize:
        return "SILENT" if silent else "OVERSIZE"
    prefix = f"ek-{today}-"
    latest = next((item for item in kept if item[0].startswith(prefix)), None)
    if latest and latest[2] + reserve <= limit:
        path = latest[1]
        mode = "ab"
    else:
        seq = int(NAME.fullmatch(latest[0])[2]) + 1 if latest else 1
        if seq > 999999:
            return "OVERSIZE"
        path = folder / f"{prefix}{seq:06d}.jsonl"
        mode = "xb"
    with path.open(mode) as output:
        output.write(line)
    return "OK"


def record(root, event, *, code="OK", counts=None, duration_ms=None, now=None):
    """Metrics are optional. Neither their failure nor exception details leave this function."""
    try:
        if event not in STAGES or code not in ERRORS | SKIPS | {"OK"}:
            return
        root = Path(root).absolute()
        with _locked(root):
            dt = datetime.fromtimestamp(time.time() if now is None else now, timezone.utc)
            opts = _settings(root)
            safe_counts = _counts(counts)
            if event == "index" and code == "OK" and safe_counts.get("failed"):
                code = "FAILED"
            row = {"at": _utc(dt), "event": event, "code": code, "counts": safe_counts}
            if type(duration_ms) is int and 0 <= duration_ms <= MAX_INT:
                row["duration_ms"] = duration_ms
            data = _update(root, opts, dt, row)
            if opts and opts["mode"] == "debug":
                stage = data["stages"][event]
                row["attempts"] = stage["attempts"]
                row["consecutive_failures"] = stage["consecutive_failures"]
            try:
                data["log_status"] = _logs(root, opts, dt.date(), row) if opts else "INVALID"
            except Exception:
                data["log_status"] = "IO_ERROR"
            _snapshot(root, data)
    except Exception:
        pass
