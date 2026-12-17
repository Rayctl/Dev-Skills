"""One-way Markdown backup to an existing, dedicated private GitHub checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

import events
import knowledge
import observer


class Blocked(Exception):
    pass


def require(ok, reason):
    if not ok:
        raise Blocked(reason)


def regular(path, folder=False):
    try:
        return events.ordinary(path, folder=folder)
    except (ValueError, OSError, RuntimeError):
        raise Blocked("UNSAFE_PATH") from None


def components(name):
    parts = name.split("/")
    require(all(p and not p.startswith(".") and not p.endswith((" ", "."))
                and not re.search(r'[<>:"\\|?*\x00-\x1f]', p) for p in parts), "UNSAFE_PATH")
    return parts


def snapshot(vault, scope):
    """Scan only the bound vault. Check the exact bytes that will be staged."""
    files = {}
    pending = [vault if scope == "vault" else vault / "经验"]
    while pending:
        directory = pending.pop()
        regular(directory, True)
        for item in directory.iterdir():
            if item.name.startswith("."):
                continue
            info = item.lstat()
            flags = getattr(info, "st_file_attributes", 0)
            if flags & stat.FILE_ATTRIBUTE_HIDDEN:
                continue
            require(not (stat.S_ISLNK(info.st_mode) or flags & stat.FILE_ATTRIBUTE_REPARSE_POINT),
                    "UNSAFE_PATH")
            if stat.S_ISDIR(info.st_mode):
                pending.append(item)
            elif item.suffix.lower() == ".md":
                name = item.relative_to(vault).as_posix()
                components(name)
                require(regular(item).st_size <= 1024 * 1024, "TOO_LARGE")
                data = knowledge._read(item)
                knowledge.check_sensitive(name + "\n" + data.decode("utf-8-sig"))
                files[name] = data
    return files


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def check_visibility(github):
    # Pair initial owner confirmation with an anonymous Git access test before each upload.
    # A generic 404, proxy error, or rate limit is not evidence of privacy.
    url = f"https://github.com/{github}.git/info/refs?service=git-upload-pack"
    request = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=20):
            raise Blocked("PUBLIC_ACCESS")
    except urllib.error.HTTPError as e:
        with e:
            require(e.code == 401 and e.headers.get("WWW-Authenticate") == 'Basic realm="GitHub"',
                    "VISIBILITY_UNKNOWN")
    except OSError:
        raise Blocked("VISIBILITY_UNKNOWN") from None


def execute(cmd, cwd):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", GIT_LITERAL_PATHSPECS="1")
    result = subprocess.run(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
                            capture_output=True, timeout=100)
    require(result.returncode == 0, "GIT_FAILED")
    return result.stdout.decode("utf-8").rstrip("\r\n")


def git(cfg, *args):
    return execute(["git", "-c", "core.autocrlf=false", *args], cfg["repo"])


def digest(cfg):
    return events.digest(json.dumps(cfg, sort_keys=True))


def read_json(path):
    require(regular(path).st_size <= 1024 * 1024, "INVALID_CONFIG")
    data = json.loads(knowledge._read(path))
    require(isinstance(data, dict), "INVALID_CONFIG")
    return data


def save(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        handle.write(json.dumps(data, sort_keys=True).encode("ascii"))
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def validate(root, cfg):
    repo, vault = Path(cfg["repo"]), Path(cfg["vault"])
    settings = observer.read_config(root)
    require(str(observer.checked_vault(settings)) == str(vault), "VAULT_CHANGED")
    require(root.is_absolute() and repo.is_absolute() and Path(cfg["guard"]).is_absolute(), "UNSAFE_PATH")
    regular(repo, True)
    regular(repo / ".git", True)
    regular(Path(cfg["guard"]))
    for other in [root, vault, *map(Path, settings["scopes"]), *([Path(settings["sessions"])] if settings.get("sessions") else [])]:
        require(not (repo.is_relative_to(other) or other.is_relative_to(repo)), "OVERLAP")
    require(cfg["scope"] in ("vault", "notes"), "INVALID_SCOPE")
    components(cfg["folder"])
    require(re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_-][A-Za-z0-9_.-]*", cfg["github"]),
            "INVALID_REPOSITORY")
    branch = cfg["branch"]
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./-]*", branch), "INVALID_BRANCH")
    git(cfg, "check-ref-format", "refs/heads/" + branch)
    check_target(cfg)
    require(git(cfg, "rev-parse", "--show-object-format") == "sha1", "UNSUPPORTED_FORMAT")
    require(identity(cfg) == cfg["identity"], "IDENTITY_CHANGED")
    return vault


def identity(cfg, revision=None):
    if revision:
        actual = git(cfg, "show", "-s", "--format=%an <%ae>%n%cn <%ce>", revision).splitlines()
    else:
        actual = [git(cfg, "var", f"GIT_{role}_IDENT").rsplit(" ", 2)[0]
                  for role in ("AUTHOR", "COMMITTER")]
    require(len(actual) == 2 and all(re.fullmatch(
        r"[^<>\r\n]+ <(?:[0-9]+\+)?[a-zA-Z0-9-]+@users[.]noreply[.]github[.]com>", value, re.I)
        for value in actual), "IDENTITY_NOT_PRIVATE")
    return events.digest("\n".join(actual))


def check_target(cfg):
    expected = "git@github.com:" + cfg["github"] + ".git"
    require(git(cfg, "remote", "get-url", "--all", "origin") == expected and
            git(cfg, "remote", "get-url", "--push", "--all", "origin") == expected,
            "WRONG_REMOTE")
    require(git(cfg, "branch", "--show-current") == cfg["branch"] and
            git(cfg, "rev-parse", "--abbrev-ref", "@{upstream}") == "origin/" + cfg["branch"],
            "WRONG_BRANCH")
    require(git(cfg, "config", "--default=false", "--bool", "--get", "remote.origin.mirror") == "false", "MIRROR")


def guard(cfg, action, head):
    cmd = [sys.executable, "-B", "-X", "utf8", cfg["guard"], action, "--repo", cfg["repo"],
           "--expect-branch", cfg["branch"], "--expect-head", head]
    if action == "verify-push":
        cmd.extend(["--remote", "origin", "--branch", cfg["branch"]])
    result = execute(cmd, cfg["repo"])
    print(result, file=sys.stderr, flush=True)
    fields = dict(row.split(": ", 1) for row in result.splitlines() if ": " in row)
    require(fields.get("local") == head and fields.get("dirty") == "false" and
            fields.get("target") == "origin/" + cfg["branch"] and
            result.splitlines()[0] in ("STATUS CURRENT", "STATUS AHEAD"), "GUARD_FAILED")
    return fields["remote"]


def clean(cfg, head):
    check_target(cfg)
    require(git(cfg, "rev-parse", "HEAD") == head and
            not git(cfg, "status", "--porcelain", "--untracked-files=all", "--ignored"),
            "CHECKOUT_CHANGED")


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def differences(cfg, files):
    repo = Path(cfg["repo"])
    updates = {}
    for name, data in files.items():
        rel = cfg["folder"] + "/" + name
        here = repo
        for part in components(rel)[:-1]:
            here /= part
            if here.exists() or here.is_symlink():
                regular(here, True)
        path = repo / rel
        if path.exists() or path.is_symlink():
            regular(path)
            if knowledge._read(path) == data:
                continue
        updates[rel] = data
    return updates


def commit(cfg, head, updates):
    clean(cfg, head)
    for rel, data in updates.items():
        target = Path(cfg["repo"]) / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        regular(target.parent, True)
        if target.exists() or target.is_symlink():
            regular(target)
        target.write_bytes(data)
    names = sorted(updates)
    for i in range(0, len(names), 32):
        git(cfg, "add", "--", *names[i:i+32])
    changed = git(cfg, "diff", "--cached", "--no-renames", "--name-only", "-z", head)
    require(set(changed.rstrip("\0").split("\0")) == set(names), "INDEX_CHANGED")
    index = git(cfg, "ls-files", "--stage", "-z", "--", cfg["folder"])
    entries = dict(row.split("\t", 1)[::-1] for row in index.split("\0") if row)
    require(all(entries.get(n) == f"100644 {blob(data)} 0" for n, data in updates.items()),
            "CONTENT_CHANGED")
    check_target(cfg)
    tree = git(cfg, "write-tree")
    require(git(cfg, "rev-parse", "HEAD") == head, "CHECKOUT_CHANGED")
    git(cfg, "commit", "-m", "docs: 备份个人知识库 Markdown")
    new = git(cfg, "rev-parse", "HEAD")
    require(git(cfg, "show", "-s", "--format=%P %T", new) == head + " " + tree, "COMMIT_CHANGED")
    require(identity(cfg, new) == cfg["identity"], "IDENTITY_CHANGED")
    clean(cfg, new)
    return new


def state_path(root):
    return root / "backup-state.json"


def plan_clear(root):
    require(not any(events.directory(root, "changes").glob("*.json")), "WRITER_ACTIVE")


def prepare(root, cfg, pin, *, write=False):
    require(digest(cfg) == pin, "BINDING_CHANGED")
    vault = validate(root, cfg)
    plan_clear(root)
    files = snapshot(vault, cfg["scope"])
    state = read_json(state_path(root))
    require(state["pin"] == pin, "BINDING_CHANGED")
    head = git(cfg, "rev-parse", "HEAD")
    require(head == state.get("pending", state["base"]), "CHECKOUT_CHANGED")
    clean(cfg, head)
    check_visibility(cfg["github"])
    remote = guard(cfg, "check", head)
    require(remote in (state["base"], head), "REMOTE_CHANGED")
    if remote == head and "pending" in state:
        if write:
            save(state_path(root), {"base": head, "pin": pin})
    updates = differences(cfg, files)
    if remote != head:
        # Never publish a failed attempt after it was edited or removed from the vault.
        changed = git(cfg, "diff", "--name-only", "--no-renames", "-z", remote, head)
        allowed = {cfg["folder"] + "/" + n for n in files}
        require(not updates and set(changed.rstrip("\0").split("\0")) <= allowed, "PENDING_CHANGED")
    elif updates and write:
        plan_clear(root)
        head = commit(cfg, head, updates)
        save(state_path(root), {"base": remote, "pin": pin, "pending": head})
    return {"head": head, "remote": remote, "files": len(files), "changes": len(updates),
            "pending": remote != head}


def send(root, cfg, pin, info):
    head = info["head"]
    if info["pending"]:
        require(identity(cfg, head) == cfg["identity"], "IDENTITY_CHANGED")
        plan_clear(root)
        check_visibility(cfg["github"])
        clean(cfg, head)
        print("verify-push: target origin/" + cfg["branch"] + " " + head, file=sys.stderr, flush=True)
        remote = guard(cfg, "verify-push", head)
        require(remote == info["remote"], "REMOTE_CHANGED")
        clean(cfg, head)
        git(cfg, "-c", "push.followTags=false", "push", "--no-follow-tags", "origin",
            head + ":refs/heads/" + cfg["branch"])
    ref = "refs/heads/" + cfg["branch"]
    check_target(cfg)
    require(git(cfg, "ls-remote", "--exit-code", "origin", ref) == head + "\t" + ref,
            "UNVERIFIED")
    save(state_path(root), {"base": head, "pin": pin})
    return {"status": "VERIFIED" if info["pending"] else "UNCHANGED",
            "head": head, "files": info["files"]}


def configure(root, args):
    require(args.confirm_private, "CONFIRM_PRIVATE")
    cfg = {"repo": str(args.repo), "vault": observer.read_config(root)["vault"],
           "folder": args.folder, "github": args.github, "branch": args.branch,
           "scope": args.scope, "guard": str(args.guard)}
    regular(args.repo, True)
    regular(args.repo / ".git", True)
    cfg["identity"] = identity(cfg)
    validate(root, cfg)
    head = git(cfg, "rev-parse", "HEAD")
    clean(cfg, head)
    check_visibility(cfg["github"])
    require(guard(cfg, "check", head) == head, "REMOTE_CHANGED")
    # On migration, never replace different existing remote files on first binding.
    local = snapshot(Path(cfg["vault"]), cfg["scope"])
    for rel in differences(cfg, local):
        require(not (Path(cfg["repo"]) / rel).exists(), "INITIAL_CONFLICT")
    pin = digest(cfg)
    require(not state_path(root).exists(), "ALREADY_CONFIGURED")
    require(events.publish(root / "backup.json", cfg), "ALREADY_CONFIGURED")
    require(events.publish(state_path(root), {"pin": pin, "base": head}), "ALREADY_CONFIGURED")
    return {"status": "CONFIGURED", "pin": pin, "head": head, "files": len(local)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("configure", "preview", "prepare", "run"):
        command = actions.add_parser(action)
        command.add_argument("root", type=Path)
        if action == "configure":
            command.add_argument("--repo", required=True, type=Path)
            command.add_argument("--guard", required=True, type=Path)
            command.add_argument("--github", required=True)
            command.add_argument("--branch", required=True)
            command.add_argument("--folder", required=True)
            command.add_argument("--scope", choices=("notes", "vault"), default="notes")
            command.add_argument("--confirm-private", action="store_true")
        elif action != "preview":
            command.add_argument("--pin", required=True)
    args = parser.parse_args()
    root = args.root
    start = time.monotonic()
    try:
        regular(root, True)
        if args.action == "configure":
            result = configure(root, args)
        else:
            cfg = read_json(root / "backup.json")
            pin = digest(cfg) if args.action == "preview" else args.pin
            info = prepare(root, cfg, pin, write=args.action != "preview")
            result = info
            if args.action == "run":
                result = send(root, cfg, pin, info)
                observer.metrics(root, "backup", start)
    except Exception as err:
        code = str(err) if isinstance(err, Blocked) else (
            "SENSITIVE" if isinstance(err, knowledge.Sensitive) else "INVALID_OR_IO")
        if args.action == "run" and root.is_absolute() and root.resolve() == root and (root / "config.json").is_file():
            observer.metrics(root, "backup", start, "BLOCKED")
        print(json.dumps({"status": "BLOCKED", "reason": code}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
