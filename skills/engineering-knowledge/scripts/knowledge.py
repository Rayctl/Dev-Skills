"""Small, disposable Markdown search index. No external parsers or hosted services."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile


_SCHEMA = 4
_STATUS = {"已观察", "个人观点", "待验证", "已否定", "已验证"}
_CURRENT = {"当前判断", "当前结论"}
_REVISED = {"后续修正", "修正后的认知", "修正后", "修正"}
_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*?)\s*$")
_LINKS = re.compile(r"!?\[\[[^\]\n]*\]\]|!?\[[^\]\n]*\]\([^\n)]*\)")
_LOCAL = re.compile(r"(?i)(?:file://|[a-z]:[\\/](?!/)|\\\\[^\\]+\\|/(?:Users|home|mnt|var|tmp|root|etc|opt)/)")
_SECRET = re.compile(
    r"(?i)(?:[a-z0-9_.+-]{1,64}@[a-z0-9.-]+\.[a-z]{2,}|-----BEGIN [\w ]*PRIVATE KEY"
    r"|(?<![a-z0-9_])bearer[ \t]+(?!token(?:\s|$|[\u3400-\u9fff，。！？、,;!?)\]]|\.(?=\s|$)))\S+"
    r"|(?:password|passwd|secret|token|api[_-]?key|密码|口令)"
    r"""['"]?[ \t]*[:=][ \t]*\S+)""")
_URL = re.compile(r"""(?i)https?://[^\s<>"'‘’“”\x60，。；！？、（）)\]]*""")
# No DNS requests. A hostname that merely looks public isn't evidence of authorization.
_PUBLIC_DOC = re.compile(
    r"https://(?:example\.(?:com|org)|www\.rfc-editor\.org|datatracker\.ietf\.org|"
    r"docs\.python\.org|docs\.oracle\.com|developer\.mozilla\.org|docs\.spring\.io)"
    r"(?P<path>/[a-z0-9._~/-]*)?(?:#[a-z0-9._~-]+)?"
    r"(?P<prose>[\u3400-\u9fff]*)", re.ASCII | re.I)


class Sensitive(ValueError):
    """A fixed reason is safe to report. Never include the offending text."""


def _strip_reference(match):
    """Keep adjoining Chinese prose, but never shorten a hostname or query to make it pass."""
    ref = _PUBLIC_DOC.fullmatch(match.group())
    if not ref or (ref["prose"] and not ref["path"]):
        raise Sensitive("URL_REVIEW")
    return " " + ref["prose"]


def check_sensitive(text):
    """Reject obvious leaks. The caller still reviews meaning and provenance."""
    if "\x00" in text or _SECRET.search(text):
        raise Sensitive("SECRET_OR_EMAIL")
    filtered = _URL.sub(_strip_reference, text)
    if _LOCAL.search(filtered):
        raise Sensitive("LOCAL_PATH")
    return filtered


def _linked(info):
    # Windows junctions are reparse points, not necessarily symbolic links.
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def _single(info):
    return stat.S_ISREG(info.st_mode) and not _linked(info) and info.st_nlink == 1


def _read(path):
    info = path.lstat()
    if not _single(info) or not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError("invalid file")
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        if not _single(opened) or not os.path.samestat(info, opened):
            raise ValueError("file changed")
        return stream.read()


def _snapshot(vault):
    """Check names and timestamps every time without reading every note body."""
    notes = vault / "经验"
    if _linked(notes.lstat()) or not notes.is_dir():
        raise ValueError("invalid notes directory")
    pending, files = [notes], []
    skipped = 0
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                info = entry.stat(follow_symlinks=False)
                if _linked(info):
                    skipped += 1
                elif stat.S_ISDIR(info.st_mode):
                    pending.append(entry.path)
                elif stat.S_ISREG(info.st_mode) and entry.name.lower().endswith(".md"):
                    # DirEntry.stat may omit the link count on Windows.
                    info = os.lstat(entry.path)
                    if not _single(info):
                        skipped += 1
                        continue
                    files.append((entry.path, info.st_mtime_ns, info.st_size))
    files.sort()
    # Never write paths to the cache.
    stamp = hashlib.sha256(repr((_SCHEMA, files, skipped)).encode()).hexdigest()
    return files, stamp, skipped


def _judgment(text):
    """Use explicit current prose only. Older untitled judgments get one paragraph."""
    text = re.sub(r"<!--.*?(?:-->|\Z)|%%.*?(?:%%|\Z)", " ", text, flags=re.S)
    intro, current, revised = [], None, None
    target = intro
    fence = None
    for line in text.splitlines():
        stripped = line.strip()
        if fence:
            if stripped.startswith(fence) and not stripped.strip(fence[0]):
                fence = None
            continue
        block = re.match(r"(`{3,}|~{3,})", stripped)
        if block:
            fence, target = block[1], None
            continue
        heading = _HEADING.match(line)
        if heading:
            level, name = heading.groups()
            if level == "##" and name in _CURRENT:
                current = target = []
            elif level == "##" and name in _REVISED:
                revised = target = []
            elif level != "#" or target is not intro or intro:
                target = None
        elif target is not None:
            if (target is intro and intro and not stripped) or line.startswith(("    ", "\t")):
                target = None
            elif stripped:
                target.append(stripped)
    section = current if current is not None else revised if revised is not None else intro
    judgment = " ".join(_LINKS.sub(" ", "\n".join(section)).split())
    if not judgment or judgment.startswith("#"):
        raise ValueError("missing judgment")
    # Legacy notes did not designate a section for wider indexing.
    return judgment[:95] if section is intro else judgment


def _extract(path):
    text = _read(path).decode("utf-8-sig").replace("\r\n", "\n")
    check_sensitive(path.stem)
    status = "待验证"
    if text.startswith("---\n"):
        lines = text.splitlines()
        end = lines.index("---", 1)
        # Only a top-level scalar status is supported. No YAML execution.
        for line in lines[1:end]:
            if line.startswith("status:"):
                status = line.split(":", 1)[1].strip().strip("'\"")
                if status not in _STATUS:
                    raise ValueError("unknown status")
        text = "\n".join(lines[end + 1:])
    if status == "已否定":
        return None
    current = _judgment(text)
    current = " ".join(check_sensitive(current).split())
    if not current:
        raise ValueError("missing judgment")
    return {"title": path.stem, "status": status, "current": current}


def _brief(row):
    return {"title": row["title"][:60], "status": row["status"], "summary": row["current"][:95]}


def validate_note(path):
    """Validate a single canonical local file. Caller checks the authorized parent."""
    row = _extract(Path(path))
    return _brief(row) if row else None


def _load(path, stamp):
    try:
        header, body = _read(path).split(b"\n", 1)
        meta = json.loads(header)
        if (not isinstance(meta, dict) or meta.get("schema") != _SCHEMA
                or meta.get("stamp") != stamp):
            return None
        if any(type(meta.get(k)) is not int or meta[k] < 0
               for k in ("indexed", "skipped", "failed")):
            return None
        if meta.get("digest") != hashlib.sha256(body).hexdigest():
            return None
        rows = [json.loads(line) for line in body.splitlines()]
        for row in rows:
            if (not isinstance(row, dict) or set(row) != {"title", "status", "current"}
                    or not all(isinstance(v, str) and v for v in row.values())
                    or row["status"] not in _STATUS or row["status"] == "已否定"):
                return None
            check_sensitive(row["title"])
            check_sensitive(row["current"])
        if len(rows) == meta["indexed"]:
            return meta, rows
    except (FileNotFoundError, ValueError):
        pass
    return None


def _check_location(path):
    if _linked(path.parent.lstat()):
        raise ValueError("invalid index directory")
    try:
        if not _single(path.lstat()):
            raise ValueError("invalid index file")
    except FileNotFoundError:
        pass


def _index(vault, root, *, refresh):
    vault, root = Path(vault).absolute(), Path(root).absolute()
    if (vault.resolve() != vault or root.resolve() != root
            or root.is_relative_to(vault) or vault.is_relative_to(root)):
        raise ValueError("vault and runtime must be separate local directories")
    files, stamp, skipped = _snapshot(vault)
    directory = root / "indexes"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "knowledge.jsonl"
    _check_location(path)
    saved = None if refresh else _load(path, stamp)
    if saved:
        meta, rows = saved
        size = path.stat().st_size
    else:
        rows = []
        failed = 0
        for name, _, _ in files:
            try:
                row = _extract(Path(name))
                if row:
                    rows.append(row)
                else:
                    skipped += 1
            except (OSError, ValueError):
                failed += 1
        body = b"".join((json.dumps(row, ensure_ascii=False) + "\n").encode() for row in rows)
        meta = {"schema": _SCHEMA, "stamp": stamp, "digest": hashlib.sha256(body).hexdigest(),
                "indexed": len(rows), "skipped": skipped, "failed": failed}
        payload = json.dumps(meta).encode() + b"\n" + body
        size = len(payload)
        with tempfile.NamedTemporaryFile(dir=directory, delete=False) as tmp:
            temp = Path(tmp.name)
            try:
                tmp.write(payload)
                tmp.close()
                _check_location(path)
                os.replace(temp, path)
            finally:
                tmp.close()
                temp.unlink(missing_ok=True)
    result = {k: meta[k] for k in ("indexed", "skipped", "failed")}
    return {**result, "bytes": size}, rows


def rebuild(vault: Path, root: Path) -> dict:
    """Force reindex, including edits that preserve both timestamps and byte count."""
    return _index(vault, root, refresh=True)[0]


_HAN = re.compile(r"[\u3400-\u9fff]+")
_IDENT = re.compile(r"[a-z0-9_]+(?:[.-][a-z0-9_]+)*(?:\+\+|#)?")
_FILLER = re.compile(r"什么时候|应该|如何|怎么|是否|能否|可以|何时|为什么|怎样|的关联|的关系")
# A shared generic verb alone is weak evidence for a topic match.
_GENERIC = {"关联", "关系", "联系", "处理", "控制", "解决", "防止", "避免", "使用",
            "问题", "方法", "方案", "设计", "系统", "管理", "实现", "进行", "需要"}


def _query(words):
    query = _FILLER.sub(" ", words.casefold())
    ids = set(_IDENT.findall(query))
    pieces = set(_HAN.findall(query))
    phrases = {s for s in pieces if len(s) > 1 and s not in _GENERIC}
    if not phrases and not ids:
        phrases = pieces
    if not phrases and not ids:
        raise ValueError("empty query")
    grams = {s[i:i+2] for s in phrases for i in range(len(s) - 1)}
    return phrases, grams - _GENERIC - phrases, ids


def _score(row, phrases, grams, ids):
    title, body = row["title"].casefold(), row["current"].casefold()
    title_ids = set(_IDENT.findall(title)) if ids else set()
    body_ids = set(_IDENT.findall(body)) if ids else set()
    exact = 3 * (sum(s in title for s in phrases) + len(ids & title_ids))
    exact += sum(s in body for s in phrases) + len(ids & body_ids)
    title_hits = sum(g in title for g in grams)
    body_hits = sum(g in body for g in grams)
    # A lone body bigram from a long question returns too many unrelated notes.
    if not exact and not title_hits and body_hits == 1 and len(grams) > 3:
        return 0
    return 4 * exact + 3 * title_hits + body_hits


def search(vault: Path, root: Path, words: str) -> dict:
    """Rank lexical candidates. A match does not establish equivalence."""
    terms = _query(words)
    result, rows = _index(vault, root, refresh=False)
    candidates = []
    for row in rows:
        score = _score(row, *terms)
        if score:
            candidates.append((score, row))
    candidates.sort(key=lambda pair: -pair[0])
    items = [_brief(row) for _, row in candidates[:3]]
    return {**result, "matched": len(items), "items": items}
