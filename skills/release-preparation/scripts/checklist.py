"""Editable release tasks with a compact Markdown view and legacy table reader."""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

LEGACY = '<!-- release-preparation:v1 -->'
START = '<!-- release-preparation:v2 -->'
DATA = '<!-- release-data'
END = '<!-- /release-preparation -->'
HEADER = '| ID | 项目 | 类型 | 资源定位 | 操作与目标 | 用途与依据 | 顺序与验证 | QA4 | PR | PRO |'
FIELDS = ('id', 'project', 'kind', 'resource', 'action', 'evidence', 'order', 'qa4', 'pr', 'pro')
ENV = FIELDS[-3:]
STATUS = ('[ ]', '[x]', '[?]', '-')
OPTIONAL = {'group', 'format', 'content'}
SECTIONS = ('Apollo 配置', '数据库 DDL / DML', '其他提醒')


def cell(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError('清单字段必须为非空文本，不能有首尾空白')
    if any(c in value for c in '\r\n') or '<!--' in value or len(value.splitlines()) != 1:
        raise ValueError('说明只接受单行文本，禁止 HTML 注释')
    return value


def identity(key):
    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,80}', key):
        raise ValueError('ID 应为稳定的英文、数字、点、横线或下划线组合')
    return key


def validate(item):
    if not set(FIELDS) <= item.keys() or item.keys() - set(FIELDS) - OPTIONAL:
        raise ValueError('清单字段不完整或有未知字段')
    for key in item.keys() - {'content'}:
        cell(item[key])
    if 'content' in item or 'format' in item:
        content = item.get('content')
        if item.get('format') not in ('properties', 'json', 'json-entry', 'sql', 'text'):
            raise ValueError('需要指定代码块格式')
        if not isinstance(content, str) or not content.strip() or any(
                x in content for x in ('```', '<!--', '\r', '\0')):
            raise ValueError('代码块必须是非空 LF 文本，不含围栏或标记')
        if item['format'] == 'json':
            json.loads(content)
        if item['format'] == 'json-entry':
            if len(json.loads('{' + content + '}')) != 1:
                raise ValueError('追加片段只允许一个 JSON 键值对')
    identity(item['id'])
    if any(item[k] not in STATUS for k in ENV):
        raise ValueError('环境只能填 [ ]、[x]、[?] 或 -')
    return item


def section(item):
    if item['kind'].lower() == 'apollo':
        return 0
    if item['kind'].upper() in ('SQL', 'DDL', 'DML'):
        return 1
    return 2


def render(items, target):
    # Keep the same order within each application, including ordered SQL scripts.
    groups = {}
    for item in items:
        group = item.get('group', item['project']) if section(item) != 2 else ''
        groups.setdefault((section(item), group), []).append(item)
    lines, boxes = [], []
    for index, title in enumerate(SECTIONS):
        heading = True
        for (category, group), entries in groups.items():
            if category != index:
                continue
            for item in entries:
                envs = [e for e in ENV if (not target or e == target) and item[e] != '-']
                if not envs:
                    continue
                if heading:
                    suffix = ' · ' + target.upper() if target and not lines else ''
                    lines.extend(['## ' + title + suffix, ''])
                    heading = False
                if group:
                    lines.extend(['### ' + group, ''])
                    group = ''
                for env in envs:
                    boxes.append((len(lines), item, env))
                    prefix = '' if target else env.upper() + ' · '
                    mark = '[x]' if item[env] == '[x]' else '[ ]'
                    action = item['action']
                    if 'content' not in item and index != 2 and item['resource'] not in action:
                        action = f"`{item['resource']}` {action}"
                    lines.append(f"- {mark} {prefix}{action}")
                if 'content' in item:
                    lang = 'text' if item['format'] == 'json-entry' else item['format']
                    lines.extend(['', '```' + lang, *item['content'].split('\n'), '```'])
                if item['order'] != '-':
                    lines.extend(['', '> ' + item['order']])
                if 'content' in item or item['order'] != '-':
                    lines.append('')
        if lines and lines[-1]:
            lines.append('')
    return lines, boxes


def encode(rows, target):
    lines, boxes = render(rows.values(), target)
    shown = {item['id'] for _, item, _ in boxes}
    # Store provenance once below the tasks. Even SQL with Markdown syntax stays verbatim.
    meta = {'target': target, 'items': []}
    for row in rows.values():
        record = row.copy()
        if 'content' in row and row['id'] in shown:
            record['digest'] = hashlib.sha256(record.pop('content').encode()).hexdigest()
        meta['items'].append(record)
    payload = json.dumps(meta, ensure_ascii=False, separators=(',', ':')).replace('--', r'\u002d\u002d')
    return '\n'.join([START, *lines, DATA, payload, '-->', END])


def decode(body):
    visible, sep, data = body.replace('\r\n', '\n').partition(DATA + '\n')
    if not sep or not data.endswith('\n-->\n'):
        raise ValueError('清单元数据不完整')
    meta = json.loads(data.removesuffix('\n-->\n'))
    target = meta['target']
    if target is not None and target not in ENV:
        raise ValueError('无效的清单环境')
    blocks = {hashlib.sha256(b.encode()).hexdigest(): b for b in
              re.findall(r'^```\w+\n([\s\S]*?)\n```$', visible, re.M)}
    rows = {}
    for item in meta['items']:
        if 'digest' in item:
            content = blocks.get(item.pop('digest'))
            if content is None:
                raise ValueError('代码块已手改，请核对内容后再更新')
            item['content'] = content
        validate(item)
        if item['id'] in rows:
            raise ValueError('已有重复 ID')
        rows[item['id']] = item
    lines, boxes = render(rows.values(), target)
    actual = visible.removeprefix('\n').split('\n')[:-1]
    if len(actual) != len(lines):
        raise ValueError('受管区域有手工改动，请先核对')
    for pos, item, env in boxes:
        mark = actual[pos][2:5].lower()
        if mark == '[x]':
            item[env] = '[x]'
        elif mark == '[ ]' and item[env] == '[x]':
            item[env] = '[ ]'
        if mark in ('[x]', '[ ]'):
            actual[pos] = actual[pos][:2] + lines[pos][2:5] + actual[pos][5:]
    if lines != actual:
        raise ValueError('受管区域有手工改动，请先核对')
    return rows, target


def load(path):
    if path.is_symlink():
        raise ValueError('拒绝写入链接文件')
    if not path.exists():
        return 'new', {}, '', '\n', None
    raw = path.read_bytes()
    text = raw.decode('utf-8')
    if text.count(START) + text.count(LEGACY) != 1 or text.count(END) != 1:
        raise ValueError('已有文件没有唯一的受管区域，请保留原件并人工核对')
    token = hashlib.sha256(raw).hexdigest()
    if START in text:
        before, body = text.split(START)
        body, after = body.split(END)
        rows, target = decode(body)
        return token, rows, before, after, target
    before, body = text.split(LEGACY)
    table, after = body.split(END)
    lines = table.strip().splitlines()
    if lines[:2] != [HEADER, '|' + ' --- |' * len(FIELDS)]:
        raise ValueError('表头已被修改，已停止更新')
    rows = {}
    for line in lines[2:]:
        if not line.startswith('|') or not line.endswith('|'):
            raise ValueError('请将备注放到表格外')
        cells = [v.strip() for v in line[1:-1].split('|')]
        row = validate(dict(zip(FIELDS, cells, strict=True)))
        if row['id'] in rows:
            raise ValueError('已有重复 ID')
        rows[row['id']] = row
    return token, rows, before, after, None


def conflicts(rows):
    seen, warnings = {}, []
    for item in rows.values():
        for env in ENV:
            if item[env] == '-':
                continue
            key = (item['resource'], env)
            if key in seen:
                old = seen[key]
                label = '重复' if old['action'] == item['action'] and old.get('content') == item.get('content') else '目标冲突'
                warnings.append(f"{label} {env}: {old['id']} / {item['id']}")
            seen[key] = item
    return warnings


def read(path):
    token, rows, _, _, target = load(path)
    return dict(path=str(path), etag=token, target=target, items=list(rows.values()), warnings=conflicts(rows))


def apply(rows, patch):
    if not isinstance(patch, dict) or set(patch) - {'etag', 'upsert', 'remove', 'target'}:
        raise ValueError('补丁只支持 etag、target、upsert 和 remove')
    seen = set()
    for item in patch.get('upsert', []):
        key = identity(item['id'])
        old = rows.get(key)
        if key in seen or (old and old['project'] != item['project']):
            raise ValueError('ID 重复或跨项目冲突')
        seen.add(key)
        changed = old and any(old.get(k) != item.get(k)
                              for k in ('resource', 'action', 'kind', 'content', 'format'))
        for env in ENV:
            if changed and old[env] == '[x]':
                item[env] = '[?]'
            elif old and old[env] == '[x]' and item.get(env, '[x]') != '[x]':
                raise ValueError('已有完成状态，需人工确认后修改')
            else:
                item.setdefault(env, old[env] if old and (not changed or old[env] == '-') else '[?]')
        rows[key] = validate(item)
    for key in patch.get('remove', []):
        if key in seen or key not in rows:
            raise ValueError('删除项不存在或同时被更新')
        if any(rows[key][env] == '[x]' for env in ENV):
            raise ValueError('已执行事项不可自动删除，请先核对环境')
        del rows[key]
    if conflicts(rows):
        raise ValueError('请先核实同一资源的各项操作，未写入。' + '，'.join(conflicts(rows)))


def update(path, patch):
    lock = path.with_suffix('.md.lock')
    handle = lock.open('x')
    try:
        with handle:
            token, rows, before, after, target = load(path)
            if not isinstance(patch, dict) or token != patch.get('etag'):
                raise ValueError('清单已变化，请重新 read 并核对差异')
            target = patch.get('target', target)
            if target is not None and target not in ENV:
                raise ValueError('目标环境只支持 qa4、pr、pro 或 null')
            apply(rows, patch)
            if token == 'new':
                before = f'# {path.stem} 发布清单\n\n'
            body = before + encode(rows, target) + after
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                temp = Path(stream.name)
            try:
                temp.write_bytes(body.encode('utf-8'))
                if read(temp)['items'] != list(rows.values()):
                    raise ValueError('清单回读不一致')
                if load(path)[0] != token:
                    raise ValueError('写入期间清单被修改')
                if token == 'new':
                    os.link(temp, path)
                else:
                    os.replace(temp, path)
            finally:
                temp.unlink(missing_ok=True)
    finally:
        lock.unlink()
    return read(path)
