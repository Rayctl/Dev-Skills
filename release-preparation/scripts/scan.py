"""Find personal release candidates without switching branches or fetching objects."""
import os
import re
import stat
import subprocess
from datetime import date
from pathlib import Path


def git(repo, *args):
    env = {k: v for k, v in os.environ.items() if k not in {
        'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR',
        'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'}}
    env.update(GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0', GIT_NO_LAZY_FETCH='1')
    p = subprocess.run(['git', '-C', str(repo), *args], env=env, timeout=45,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise ValueError(f'git {args[0]} 失败，检查引用、对象或访问权限')
    return p.stdout.decode('utf-8').rstrip('\n')


def linked(path):
    return path.is_symlink() or bool(getattr(path.lstat(), 'st_file_attributes', 0)
                                     & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0))


def repositories(roots, errors):
    seen = set()

    def inaccessible(exc):
        errors.append(f'目录不可读 {exc.filename}')

    for root in roots:
        for parent, dirs, files in os.walk(root, onerror=inaccessible):
            path = Path(parent)
            if '.git' in dirs or '.git' in files:
                dirs.clear()
                if path.resolve() not in seen:
                    seen.add(path.resolve())
                    yield path
                continue
            for name in dirs.copy():
                try:
                    if linked(path / name):
                        dirs.remove(name)
                except OSError as exc:
                    inaccessible(exc)
                    dirs.remove(name)


def matches(branch, version):
    # Short dates accept the current year's full date, never a different year.
    if re.fullmatch(r'[0-9]{4}', version):
        year = str(date.today().year)
        for match in re.finditer(r'(?<!\d)(?:(\d{4})[-_./]?)?' + version + r'(?!\d)', branch):
            if match[1]:
                if match[1] == year:
                    return True
            elif not re.search(r'\d{4}[-_./]$', branch[:match.start()]):
                return True
        return False
    return bool(re.search(r'(?<![a-zA-Z0-9])' + re.escape(version) + r'(?![a-zA-Z0-9])', branch))


def refs(repo, live):
    if live:
        lines = git(repo, 'ls-remote', '--heads', 'origin').splitlines()
        return {ref.removeprefix('refs/heads/'): sha for sha, ref in
                (line.split('\t') for line in lines)}
    found = {}
    lines = git(repo, 'for-each-ref', '--format=%(refname)%09%(objectname)',
                'refs/heads', 'refs/remotes/origin').splitlines()
    for line in lines:
        ref, sha = line.split('\t')
        if ref == 'refs/remotes/origin/HEAD':
            continue
        name = ref.removeprefix('refs/heads/').removeprefix('refs/remotes/origin/')
        found.setdefault(name, set()).add(sha)
    return {name: next(iter(shas)) if len(shas) == 1 else None for name, shas in found.items()}


def changed(repo, *revs):
    return set(filter(None, git(repo, 'diff', '--no-ext-diff', '--no-textconv',
                                '--no-renames', '--name-only', '-z', *revs, '--').split('\0')))


SIGNALS = {
    '配置': r'@Value\b|@ConfigurationProperties|@Apollo|[gG]etProperty\(|\$\{',
    'DDL': r'\b(?:alter|create|drop)\s+(?:unique\s+)?(?:table|index)\b|@Column\b',
    '数据': r'\b(?:insert\s+into|update\s+\S+\s+set|delete\s+from)\b',
    '外部依赖': r'(?:\btopic|\bconsumerGroup|@Scheduled|@XxlJob|@FeignClient)\b',
}


def hints(repo, fork, tip, files):
    """Return line numbers only. Never emit configuration values in scan output."""
    found = {}
    for path in sorted(files):
        kinds = {}
        if path.lower().endswith(('.yml', '.yaml', '.properties', '.sql', '.xml')):
            kinds['配置或脚本文件'] = []
        if path.lower().endswith(('.java', '.kt', '.sql', '.xml', '.properties', '.yaml', '.yml')):
            patch = git(repo, '--literal-pathspecs', 'diff', '--no-ext-diff', '--no-textconv',
                        '--no-color', '--no-renames', '-U0', fork, tip, '--', path)
            position = None
            for line in patch.splitlines():
                match = re.match(r'^@@ -(\d+)(?:,\d+)? \+(\d+)', line)
                if match:
                    position = list(map(int, match.groups()))
                elif position and line.startswith(('+', '-')):
                    side = int(line[0] == '+')
                    for kind, pattern in SIGNALS.items():
                        if re.search(pattern, line[1:], re.I):
                            locations = kinds.setdefault(kind, [])
                            if len(locations) < 8:
                                locations.append(line[0] + str(position[side]))
                    position[side] += 1
        if kinds:
            found[path] = kinds
    return found


def evidence(repo, base, tip, identities):
    if git(repo, 'rev-parse', '--is-shallow-repository') == 'true':
        raise ValueError('浅克隆，无法确认完整提交范围')
    forks = git(repo, 'merge-base', '--all', base, tip).splitlines()
    if len(forks) != 1:
        raise ValueError('没有唯一共同祖先')
    final = changed(repo, forks[0], tip)
    authors = {(n.casefold(), e.casefold()) for n, e in identities}
    records = git(repo, 'log', '--format=%H%x00%P%x00%an%x00%ae', base + '..' + tip, '--')
    mine, merges, uncertain = [], [], []
    touched = set()
    for row in records.splitlines():
        sha, parents, name, email = row.split('\0')
        pair = name.casefold(), email.casefold()
        if pair not in authors:
            if any(pair[0] == n or pair[1] == e for n, e in authors):
                uncertain.append(sha)
            continue
        if len(parents.split()) != 1:
            merges.append(sha)
            continue
        mine.append(sha)
        touched.update(changed(repo, parents, sha))
    return dict(fork=forks[0], commits=mine, review_merges=merges, identity_uncertain=uncertain,
                hints=hints(repo, forks[0], tip, touched & final),
                files=sorted(touched & final), reverted_paths=sorted(touched - final),
                other_paths_count=len(final - touched), base_is_ancestor=base == forks[0])


def inspect(repo, cfg, version, branch=None, live=False):
    result = dict(repo=str(repo), source='origin' if live else 'local/cached')
    try:
        if Path(git(repo, 'rev-parse', '--show-toplevel')).resolve() != repo.resolve():
            raise ValueError('仓库根目录不一致')
        heads = refs(repo, live)
        if branch:
            candidates = [branch] if branch in heads else []
        else:
            candidates = sorted(b for b in heads if b != cfg['base'] and matches(b, version))
        if not candidates:
            return dict(result, status='no_match')
        if len(candidates) > 1:
            return dict(result, status='choose_branch', candidates=candidates)
        name = candidates[0]
        result.update(branch=name, base=heads.get(cfg['base']), tip=heads[name])
        if name == cfg['base'] or not result['base'] or not result['tip']:
            raise ValueError('缺少基线、基线与目标同名或本地和缓存引用不一致')
        if not branch and re.search(r'(?i)(?:jira|ticket|issue|bug|task|hotfix)[-_/]?\d', name):
            return dict(result, status='confirm_version')
        result.update(evidence(repo, result['base'], result['tip'], cfg['identities']))
        status = 'review' if result['files'] else 'no_personal_diff'
        if result['review_merges'] or result['identity_uncertain']:
            status = 'check_ownership'
        return dict(result, status=status)
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        return dict(result, status='unverified', reason=str(exc))


def scan(cfg, args):
    errors = []
    roots = [Path(r) for r in cfg['roots']]
    if args.repo:
        path = args.repo.resolve(strict=True)
        if not any(path.is_relative_to(root) for root in roots) or not (path / '.git').exists():
            raise ValueError('指定仓库不在登记范围或缺少 .git')
        repos = [path]
    else:
        repos = repositories(roots, errors)
    results = [inspect(repo, cfg, args.version, args.branch, args.live) for repo in repos]
    if not results:
        errors.append('未发现工作仓库')
    pending = any(r['status'] not in ('no_match', 'no_personal_diff', 'review') for r in results)
    return dict(repositories=results, errors=errors, needs_input=bool(
        errors or pending or (args.branch and any(r['status'] == 'no_match' for r in results))
        or not any(r['status'] != 'no_match' for r in results)))
