"""Bounded, local turn markers. One consumer, multiple independent Hook processes."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time

ID = re.compile(r"[A-Za-z0-9_-]{1,100}")
MARKER = re.compile(r"[0-9a-f]{64}\.json")
REPLAY_DAYS = 30


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def ordinary(path, *, folder=False):
    """Reject links, reparse points and redirected parents before opening local state."""
    info = path.lstat()
    if (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or path.resolve(strict=True) != path
            or not (stat.S_ISDIR(info.st_mode) if folder else
                    stat.S_ISREG(info.st_mode) and info.st_nlink == 1)):
        raise ValueError("unexpected file type")
    return info


def directory(root, name):
    path = root / name
    if path.resolve() != path or path.is_symlink():
        raise ValueError("runtime directory")
    path.mkdir(exist_ok=True)
    ordinary(path, folder=True)
    return path


def publish(path, payload):
    """Only publish complete files, without overwriting a concurrent event."""
    prefix = ".pub-" + path.name + "-" if MARKER.fullmatch(path.name) else "tmp"
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False, prefix=prefix, suffix=".tmp") as tmp:
        temp = Path(tmp.name)
        try:
            json.dump(payload, tmp, ensure_ascii=False, indent=2)
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp.close()
            try:
                os.link(temp, path)
            except FileExistsError:
                return False
            return True
        finally:
            tmp.close()
            temp.unlink(missing_ok=True)


def repair_links(root):
    """A hard stop can leave both names after link(), before the staging unlink."""
    for folder in ("pending", "receipts", "access", "changes"):
        directory_path = directory(root, folder)
        for tmp in directory_path.glob(".pub-*.tmp"):
            match = re.fullmatch(r"\.pub-([0-9a-f]{64}\.json)-[a-z0-9_]+\.tmp", tmp.name)
            if not match:
                continue
            try:
                info = tmp.lstat()
                if (stat.S_ISREG(info.st_mode) and info.st_nlink == 2
                        and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                        and os.path.samestat(info, (directory_path / match[1]).lstat())):
                    tmp.unlink()
            except FileNotFoundError:
                continue


def scope_hash(path):
    return digest(os.path.normcase(str(Path(path).resolve())))


def identifier(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("invalid identifier")
    return value


def key(sid, turn):
    return digest(identifier(sid) + "/" + identifier(turn)) + ".json"


def observe(root, scopes, event, sessions=None):
    if event.get("hook_event_name") != "Stop":
        return "ignored"
    cwd = event.get("cwd", "")
    if not isinstance(cwd, str) or not os.path.isabs(cwd):
        return "ignored"
    # Never inspect the transcript or retain the path, answer, or command line.
    where = scope_hash(cwd)
    if where not in scopes:
        return "ignored"
    sid, turn = event.get("session_id"), event.get("turn_id")
    name = key(sid, turn)
    path = directory(root, "pending") / name
    receipt = directory(root, "receipts") / name
    if receipt.exists():
        return "duplicate"
    marker = {"session_id": sid, "turn_id": turn, "scope": where, "time": time.time()}
    if sessions:
        import source
        stamp = source.locator(sessions, sid, event.get("transcript_path"))
        if stamp:
            marker["stamp"] = stamp
    created = publish(path, marker)
    if receipt.exists():
        path.unlink(missing_ok=True)
        return "duplicate"
    if not created:
        return "duplicate"
    return "unlocated" if sessions and "stamp" not in marker else "added"


def read_event(path, scopes):
    if not MARKER.fullmatch(path.name) or ordinary(path).st_size > 4096:
        raise ValueError("invalid marker")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("scope") not in scopes:
        raise ValueError("inactive scope")
    if key(data.get("session_id"), data.get("turn_id")) != path.name:
        raise ValueError("wrong event")
    if type(data.get("time")) not in (float, int) or not 0 < data["time"] < 1e12:
        raise ValueError("timestamp")
    return data


def batches(root, scopes, *, idle=1800, after="", limit=10):
    if idle < 0 or not 1 <= limit <= 50:
        raise ValueError("page or idle")
    groups, invalid, unlocated = {}, 0, 0
    receipts = directory(root, "receipts")
    for path in directory(root, "pending").glob("*.json"):
        try:
            if (receipts / path.name).exists():
                continue
            row = read_event(path, scopes)
        except (OSError, ValueError, TypeError):
            invalid += 1
            continue
        groups.setdefault(row["session_id"], []).append((row["time"], row["turn_id"]))
        unlocated += int("stamp" not in row)
    cutoff = time.time() - idle
    ordered = sorted(sid for sid, rows in groups.items() if sid > after and max(rows)[0] <= cutoff)
    items = [{"session_id": sid, "turn_ids": [t for _, t in sorted(groups[sid])]}
             for sid in ordered[:limit]]
    return {"items": items, "after": ordered[limit-1] if len(ordered) > limit else None,
            "pending": sum(map(len, groups.values())), "sessions": len(groups),
            "unavailable": invalid, "unlocated": unlocated}


def live_paths(root, scopes, sid, turns):
    """Late results cannot confirm, or raise errors for, an already completed batch."""
    pending = directory(root, "pending")
    receipts = directory(root, "receipts")
    paths = []
    for turn in dict.fromkeys(turns):
        path = pending / key(sid, turn)
        if (receipts / path.name).exists() or not path.exists():
            return []
        read_event(path, scopes)
        paths.append(path)
    return paths


def acknowledge(root, scopes, sid, turns):
    """Only acknowledge the exact turns processed. Never delete a newer marker."""
    paths = live_paths(root, scopes, sid, turns)
    receipts = directory(root, "receipts")
    count = 0
    for path in paths:
        if publish(receipts / path.name, {}):
            count += 1
        path.unlink(missing_ok=True)
    return count


def receipt(folder, claim):
    path = folder / (claim + ".json")
    try:
        if not MARKER.fullmatch(path.name) or ordinary(path).st_size > 256:
            raise ValueError("receipt")
    except FileNotFoundError:
        return None
    value = json.loads(path.read_bytes())
    if value != {} and not (isinstance(value, dict) and set(value) == {"batch"}
                            and re.fullmatch("[a-f0-9]{64}", str(value["batch"]))):
        raise ValueError("invalid receipt")
    return value


def marker_digest(path, scopes, owner):
    row = read_event(path, scopes)
    if digest(row["session_id"]) != owner:
        raise ValueError("different session")
    return digest(json.dumps(row, sort_keys=True))


def complete(root, scopes, owner, markers, batch):
    """Replay only an immutable verified batch. Check every member before changing any."""
    pending = directory(root, "pending")
    receipts = directory(root, "receipts")
    access = directory(root, "access")
    todo = []
    for claim, fingerprint in markers.items():
        marker = pending / (claim + ".json")
        existing = receipt(receipts, claim)
        expected = {"batch": batch} if fingerprint is not None else {}
        if existing is not None and existing != expected:
            raise ValueError("different receipt")
        if existing is None or marker.exists():
            actual = marker_digest(marker, scopes, owner)
            if fingerprint is None:
                if existing != {} or marker.stat().st_mtime_ns > (receipts / marker.name).stat().st_mtime_ns:
                    raise ValueError("unconfirmed legacy marker")
            elif actual != fingerprint:
                raise ValueError("marker changed")
        todo.append((marker, existing is None))
    count = 0
    for marker, missing in todo:
        if missing:
            if not publish(receipts / marker.name, {"batch": batch}):
                raise ValueError("concurrent consumer")
            count += 1
        marker.unlink(missing_ok=True)
        (access / marker.name).unlink(missing_ok=True)
    return count


def maintain(root, protected=()):
    receipts = directory(root, "receipts")
    pending = directory(root, "pending")
    cutoff = time.time() - REPLAY_DAYS * 86400
    removed = 0
    for path in receipts.glob("*.json"):
        if not MARKER.fullmatch(path.name) or path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
            continue
        if path.stem not in protected and path.stat().st_mtime < cutoff:
            # A completed turn can have a leftover marker after a crash.
            (pending / path.name).unlink(missing_ok=True)
            path.unlink(missing_ok=True)
            removed += 1
    return removed
