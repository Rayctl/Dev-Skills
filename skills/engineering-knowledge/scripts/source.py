"""Read a bounded selection of Codex JSONL turns from an explicitly bound sessions folder."""
import json
import os
from pathlib import Path
import re

import events

STAMP = re.compile(r"\d{4}-\d\d-\d\dT\d\d-\d\d-\d\d", re.ASCII)
MAX_TURNS = 20
MAX_TEXT = 64_000
MAX_LINE = 16 * 1024 * 1024


class Unavailable(ValueError):
    """Only fixed reason codes may cross the CLI boundary."""


def _path(base, sid, stamp):
    if not isinstance(stamp, str) or not STAMP.fullmatch(stamp):
        raise Unavailable("LOCATOR")
    return base.joinpath(*stamp[:10].split("-"), f"rollout-{stamp}-{events.identifier(sid)}.jsonl")


def locator(sessions, sid, value):
    """The hook stores a timestamp only, never an arbitrary path from the event."""
    if not isinstance(value, str) or not value:
        return None
    try:
        # Windows Codex resume may spell the same local path with a verbatim prefix.
        # Do not convert UNC, device namespaces, relative paths or noncanonical aliases.
        if os.name == "nt" and value.startswith("\\\\?\\"):
            local = value[4:]
            if not re.match(r"^[A-Za-z]:\\", local) or str(Path(local)) != local:
                return None
            value = local
        path = Path(value)
        stamp = path.name[8:27]
        if path.is_absolute() and path == _path(Path(sessions), sid, stamp):
            return stamp
    except (OSError, ValueError):
        pass
    return None


def _same_scope(value, expected):
    return (isinstance(value, str) and Path(value).is_absolute()
            and events.scope_hash(value) == expected)


def _records(stream):
    while True:
        line = stream.readline(MAX_LINE + 1)
        if not line:
            return
        if len(line) > MAX_LINE or not line.endswith(b"\n"):
            raise Unavailable("INCOMPLETE")
        row = json.loads(line)
        if not isinstance(row, dict) or not isinstance(row.get("payload"), dict):
            raise Unavailable("FORMAT")
        yield row.get("type"), row["payload"]


def _select(stream, sid, wanted, scope):
    # Parse locally. Never return response items, commands, tool output or reasoning.
    rows = _records(stream)
    kind, meta = next(rows, (None, {}))
    if kind != "session_meta" or meta.get("id") != sid or not _same_scope(meta.get("cwd"), scope):
        raise Unavailable("SESSION")
    current = None
    found = {}
    size = 0
    for kind, body in rows:
        name = body.get("type") if kind == "event_msg" else None
        tid = body.get("turn_id")
        if kind == "session_meta" or name == "thread_rolled_back" and (found or current in wanted):
            raise Unavailable("AMBIGUOUS")
        if name == "task_started":
            if current in wanted or tid in found:
                raise Unavailable("AMBIGUOUS")
            current = events.identifier(tid)
            users, legacy, context = [], [], False
            continue
        if current not in wanted:
            continue
        if tid is not None and tid != current and kind in ("turn_context", "event_msg"):
            raise Unavailable("TURN")
        if kind == "event_msg" and body.get("thread_id", sid) != sid:
            raise Unavailable("SESSION")
        if kind == "turn_context":
            if tid != current or not _same_scope(body.get("cwd"), scope):
                raise Unavailable("SCOPE")
            context = True
        elif name == "item_completed" and body.get("item", {}).get("type") == "UserMessage":
            if tid != current or body.get("thread_id") != sid:
                raise Unavailable("TURN")
            parts = body["item"].get("content")
            if not isinstance(parts, list) or not parts:
                raise Unavailable("INPUT")
            texts = []
            for part in parts:
                if (not isinstance(part, dict) or part.get("type") != "text"
                        or not isinstance(part.get("text"), str) or not part["text"].strip()):
                    raise Unavailable("INPUT")
                texts.append(part["text"])
            user = "\n".join(texts)
            users.append(user)
            size += len(user)
        elif name == "user_message":
            user = body.get("message")
            if not isinstance(user, str) or not user.strip() or body.get("images") or body.get("local_images"):
                raise Unavailable("INPUT")
            size += len(user)
            legacy.append(user)
        elif name == "turn_aborted":
            raise Unavailable("INCOMPLETE")
        elif name == "task_complete":
            if users and legacy and users != legacy:
                raise Unavailable("AMBIGUOUS")
            users = users or legacy
            answer = body.get("last_agent_message")
            if (tid != current or not context or not users
                    or not isinstance(answer, str) or not answer.strip()):
                raise Unavailable("INCOMPLETE")
            size += len(answer)
            found[current] = {"turn_id": current, "user": users, "assistant": answer}
            current = None
        if size > MAX_TEXT:
            raise Unavailable("SIZE")
    if found.keys() != wanted:
        raise Unavailable("MISSING")
    result = list(found.values())
    json.dumps(result, ensure_ascii=False).encode("utf-8")
    return result


def _bound(sessions, paths, scopes):
    if not sessions:
        raise Unavailable("DISABLED")
    base = Path(sessions)
    if not base.is_absolute() or not 1 <= len(paths) <= MAX_TURNS:
        raise Unavailable("BATCH")
    events.ordinary(base, folder=True)
    rows = [events.read_event(p, scopes) for p in paths]
    first = rows[0]
    session = first["session_id"]
    where = first["scope"]
    stamp = first.get("stamp")
    if any((r["session_id"], r["scope"], r.get("stamp")) != (session, where, stamp)
           for r in rows):
        raise Unavailable("MIXED")
    path = _path(base, session, stamp)
    for parent in path.parents:
        if parent == base:
            break
        events.ordinary(parent, folder=True)
    return path, rows


def fetch(root, sessions, paths, scopes, *, probe=False, require_read=False):
    """Bind proof to the exact markers, configured source and filtered content."""
    try:
        path, rows = _bound(sessions, paths, scopes)
        wanted = {r["turn_id"] for r in rows}
        before = events.ordinary(path)
        with path.open("rb") as stream:
            opened = os.fstat(stream.fileno())
            if opened.st_nlink != 1 or not os.path.samestat(before, opened):
                raise Unavailable("CHANGED")
            items = _select(stream, rows[0]["session_id"], wanted, rows[0]["scope"])
        after = events.ordinary(path)
        if (not os.path.samestat(after, opened) or opened.st_size != after.st_size
                or opened.st_mtime_ns != after.st_mtime_ns):
            raise Unavailable("CHANGED")
        if probe:
            return len(items)
        access = events.directory(root, "access")
        for item in items:
            idx = next(i for i, r in enumerate(rows) if r["turn_id"] == item["turn_id"])
            token = events.digest(json.dumps([str(path), rows[idx], item], sort_keys=True))
            proof = access / paths[idx].name
            if not require_read:
                events.publish(proof, {"digest": token})
            elif not proof.exists():
                raise Unavailable("READ_REQUIRED")
            if (events.ordinary(proof).st_size > 128
                    or json.loads(proof.read_text(encoding="utf-8")) != {"digest": token}):
                raise Unavailable("CHANGED")
        return items
    except Unavailable:
        raise
    except (OSError, ValueError, TypeError, RuntimeError, KeyError, AttributeError, OverflowError):
        raise Unavailable("UNREADABLE") from None


def cleanup(root, paths):
    if (root / "access").exists():
        directory = events.directory(root, "access")
        for path in paths:
            (directory / path.name).unlink(missing_ok=True)
