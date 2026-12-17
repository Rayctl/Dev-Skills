"""Local CLI for the engineering-knowledge Skill. Python 3.10+, no network."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import time

import events
import knowledge
import source
import telemetry

VERSION = "1.0.0-rc.2"


class SetupError(ValueError):
    """Only use fixed, non-sensitive setup hints for the interactive caller."""


class RecoveryRequired(ValueError):
    """A verified batch must be settled without replaying its writes."""


def check_sessions(sessions, root, vault, scopes):
    if sessions is None:
        return
    path = Path(sessions)
    if (not path.is_absolute() or not scopes or any(path.is_relative_to(p) or p.is_relative_to(path)
                                                     for p in (root, vault, *scopes))):
        raise SetupError("会话目录须为独立的本机绝对路径，并同时指定观察范围。")


def init_runtime(root, vault, scopes, mode, sessions=None, *, create=False):
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        raise SetupError("初始化需要空目录。已初始化时直接运行 report。")
    if not vault.is_absolute() or ((not create or vault.exists()) and not vault.is_dir()):
        raise SetupError("请使用已有笔记库的绝对路径。")
    if vault.resolve() != vault:
        raise SetupError("请使用未重定向的笔记库规范路径。")
    for path in scopes:
        if not path.is_absolute() or not path.is_dir() or path.resolve() != path:
            raise SetupError("请用已有工作目录的绝对路径指定观察范围。")
    for path in (vault, *scopes):
        if path.resolve().is_relative_to(root) or root.is_relative_to(path.resolve()):
            raise SetupError("运行目录须与知识库、观察目录分开，不能互相嵌套。")
    if any(vault.is_relative_to(p.resolve()) or p.resolve().is_relative_to(vault) for p in scopes):
        raise SetupError("知识库与观察目录不能相同或互相嵌套。")
    if any((p / ".git").exists() or (p / ".obsidian").exists() for p in (root, *root.parents)):
        raise SetupError("运行目录位于 Git 或 Obsidian 库内。请改用库外的本地专用目录。")
    check_sessions(sessions, root, vault, scopes)
    if sessions:
        if not sessions.is_dir() or sessions.resolve() != sessions:
            raise SetupError("请指定已存在的本地 Codex sessions 目录。")
        events.ordinary(sessions, folder=True)
    if create:
        vault.mkdir(parents=True, exist_ok=True)
        events.directory(vault, "经验")
    root.mkdir(parents=True, exist_ok=True)
    settings = {"schema": 1, "vault": str(vault), "scopes": list(dict.fromkeys(map(str, scopes))),
                "logging": {**telemetry.LOG_DEFAULTS, "mode": mode}}
    if sessions:
        settings["sessions"] = str(sessions)
    if not events.publish(root / "config.json", settings):
        raise ValueError("runtime exists")
    return {"initialized": True, "scopes": len(settings["scopes"]), "logging": settings["logging"],
            "source_enabled": bool(sessions)}


def read_config(root):
    path = root / "config.json"
    if events.ordinary(path).st_size > 1024 * 1024:
        raise ValueError("unexpected config")
    config = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(config, dict) or config.get("schema") != 1:
        raise ValueError("schema")
    scopes = config.get("scopes")
    if not isinstance(scopes, list) or any(not isinstance(p, str) or not Path(p).is_absolute() for p in scopes):
        raise ValueError("scopes")
    vault = Path(config["vault"])
    if not vault.is_absolute() or vault.is_relative_to(root) or root.is_relative_to(vault):
        raise ValueError("vault")
    if scopes:
        check_sessions(config.get("sessions"), root, vault, [Path(s) for s in scopes])
    return config


def active_scopes(root, cfg):
    """Revoking or redirecting a configured folder cannot broaden the allowlist."""
    vault = Path(cfg["vault"])
    result = set()
    for value in cfg["scopes"]:
        path = Path(value)
        try:
            if (not path.is_dir() or path.resolve(strict=True) != path
                    or any(p.is_relative_to(path) or path.is_relative_to(p) for p in (vault, root))):
                continue
            result.add(events.scope_hash(path))
        except (OSError, RuntimeError, ValueError):
            continue
    return result


def set_mode(root, cfg, mode):
    cfg["logging"]["mode"] = mode
    with tempfile.NamedTemporaryFile(dir=root, delete=False, mode="w", encoding="utf-8") as stream:
        path = Path(stream.name)
        try:
            json.dump(cfg, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            os.replace(path, root / "config.json")
        finally:
            stream.close()
            path.unlink(missing_ok=True)


def report(status):
    health = status["health"]
    queue = status["queue"]
    if status["plans"] or queue["unlocated"]:
        print(f'活动计划 {status["plans"]}，缺少来源定位 {queue["unlocated"]} 轮，请检查恢复状态。')
    print(f'可用目录 {status["active_scopes"]}/{status["configured_scopes"]}，'
          f'待处理 {queue["sessions"]} 个会话、{queue["pending"]} 轮，无法处理 {queue["unavailable"]} 条')
    if not health:
        print("尚无有效健康快照，无法判断后台是否正常")
        return
    print(f'模式 {health.get("mode")}，最近日志状态 {health.get("log_status")}，'
          f'观察期复查时间 {health.get("review_due_at")}（UTC）')
    if health.get("review_due"):
        print("观察期已满。建议核对漏记、重试、待处理积压与样本质量，再决定是否切换 silent。")
    for name, label in (("hook","观察"), ("source","精确读取"), ("capture","沉淀"), ("index","索引"),
                        ("search","检索"), ("maintenance","维护"), ("sync","外部同步回报"),
                        ("backup","私库备份核验")):
        item = health.get("stages", {}).get(name, {})
        if not item:
            print(f"{label}  暂无记录")
            continue
        print(f'{label}  最近成功 {item.get("last_success_at","无")}  最近结果 {item.get("last_code")}  '
              f'失败 {item.get("failures",0)}  连续失败 {item.get("consecutive_failures",0)}  '
              f'重试 {item.get("retries",0)}' +
              (f'  平均 {item["duration_sum_ms"]/item["duration_samples"]:.1f} ms'
               if item.get("duration_samples") else ""))
    counts = health.get("stages", {}).get("capture", {}).get("counts", {})
    print("累计沉淀统计（新增和更新只计本版核实的文件）  " + "  ".join(
        f"{label} {counts.get(name,0)}" for name, label in
        (("sessions","会话批次"), ("checked_added","新增"), ("checked_updated","更新"),
         ("skipped","跳过"), ("private","隐私排除"), ("duplicates","重复"), ("discarded","旧轮次放弃"))))
    if not health.get("stages", {}).get("source", {}).get("successes"):
        print("尚无精确读取成功记录，自动沉淀未验证。")


def metrics(root, stage, start, code="OK", *, elapsed_ms=None, **counts):
    # No exception from optional reporting should turn a successful action into a failure.
    try:
        # Never confuse script invocation time with the duration of an external task.
        if stage not in ("capture", "sync"):
            elapsed_ms = round((time.monotonic() - start) * 1000)
        telemetry.record(root, stage, code=code, counts=counts, duration_ms=elapsed_ms)
    except Exception:
        pass


def checked_vault(cfg):
    vault = Path(cfg["vault"])
    events.ordinary(vault, folder=True)
    events.ordinary(vault / "经验", folder=True)
    return vault


def settle(root, cfg, path, scopes, start, *, elapsed_ms=None, **counts):
    import changes
    result = changes.settle(root, checked_vault(cfg), path, scopes)
    counts.update(sessions=1, added=result["added"], updated=result["updated"],
                  checked_added=result["added"], checked_updated=result["updated"])
    metrics(root, "capture", start, elapsed_ms=elapsed_ms, **counts)
    return result


def maintain(root, cfg, scopes, start):
    import changes
    events.repair_links(root)
    recovered = blocked = 0
    protected = set()
    unsafe = False
    receipts = events.directory(root, "receipts")
    for path in events.directory(root, "changes").glob("*.json"):
        try:
            plan = changes.read_plan(path)
            protected.update(plan["turns"])
            if "verified" in plan:
                settle(root, cfg, path, scopes, start)
                recovered += 1
            else:
                legacy = [events.receipt(receipts, k) for k in plan["turns"]]
                if all(r == {} for r in legacy):
                    path.unlink()
                    recovered += 1
                elif any(r is not None for r in legacy):
                    blocked += 1
        except (ValueError, OSError, KeyError, TypeError):
            # A broken plan must not cause us to discard its only receipt evidence.
            blocked += 1
            unsafe = True
    expired = 0 if unsafe else events.maintain(root, protected)
    metrics(root, "maintenance", start, "BLOCKED" if blocked else "OK")
    return {"expired_receipts": expired, "recovered": recovered, "blocked": blocked,
            "pruning_deferred": unsafe}


def recover(root, cfg, sid, scopes, start, legacy):
    import changes
    plan = changes._load(root, sid)
    if not plan:
        return {"confirmed": 0, "state": "NONE"}
    path = changes._state(root, sid)
    if "verified" not in plan:
        if not legacy:
            raise SetupError("尚无批次核验结果。先用 resume 检查目标和轮次。")
        pending = events.directory(root, "pending")
        receipts = events.directory(root, "receipts")
        paths = [pending / (k + ".json") for k in plan["turns"] if events.receipt(receipts, k) is None]
        turns = [events.read_event(p, scopes)["turn_id"] for p in paths]
        source.fetch(root, cfg.get("sessions"), paths, scopes, require_read=True)
        changes.seal(root, checked_vault(cfg), sid, turns, scopes, legacy=True)
    return settle(root, cfg, path, scopes, start)


def process(args, root, cfg, scopes, start):
    import changes
    action, sid = args.action, args.session
    if action == "recover":
        return recover(root, cfg, sid, scopes, start, args.legacy)
    if action == "release":
        if not args.confirm:
            raise SetupError("请先核对计划、已写文件和回执，仅在确认放弃计划后传 --confirm。")
        return changes.release(root, sid)
    turns = list(dict.fromkeys(args.turns))
    if action == "resume":
        return changes.describe(root, checked_vault(cfg), sid, turns, scopes)
    paths = events.live_paths(root, scopes, sid, turns)
    if action == "finish" and args.code == "OK" and changes.verified_for(root, sid, turns):
        if not paths:
            return {"confirmed": 0, "stale": True, "state": "VERIFIED", "next": "recover"}
        raise RecoveryRequired()
    if not paths:
        if action == "finish":
            return {"confirmed": 0, "stale": True}
        raise SetupError("待办已失效，请重新查询。")

    sessions = cfg.get("sessions")
    if action == "read":
        items = source.fetch(root, sessions, paths, scopes)
        metrics(root, "source", start, reads=len(items))
        return {"items": items}

    if action == "discard":
        if (not args.confirm or changes.has_plan(root, sid, turns)
                or any("stamp" in events.read_event(p, scopes) for p in paths)):
            raise SetupError("只允许明确确认后放弃没有来源定位且不属于写入计划的待办。")
        count = events.acknowledge(root, scopes, sid, turns)
        source.cleanup(root, paths)
        metrics(root, "capture", start, "SKIPPED", discarded=count)
        return {"discarded": count}
    if action == "finish" and args.code in ("NO_SOURCE", "FAILED", "RETRY", "BLOCKED"):
        metrics(root, "capture", start, args.code, elapsed_ms=args.elapsed_ms, failed=1, sessions=1)
        active = changes._load(root, sid) is not None
        return {"confirmed": 0, "retained": True, "has_plan": active,
                "next": "resume" if active else "pending"}

    if action == "cancel":
        return changes.cancel(root, sid, turns)

    # Privacy exclusions can be acknowledged without showing the turn to a model.
    if action != "finish" or args.code != "PRIVACY":
        source.fetch(root, sessions, paths, scopes, require_read=True)
    if action == "prepare":
        return changes.prepare(root, checked_vault(cfg), sid, turns, args.note)
    if action == "write":
        text = sys.stdin.buffer.read(1024 * 1024 + 1)
        if len(text) > 1024 * 1024:
            raise ValueError("oversize note")
        return changes.write(root, checked_vault(cfg), sid, turns, args.note,
                             text.decode("utf-8-sig"))

    counts = {"sessions": 1, "skipped": int(args.code != "OK"),
              "private": int(args.code == "PRIVACY"), "duplicates": int(args.duplicate)}
    if args.tokens is not None:
        counts["tokens"] = args.tokens
    if args.duplicate and args.code != "SKIPPED":
        raise ValueError("contradictory outcome")
    if args.code == "OK":
        path = changes.seal(root, checked_vault(cfg), sid, turns, scopes)
        return settle(root, cfg, path, scopes, start, elapsed_ms=args.elapsed_ms, **counts)
    if changes.has_plan(root, sid, turns):
        raise SetupError("本轮仍有写入计划，请核对未完成的写入。")

    n = events.acknowledge(root, scopes, sid, turns)
    result = {"confirmed": n, "stale": not n}
    if n == len(turns):
        metrics(root, "capture", start, args.code, elapsed_ms=args.elapsed_ms, **counts)
        try:
            source.cleanup(root, paths)
        except (OSError, ValueError):
            result["cleanup_required"] = True
    return result


def run(args, root, start):
    action = args.action
    if action in ("init", "setup"):
        result = init_runtime(root, args.vault, args.scope, args.mode, args.sessions,
                              create=action == "setup")
        metrics(root, "maintenance", start)
        if action == "init":
            return result

    cfg = read_config(root)
    if action in ("setup", "doctor", "hook-config"):
        import diagnostics
        if action == "hook-config":
            return diagnostics.hook(root)
        scopes = active_scopes(root, cfg)
        if action == "doctor":
            if args.probe is not None and len(args.probe) < 2:
                raise SetupError("探测需要会话 ID 和至少一个待办轮次 ID。")
            return diagnostics.doctor(root, cfg, scopes, args.hooks_file, args.probe)
        result["index"] = knowledge.rebuild(checked_vault(cfg), root)
        metrics(root, "index", start, failed=result["index"]["failed"])
        result["doctor"] = diagnostics.doctor(root, cfg, scopes)
        if scopes:
            result["hook_config"] = diagnostics.hook(root)
        return result
    if action == "mode":
        set_mode(root, cfg, args.value)
        metrics(root, "maintenance", start)
        return {"configured": args.value}
    scopes = active_scopes(root, cfg)
    if action == "observe":
        incoming = json.load(sys.stdin.buffer)
        if not isinstance(incoming, dict):
            raise ValueError("event")
        outcome = events.observe(root, scopes, incoming, cfg.get("sessions"))
        if outcome == "unlocated":
            metrics(root, "hook", start, "NO_SOURCE")
        elif outcome == "added":
            metrics(root, "hook", start)
        elif outcome == "duplicate":
            metrics(root, "hook", start, "SKIPPED", duplicates=1)
        return None

    if action in ("status", "report"):
        counts = events.batches(root, scopes)
        counts.pop("items")
        counts.pop("after")
        status = {"queue": counts, "health": telemetry.health(root),
                  "plans": len(list(events.directory(root, "changes").glob("*.json"))),
                  "active_scopes": len(scopes), "configured_scopes": len(cfg["scopes"])}
        if action == "report":
            return report(status)
        return status
    if action == "pending":
        return events.batches(root, scopes, idle=args.idle, after=args.after, limit=args.limit)
    if action == "maintain":
        return maintain(root, cfg, scopes, start)
    if action == "sync-result":
        metrics(root, "sync", start, args.code, elapsed_ms=args.elapsed_ms)
        return {"reported": args.code, "executes_git": False}
    if action in ("read", "prepare", "write", "resume", "cancel", "finish", "recover", "release", "discard"):
        return process(args, root, cfg, scopes, start)

    vault = checked_vault(cfg)
    if action == "index":
        result = knowledge.rebuild(vault, root)
        metrics(root, "index", start, **{k: result[k] for k in ("bytes", "failed", "skipped")})
        return result
    result = knowledge.search(vault, root, args.query)
    metrics(root, "search", start, matched=len(result["items"]))
    return result


def amount(s):
    value = int(s)
    if not 0 <= value <= 10**10:
        raise argparse.ArgumentTypeError("invalid count")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    cmds = parser.add_subparsers(dest="action", required=True)

    def command(name):
        item = cmds.add_parser(name)
        item.add_argument("root", type=Path, help="absolute local runtime directory")
        return item

    for action in ("init", "setup"):
        init = command(action)
        init.add_argument("vault", type=Path)
        init.add_argument("--scope", type=Path, action="append", default=[])
        init.add_argument("--sessions", type=Path)
        init.add_argument("--mode", choices=("debug", "normal", "silent"), default="normal")
    doctor = command("doctor")
    doctor.add_argument("--hooks-file", type=Path)
    doctor.add_argument("--probe", nargs="+", metavar="ID")
    command("hook-config")
    command("observe")
    pending = command("pending")
    pending.add_argument("--idle", type=amount, default=1800)
    pending.add_argument("--limit", type=int, default=10)
    pending.add_argument("--after", default="")
    tasks = {}
    for action in ("read", "resume", "cancel", "prepare", "write", "finish", "recover", "release", "discard"):
        task = command(action)
        tasks[action] = task
        task.add_argument("session")
        if action not in ("recover", "release"):
            task.add_argument("turns", nargs="+")
        if action in ("prepare", "write"):
            task.add_argument("--note", required=True, action="append" if action == "prepare" else "store")
    tasks["recover"].add_argument("--legacy", action="store_true")
    for action in ("release", "discard"):
        tasks[action].add_argument("--confirm", action="store_true")
    finish = tasks["finish"]
    finish.add_argument("--code", required=True, choices=("OK", "SKIPPED", "PRIVACY", "FAILED",
                                                         "NO_SOURCE", "RETRY", "BLOCKED"))
    finish.add_argument("--elapsed-ms", type=amount)
    finish.add_argument("--tokens", type=amount)
    finish.add_argument("--duplicate", action="store_true")
    sync = command("sync-result")
    sync.add_argument("--code", required=True, choices=("OK", "SKIPPED", "FAILED", "BLOCKED", "RETRY"))
    sync.add_argument("--elapsed-ms", type=amount)
    command("status")
    command("report")
    command("mode").add_argument("value", choices=("debug", "normal", "silent"))
    command("maintain")
    command("index")
    command("search").add_argument("query")
    args = parser.parse_args()
    start = time.monotonic()
    hook = args.action == "observe"
    if args.root == Path("-") and not hook:
        args.root = Path(os.environ.get("ENGINEERING_KNOWLEDGE_ROOT", ""))
    if not args.root.is_absolute():
        if hook:
            return 0
        parser.error("runtime must be absolute")
    root = None
    try:
        if args.root.absolute() != args.root.resolve():
            raise ValueError("runtime must be canonical")
        root = args.root.absolute()
        result = run(args, root, start)
    except Exception as error:
        code = "IO_ERROR" if isinstance(error, OSError) else "INVALID"
        if isinstance(error, source.Unavailable):
            code = "NO_SOURCE"
        if hook:
            # An unreadable/missing config is never an instruction to initialize a new runtime.
            if root and (root / "config.json").is_file():
                metrics(root, "hook", start, code)
            return 0
        if isinstance(error, RecoveryRequired):
            print(json.dumps({"action": "finish", "error": "VERIFIED", "confirmed": 0,
                              "next": "recover", "hint": "本批已核验，请执行 recover ROOT SESSION 完成收尾。"},
                             ensure_ascii=False), file=sys.stderr)
            return 1
        if root and args.action in ("search", "index", "maintain", "finish", "read") and (root / "config.json").is_file():
            metrics(root, {"maintain": "maintenance", "finish": "capture", "read": "source"}.get(args.action, args.action),
                    start, code)
        message = {"action": args.action, "error": code}
        if isinstance(error, knowledge.Sensitive):
            message.update(error="SENSITIVE", reason=str(error), retained=True)
        elif isinstance(error, SetupError):
            message["hint"] = str(error)
        elif isinstance(error, source.Unavailable):
            message.update(reason=str(error), retained=True)
        elif args.action == "doctor":
            message["hint"] = "请检查运行目录和 config.json，确认配置存在且未被重定向。"
        print(json.dumps(message, ensure_ascii=False), file=sys.stderr)
        return 1
    if result is not None:
        print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
