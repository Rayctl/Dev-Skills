"""Personal release preparation. Only init and update write local files."""
import argparse
import json
import os
from pathlib import Path
import re
import sys

import checklist
from scan import scan


def directory(value):
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise ValueError('请指定绝对目录')
    return path.resolve()


def initialize(args):
    roots = list(dict.fromkeys(directory(root) for root in args.root))
    if not all(root.is_dir() for root in roots):
        raise ValueError('仓库根目录不存在')
    output = directory(args.output)
    if any(not n.strip() or not e.strip() for n, e in args.identity):
        raise ValueError('请明确 Git 姓名和邮箱')
    data = dict(roots=[str(r) for r in roots], identities=args.identity,
                output=str(output), base=args.base)
    if args.config.exists():
        raise ValueError('已有配置，请先核对原文件，不自动覆盖')
    output.mkdir(parents=True, exist_ok=True)
    args.config.parent.mkdir(parents=True, exist_ok=True)
    with args.config.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
        stream.write('\n')
    return dict(config=str(args.config), output=str(output), base=args.base)


def main():
    home = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=home / 'release-preparation.json')
    commands = parser.add_subparsers(dest='cmd', required=True)
    init = commands.add_parser('init')
    init.add_argument('--root', action='append', required=True)
    init.add_argument('--identity', nargs=2, action='append', required=True, metavar=('NAME', 'EMAIL'))
    init.add_argument('--output', required=True)
    init.add_argument('--base', default='master')
    command = commands.add_parser('scan')
    for subcommand in [command, commands.add_parser('read'), commands.add_parser('update')]:
        subcommand.add_argument('version', help='本次清单版本，由用户指定')
    command.add_argument('--repo', type=Path, help='仅扫描指定仓库')
    command.add_argument('--branch', help='精确分支名，优先于版本匹配')
    command.add_argument('--live', action='store_true', help='只读查询 origin 的实际分支')
    args = parser.parse_args()
    if args.cmd == 'init':
        return initialize(args)
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', args.version) or re.fullmatch(
            r'(?i:con|nul|prn|aux|com[1-9]|lpt[1-9])', args.version):
        raise ValueError('版本只能用字母数字、横线或下划线，不能用路径或设备名')
    if not args.config.is_file():
        raise ValueError('尚未初始化，请先确认仓库根目录、Git 身份和清单输出目录')
    cfg = json.loads(args.config.read_text(encoding='utf-8-sig'))
    if args.cmd == 'scan':
        return scan(cfg, args)
    path = directory(cfg['output']) / (args.version + '.md')
    if args.cmd == 'read':
        return checklist.read(path)
    patch = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
    return checklist.update(path, patch)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    try:
        result = main()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        sys.exit(1 if result.get('needs_input') else 0)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print('未完成：' + str(exc), file=sys.stderr)
        sys.exit(2)
