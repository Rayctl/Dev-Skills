"""One local plan per session. Only active plans contain sanitized relative note names."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile

import events
import knowledge


def _claims(sid, turns):
    keys = sorted({events.key(sid, turn)[:-5] for turn in turns})
    if not keys:
        raise ValueError("empty batch")
    return keys


def _state(root, sid):
    return events.directory(root, "changes") / (events.digest(events.identifier(sid)) + ".json")


def _regular(path):
    try:
        events.ordinary(path)
    except FileNotFoundError:
        return False
    return True


def _envelope(plan):
    return {"plan": plan, "digest": events.digest(json.dumps(plan, sort_keys=True))}


def read_plan(path):
    if not events.MARKER.fullmatch(path.name):
        raise ValueError("unexpected plan")
    events.ordinary(path)
    row = json.loads(path.read_bytes())
    plan = row.get("plan") if isinstance(row, dict) else None
    if (not isinstance(plan, dict) or not plan.get("notes") or not plan.get("turns")
            or not isinstance(plan["turns"], list) or not isinstance(plan["notes"], dict)
            or any(not isinstance(k, str) or not re.fullmatch("[a-f0-9]{64}", k)
                   for k in [*plan["turns"], *plan["notes"]])
            or sorted(set(plan["turns"])) != plan["turns"]
            or any(not isinstance(v, dict) or "before" not in v for v in plan["notes"].values())
            or row != _envelope(plan)):
        raise ValueError("invalid plan")
    return plan


def _load(root, sid, turns=None, vault=None):
    path = _state(root, sid)
    if not _regular(path):
        if turns is None:
            return None
        raise ValueError("missing plan")
    plan = read_plan(path)
    if turns is None and "verified" not in plan:
        # The consumer can stop between acknowledging every turn and cleaning up.
        receipts = events.directory(root, "receipts")
        if all(events.receipt(receipts, key) == {} for key in plan["turns"]):
            path.unlink()
            return None
    if turns is not None and ("verified" in plan or plan["turns"] != _claims(sid, turns)):
        raise ValueError("different batch")
    if vault is not None and plan.get("vault") != events.digest(str(vault)):
        raise ValueError("different vault")
    return plan


def has_plan(root, sid, turns):
    plan = _load(root, sid)
    return bool(plan and set(plan["turns"]).intersection(_claims(sid, turns)))


def verified_for(root, sid, turns):
    """A late retry may name just the remaining turns. Never match an unrelated new one."""
    path = _state(root, sid)
    if not _regular(path):
        return False
    plan = read_plan(path)
    return "verified" in plan and set(_claims(sid, turns)).issubset(plan["turns"])


def resume(root, sid, turns):
    plan = _load(root, sid)
    if not plan:
        return []
    selected = [turn for turn in turns if events.key(sid, turn)[:-5] in plan["turns"]]
    left = {key for key in plan["turns"] if events.receipt(root / "receipts", key) is None}
    if not left.issubset({events.key(sid, t)[:-5] for t in selected}):
        raise ValueError("incomplete batch")
    return [t for t in selected if events.key(sid, t)[:-5] in left]


def _target(vault, note):
    parts = str(note).replace("\\", "/").split("/")
    if any(not p.strip(" .") or p.startswith(".") or p[-1] in " ." or
           re.search(r'[\x00-\x1f<>:"|?*]', p) or
           re.fullmatch(r"(?i)(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:LPT|COM)[1-9¹²³])",
                        p.split(".")[0].rstrip())
           for p in parts) or not parts[-1].lower().endswith(".md"):
        raise ValueError("invalid relative note")
    knowledge.check_sensitive(str(note))
    events.ordinary(vault, folder=True)
    path = vault / "经验"
    events.ordinary(path, folder=True)
    for part in parts[:-1]:
        path /= part
        events.ordinary(path, folder=True)
    return path / parts[-1], events.digest(os.path.normcase("/".join(parts)))


def _stamp(path):
    """Identity ties a published note to our staged file, even for identical external text."""
    if not _regular(path):
        return None
    with path.open("rb") as src:
        info = os.fstat(src.fileno())
        if not info.st_ino or info.st_nlink != 1 or not os.path.samestat(info, path.lstat()):
            raise ValueError("unstable file")
        content = hashlib.sha256(src.read()).hexdigest()
    return {"content": content, "file": events.digest(f"{info.st_dev}/{info.st_ino}/{info.st_mtime_ns}")}


def prepare(root, vault, sid, turns, notes):
    targets = {}
    for note in notes:
        path, key = _target(vault, note)
        if key in targets:
            raise ValueError("duplicate note")
        targets[key] = path
    if not targets:
        raise ValueError("missing targets")
    if not _load(root, sid):
        plan = {"turns": _claims(sid, turns), "vault": events.digest(str(vault)),
                "notes": {k: {"before": _stamp(p), "note": p.relative_to(vault / "经验").as_posix()}
                          for k, p in targets.items()}}
        if events.publish(_state(root, sid), _envelope(plan)):
            return {"prepared": len(targets), "resumed": False}
    # Never silently adopt external changes by resampling the baseline on retry.
    if _load(root, sid, turns, vault)["notes"].keys() != targets.keys():
        raise ValueError("different targets")
    return {"prepared": len(targets), "resumed": True}


def _save(path, plan):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(json.dumps(_envelope(plan)).encode())
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            tmp.close()
            Path(tmp.name).unlink(missing_ok=True)


def _staging(path, item):
    token = item["token"]
    if not re.fullmatch("[0-9a-f]{64}", token):
        raise ValueError("invalid nonce")
    return path.parent / (".ek-" + token + ".tmp")


def _paired(temp, path, item):
    if not temp.exists() or not path.exists():
        return False
    info = temp.lstat()
    return (stat.S_ISREG(info.st_mode) and info.st_nlink == 2
            and os.path.samestat(info, path.lstat())
            and events.digest(f"{info.st_dev}/{info.st_ino}/{info.st_mtime_ns}") == item["after"]["file"])


def _recover(path, item):
    """A crash after exclusive link publication may leave the staging name alive."""
    temp = _staging(path, item)
    if _paired(temp, path, item):
        temp.unlink()
    elif _stamp(temp) == item["after"]:
        # Intent was saved but the worker stopped before publication.
        temp.unlink()
    return _stamp(path) == item["after"]


def write(root, vault, sid, turns, note, text):
    plan = _load(root, sid, turns, vault)
    path, key = _target(vault, note)
    item = plan["notes"].get(key)
    if (not item or not isinstance(text, str)
            or not re.search(r"(?m)^ {0,3}##[ \t]+当前(?:判断|结论)[ \t]*\r?$", text)):
        raise ValueError("missing declared note or current judgment")
    knowledge.check_sensitive(text)
    content = text.encode("utf-8")
    digest = hashlib.sha256(content).hexdigest()
    if "after" in item:
        if _recover(path, item):
            if item["after"]["content"] != digest:
                raise ValueError("changed retry")
            return {"written": False, "resumed": True}
        if item.get("published"):
            raise ValueError("published note changed")
    if item["before"] and item["before"]["content"] == digest:
        raise ValueError("unchanged")
    if _stamp(path) != item["before"]:
        raise ValueError("concurrent modification")

    token = events.digest(os.urandom(32).hex())
    tmp = path.parent / (".ek-" + token + ".tmp")
    with tmp.open("xb") as stream:
        try:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            if not knowledge.validate_note(tmp):
                raise ValueError("invalid note")
            item.update(after=_stamp(tmp), token=token)
            if not item["after"] or item["after"]["content"] != digest:
                raise ValueError("staging changed")
            # Persist intent before publication. Retrying the same batch can prove a lost reply.
            _save(_state(root, sid), plan)
            _target(vault, note)
            if _stamp(tmp) != item["after"] or _stamp(path) != item["before"]:
                raise ValueError("concurrent modification")
            if item["before"]:
                os.replace(tmp, path)
            else:
                os.link(tmp, path)
        finally:
            stream.close()
            tmp.unlink(missing_ok=True)
    if _stamp(path) != item["after"]:
        raise ValueError("publication mismatch")
    item["published"] = True
    _save(_state(root, sid), plan)
    return {"written": True, "resumed": False}


def _names(vault, plan):
    if plan["vault"] != events.digest(str(vault)):
        raise ValueError("different vault")
    names = {k: item["note"] for k, item in plan["notes"].items() if "note" in item}
    if len(names) < len(plan["notes"]):
        # v0.2.0 stored hashes only. Unknown never-created names cannot be guessed.
        base = vault / "经验"
        stack = [base]
        while stack:
            folder = stack.pop()
            events.ordinary(folder, folder=True)
            for path in folder.iterdir():
                info = path.lstat()
                if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                    continue
                if stat.S_ISDIR(info.st_mode):
                    stack.append(path)
                elif stat.S_ISREG(info.st_mode):
                    name = path.relative_to(base).as_posix()
                    key = events.digest(os.path.normcase(name))
                    if key in plan["notes"]:
                        names[key] = name
    return names


def targets(vault, plan, *, repair=False):
    names = _names(vault, plan)
    result = []
    for key, item in plan["notes"].items():
        note = names.get(key)
        if note is None:
            result.append({"note": None, "state": "UNKNOWN"})
            continue
        path, actual = _target(vault, note)
        if actual != key:
            raise ValueError("different target")
        state = "CONFLICT"
        if "after" in item and repair:
            _recover(path, item)
        try:
            stamp = _stamp(path)
            if stamp is not None and stamp == item.get("after"):
                if (not item["before"] or stamp["content"] != item["before"]["content"]) and knowledge.validate_note(path):
                    state = "WRITTEN"
            elif not item.get("published") and stamp == item["before"]:
                state = "PENDING"
        except (ValueError, OSError):
            if repair:
                raise
            if "after" in item and _paired(_staging(path, item), path, item):
                state = "LINKED"
        result.append({"note": note, "state": state, "change": "update" if item["before"] else "add"})
    return result


def validate(vault, plan):
    rows = targets(vault, plan, repair=True)
    if any(row["state"] != "WRITTEN" for row in rows):
        raise ValueError("unverified note")
    added = sum(row["change"] == "add" for row in rows)
    return {"added": added, "updated": len(rows) - added}


def verify(root, vault, sid, turns):
    return validate(vault, _load(root, sid, turns, vault))


def describe(root, vault, sid, turns, scopes):
    selected = resume(root, sid, turns)
    plan = _load(root, sid)
    if not plan:
        return {"turn_ids": [], "state": "NONE", "targets": []}
    paths = events.live_paths(root, scopes, sid, selected)
    if len(paths) != len(selected):
        raise ValueError("inactive turn")
    rows = targets(vault, plan)
    state = "READY" if all(r["state"] in ("WRITTEN", "LINKED") for r in rows) else "IN_PROGRESS"
    if "verified" in plan:
        state = "VERIFIED"
    elif len(selected) < len(plan["turns"]):
        state = "LEGACY_PARTIAL"
    if any(r["state"] in ("UNKNOWN", "CONFLICT") for r in rows):
        state = "BLOCKED"
    return {"turn_ids": selected, "state": state, "targets": rows}


def seal(root, vault, sid, turns, scopes, *, legacy=False):
    """Persist the verification decision before publishing the first receipt."""
    path = _state(root, sid)
    plan = _load(root, sid) if legacy else _load(root, sid, turns, vault)
    if not plan or "verified" in plan:
        raise ValueError("missing active plan")
    pending = events.directory(root, "pending")
    receipts = events.directory(root, "receipts")
    markers = {}
    for key in plan["turns"]:
        receipt = events.receipt(receipts, key)
        if legacy and receipt == {}:
            markers[key] = None
        elif receipt is None:
            markers[key] = events.marker_digest(pending / (key + ".json"), scopes, path.stem)
        else:
            raise ValueError("unexpected receipt")
    if legacy and (all(markers.values()) or not any(markers.values())
                   or any("note" in item for item in plan["notes"].values())):
        raise ValueError("not a partial legacy plan")
    if sorted(k for k, v in markers.items() if v) != _claims(sid, turns):
        raise ValueError("unexpected live batch")
    counts = validate(vault, plan)
    plan["verified"] = {"markers": markers, "counts": counts, "owner": path.stem}
    _save(path, plan)
    return path


def settle(root, vault, path, scopes):
    """Safe to retry across process restarts; never write a note during settlement."""
    plan = read_plan(path)
    proof = plan["verified"]
    if (proof["owner"] != path.stem or sorted(proof["markers"]) != plan["turns"]
            or proof["counts"] != validate(vault, plan)):
        raise ValueError("verification changed")
    count = events.complete(root, scopes, path.stem, proof["markers"], _envelope(plan)["digest"])
    # Only the caller successfully retiring the plan may increment optional telemetry.
    path.unlink()
    return {"confirmed": count, "batch_size": len(plan["turns"]), "stale": False, **proof["counts"]}


def release(root, sid):
    """Explicit manual reconciliation. Never delete a note, a pending event or a receipt."""
    plan = _load(root, sid)
    if not plan:
        raise ValueError("no releasable plan")
    done = sum(events.receipt(root / "receipts", k) is not None for k in plan["turns"])
    _state(root, sid).unlink()
    return {"released": True, "confirmed": 0, "already_confirmed": done, "retained": True}


def cleanup(root, sid, turns):
    _load(root, sid, turns)
    _state(root, sid).unlink()


def cancel(root, sid, turns):
    plan = _load(root, sid, turns)
    if any("after" in item for item in plan["notes"].values()):
        raise ValueError("publication may have started")
    cleanup(root, sid, turns)
    return {"cancelled": True}
