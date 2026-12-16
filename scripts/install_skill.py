"""Install runtime resources into a NEW directory; never overwrite a local skill."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import sys
from urllib.parse import quote, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ('java-code-design-and-development', 'git-safe-collaboration',
          'prd-business-understanding', 'code-change-review', 'release-preparation')
RESOURCE_DIRS = {'references', 'scripts', 'agents', 'assets'}


def install(source, skill, destination):
    source = source.resolve()
    base = source / skill
    if skill not in SKILLS or not (base / 'SKILL.md').is_file():
        raise ValueError('Unknown skill or missing SKILL.md')
    if base.is_symlink() or not base.resolve().is_relative_to(source) or getattr(base.lstat(), 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0):
        raise ValueError('Linked skill roots are not supported')
    if destination.exists() or destination.is_symlink():
        raise ValueError('Destination must not exist; compare and preserve local changes before updating')
    if destination.resolve().is_relative_to(source):
        raise ValueError('Destination must be outside the source repository')
    selected = {}
    for path in sorted(base.rglob('*')):
        relative = path.relative_to(base)
        if '__pycache__' in relative.parts or path.suffix in {'.pyc', '.pyo'}:
            continue
        if relative.parts[0] not in RESOURCE_DIRS and relative.as_posix() not in {'SKILL.md', 'README.md', 'LICENSE'}:
            continue
        if path.name.startswith('test_') and path.suffix == '.py':
            continue
        if path.is_symlink() or getattr(path.lstat(), 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0):
            raise ValueError('Linked resources are not supported: ' + str(relative))
        if path.is_file():
            selected[relative.as_posix()] = path
    selected['LICENSE'] = source / 'LICENSE'
    payloads = {}
    for relative, path in selected.items():
        raw = path.read_bytes()
        if path.suffix == '.md':
            # Maintenance links point back to the source repo; runtime links stay local.
            def link(match):
                target = match.group(2).strip('<>')
                parts = urlsplit(target)
                if parts.scheme or parts.netloc or not parts.path:
                    return match.group(0)
                resolved = (path.parent / unquote(parts.path)).resolve()
                if not resolved.is_relative_to(source):
                    return match.group(0)
                if resolved.is_relative_to(base) and resolved.relative_to(base).as_posix() in selected:
                    return match.group(0)
                url = 'https://github.com/Rayctl/Dev-Skills/blob/main/' + quote(resolved.relative_to(source).as_posix())
                if parts.fragment:
                    url += '#' + parts.fragment
                return '[' + match.group(1) + '](' + url + ')'
            raw = re.sub(r'\[([^\]\n]*)\]\((<[^>]+>|[^\s)]+)\)', link, raw.decode('utf-8')).encode('utf-8')
        payloads[relative] = raw
    destination.mkdir(parents=True)
    for relative, raw in payloads.items():
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    manifest = {p: hashlib.sha256(data).hexdigest() for p, data in payloads.items()}
    (destination / 'installation-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return {'status': 'INSTALLED', 'files': len(payloads), 'bytes': sum(map(len, payloads.values()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skill', required=True, choices=SKILLS)
    parser.add_argument('--destination', required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(install(ROOT, args.skill, args.destination)))
    except (ValueError, OSError) as error:
        print('ERROR: ' + str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
    sys.stderr.reconfigure(encoding='utf-8', errors='backslashreplace')
    sys.exit(main())
