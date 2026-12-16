import json
from datetime import date
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import checklist
import scan


def git(repo, *args):
    return subprocess.run(['git', '-C', str(repo), *args], check=True,
                          capture_output=True, encoding='utf-8').stdout.strip()


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.projects = self.root / 'example projects'
        self.projects.mkdir()
        self.out = self.root / '输出'
        self.file = self.out / '1218.md'
        self.cli('init', '--root', self.projects, '--identity', 'Dev', 'a@example.com',
                 '--output', self.out)

    def cli(self, *args, status=0, patch=None):
        run = subprocess.run([sys.executable, '-B', str(SCRIPTS / 'release.py'), '--config',
                              str(self.root / 'config.json'), *map(str, args)],
                             input=json.dumps(patch), capture_output=True, encoding='utf-8')
        self.assertEqual(status, run.returncode, run.stderr + run.stdout)
        return json.loads(run.stdout) if run.stdout else None

    def project(self, name='orders', branch='release/1218'):
        repo = self.projects / name
        repo.mkdir()
        git(repo, 'init', '-b', 'master')
        git(repo, 'config', 'user.name', 'Dev')
        git(repo, 'config', 'user.email', 'a@example.com')
        git(repo, 'config', 'commit.gpgSign', 'false')
        self.commit(repo, 'a.properties', 'enabled=false')
        git(repo, 'switch', '-c', branch)
        return repo

    def commit(self, repo, file, value, author='Dev <a@example.com>'):
        (repo / file).write_text(value + '\n', encoding='utf-8')
        git(repo, 'add', '--', file)
        git(repo, 'commit', '-m', 'demo', '--author', author)

    def test_version(self):
        year = date.today().year
        for name in ('release/1218', 'feature_1218', f'develop-{year}1218'):
            self.assertTrue(scan.matches(name, '1218'))
        for name in ('issue/11218', '12189', f'release/{year-1}1218', f'v{year-1}-1218'):
            self.assertFalse(scan.matches(name, '1218'))

    def test_multi_repo_revert_others_and_dirty_files(self):
        a = self.project()
        self.commit(a, 'a.properties', 'enabled=true')
        self.commit(a, 'a.properties', 'enabled=false')
        self.commit(a, 'a.sql', 'ALTER TABLE a ADD b INT')
        self.commit(a, 'other.sql', 'not mine', 'Other <b@example.com>')
        git(a, 'switch', 'master')
        (a / 'a.properties').write_text('unrelated', encoding='utf-8')
        b = self.project('billing', 'feature_1218')
        self.commit(b, 'b.sql', 'INSERT INTO b VALUES(1)', 'Other <b@example.com>')
        res = self.cli('scan', '1218')
        by_repo = {Path(r['repo']).name: r for r in res['repositories']}
        self.assertEqual(['a.sql'], by_repo['orders']['files'])
        self.assertEqual(['+1'], by_repo['orders']['hints']['a.sql']['DDL'])
        self.assertEqual(['a.properties'], by_repo['orders']['reverted_paths'])
        self.assertEqual('no_personal_diff', by_repo['billing']['status'])
        self.assertEqual('master', git(a, 'branch', '--show-current'))
        self.assertEqual('unrelated', (a / 'a.properties').read_text())
        self.assertFalse(self.file.exists())

    def test_multiple_branches_and_explicit(self):
        repo = self.project()
        git(repo, 'branch', 'hotfix/1218')
        result = self.cli('scan', '1218', status=1)['repositories'][0]
        self.assertEqual('choose_branch', result['status'])
        chosen = self.cli('scan', '1218', '--branch', 'hotfix/1218', '--repo', repo)
        self.assertEqual('hotfix/1218', chosen['repositories'][0]['branch'])
        self.cli('scan', '1218', '--repo', self.root, status=2)

    def test_local_bare_remote_does_not_fetch(self):
        repo = self.project()
        self.commit(repo, 'app.properties', 'flag=true')
        remote = self.root / 'origin.git'
        git(repo, 'clone', '--bare', str(repo), str(remote))
        git(repo, 'remote', 'add', 'origin', str(remote))
        self.commit(repo, 'later.sql', 'pending')
        result = self.cli('scan', '1218', '--live')['repositories'][0]
        self.assertEqual(['app.properties'], result['files'])
        self.assertFalse((repo / '.git/FETCH_HEAD').exists())
        self.assertFalse(git(repo, 'branch', '-r'))

    def test_partial_identity_requires_review(self):
        repo = self.project()
        self.commit(repo, 'x.sql', 'demo', 'Dev <b@example.com>')
        result = self.cli('scan', '1218', status=1)['repositories'][0]
        self.assertEqual('check_ownership', result['status'])
        self.assertFalse(result['files'])

    def test_no_default_version_or_automatic_ticket_match(self):
        self.project(branch='ticket/1217')
        self.cli('scan', status=2)
        unconfirmed = self.cli('scan', '1217', status=1)['repositories'][0]
        self.assertEqual('confirm_version', unconfirmed['status'])
        self.assertEqual('no_match', self.cli('scan', '1218', status=1)['repositories'][0]['status'])
        self.assertFalse(list(self.out.iterdir()))

    def test_master_has_independent_changes(self):
        repo = self.project()
        self.commit(repo, 'app.properties', 'flag=true')
        git(repo, 'switch', 'master')
        self.commit(repo, 'master.sql', 'independent')
        result = self.cli('scan', '1218')['repositories'][0]
        self.assertFalse(result['base_is_ancestor'])
        self.assertEqual(['app.properties'], result['files'])

    def test_unsafe_version_and_config_replacement(self):
        self.cli('read', '../oops', status=2)
        self.cli('init', '--root', self.projects, '--identity', 'Me', 'b@example.com',
                 '--output', self.out, status=2)
        self.assertEqual('new', self.cli('read', '1218')['etag'])

    def item(self, key='a', **values):
        return dict(dict(id=key, project='service', kind='Apollo', resource='app/ns/key',
                         action='开关关闭', evidence='Config:3', order='部署前', pro='[ ]'), **values)

    def test_concurrent_edits_and_reset_only_change(self):
        res = self.cli('update', '1218', patch={'etag':'new', 'upsert':[self.item()]})
        self.file.write_text(self.file.read_text(encoding='utf-8').replace('- [ ] PRO', '- [x] PRO')
                             + '手工备注\n', encoding='utf-8')
        self.cli('update', '1218', patch={'etag':res['etag'], 'remove':['a']}, status=2)
        now = self.cli('read', '1218')
        item = self.item(evidence='Config:5')
        del item['pro']
        other = self.item('b', project='billing', resource='app/ns2/key')
        updated = self.cli('update', '1218', patch={'etag':now['etag'], 'upsert':[item, other]})
        self.assertEqual('[x]', updated['items'][0]['pro'])
        self.cli('update', '1218', patch={'etag':updated['etag'], 'remove':['a']}, status=2)
        changed = self.cli('update', '1218', patch={'etag':updated['etag'],
                                                    'upsert':[self.item(action='开关开启')]})
        self.assertEqual('[?]', changed['items'][0]['pro'])
        self.assertEqual('billing', changed['items'][1]['project'])
        self.assertIn('手工备注', self.file.read_text(encoding='utf-8'))

    def test_conflicts_fail_closed_and_lock_cleanup(self):
        for action in ('开关关闭', '开关开启'):
            with self.assertRaises(ValueError):
                checklist.update(self.file, {'etag':'new', 'upsert':[self.item(), self.item('b', action=action)]})
            self.assertFalse(self.file.exists())
            self.assertFalse(self.file.with_suffix('.md.lock').exists())
        self.file.write_text('existing user file')
        with self.assertRaises(ValueError):
            checklist.update(self.file, {'etag':'new'})
        self.assertEqual('existing user file', self.file.read_text())

    def test_remove_and_nonoverlap(self):
        result = checklist.update(self.file, {'etag':'new', 'upsert':[
            self.item(qa4='-', pr='-'), self.item('b', qa4='[ ]', pr='-', pro='-')]})
        changed = checklist.update(self.file, {'etag':result['etag'], 'remove':['a']})
        self.assertEqual(['b'], [i['id'] for i in changed['items']])

    def test_copyable_tasks_grouped_before_reminders(self):
        sql = "ALTER TABLE demo\n  ADD COLUMN note VARCHAR(64);"
        result = checklist.update(self.file, {'etag':'new', 'target':'pro', 'upsert':[
            self.item('dep', kind='依赖', resource='rpc', action='核实调用权限', order='-'),
            self.item('db', kind='DDL', resource='demo', format='sql', content=sql),
            self.item('a', group='应用 A', format='properties', content='address.enabled=false'),
            self.item('b', group='应用 A', resource='m', format='json-entry', content='"A": "B"')]})
        text = self.file.read_text(encoding='utf-8').split(checklist.DATA)[0]
        self.assertLess(text.index('Apollo'), text.index('ALTER TABLE'))
        self.assertLess(text.index('ALTER TABLE'), text.index('其他提醒'))
        self.assertEqual(1, text.count('### 应用 A'))
        self.assertEqual(4, text.count('- [ ]'))
        self.assertNotIn('QA4', text)
        self.assertNotIn('Config:3', text)
        self.assertIn('```text\n"A": "B"\n```', text)
        self.assertIn('```sql\n'+sql+'\n```', text)
        self.assertEqual(result, checklist.read(self.file))

    def test_manual_check_and_target_change_do_not_mix_environments(self):
        item = self.item(format='json', content='{"zone":"US"}', qa4='-', pr='[x]')
        checklist.update(self.file, {'etag':'new', 'upsert':[item], 'target':'pro'})
        self.file.write_text(self.file.read_text(encoding='utf-8').replace('- [ ]','- [X]'),
                             encoding='utf-8')
        now = checklist.read(self.file)
        self.assertEqual('[x]', now['items'][0]['pro'])
        other = checklist.update(self.file, {'etag':now['etag'], 'target':'qa4'})
        self.assertEqual('[x]', other['items'][0]['pro'])
        self.assertNotIn('## Apollo', self.file.read_text(encoding='utf-8'))
        edited = self.item(format='json', content='{"zone":"CA"}')
        result = checklist.update(self.file, {'etag':other['etag'], 'target':'pro', 'upsert':[edited]})
        self.assertEqual('[?]', result['items'][0]['pro'])
        self.assertEqual('-', result['items'][0]['qa4'])

    def test_invalid_fragments_and_manual_changes_are_never_overwritten(self):
        for lang, snippet in [('json','{'), ('json-entry','{"a":1}'), ('sql','```')]:
            with self.assertRaises(ValueError):
                checklist.update(self.file, {'etag':'new','upsert':[self.item(format=lang,content=snippet)]})
        data = checklist.update(self.file, {'etag':'new', 'target':'pro',
            'upsert':[self.item(format='properties',content='service.enabled=true')]})
        modified = self.file.read_text(encoding='utf-8').replace('enabled=true','enabled=false')
        self.file.write_text(modified,encoding='utf-8')
        with self.assertRaises(ValueError):
            checklist.update(self.file, {'etag':data['etag']})
        self.assertEqual(modified,self.file.read_text(encoding='utf-8'))

    def test_old_table_converts_with_notes_and_checked_status(self):
        entry = self.item(pro='[x]', qa4='[?]', pr='[ ]')
        old = '\n'.join(['标题', checklist.LEGACY, checklist.HEADER, '|' + ' --- |'*10,
            '| '+' | '.join(entry[k] for k in checklist.FIELDS)+' |', checklist.END, '人工备注'])
        self.file.write_text(old,encoding='utf-8')
        data = checklist.read(self.file)
        updated = checklist.update(self.file, {'etag':data['etag'], 'target':'pro'})
        self.assertEqual(data['items'],updated['items'])
        text = self.file.read_text(encoding='utf-8')
        self.assertIn('- [x] `app/ns/key`', text)
        self.assertTrue(text.startswith('标题'))
        self.assertTrue(text.endswith('人工备注'))
