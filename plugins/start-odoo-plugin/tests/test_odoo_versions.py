#!/usr/bin/env python3
"""Tests for odoo_versions.py, with small local Git repos and a fake uv. No network needed.

Run: python3 plugins/start-odoo-plugin/tests/test_odoo_versions.py
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / 'scripts' / 'odoo_versions.py'
FAKE_UV = '''#!/bin/sh
echo "$@" >> "$UV_LOG"
if [ "$1" = venv ]; then for last; do :; done; mkdir -p "$last/bin"; touch "$last/bin/python"; fi
'''


def git(repo, *args):
    return subprocess.run(['git', '-C', str(repo), '-c', 'user.name=t', '-c', 'user.email=t@example.com', *args],
                          check=True, capture_output=True, text=True).stdout.strip()


class VersionsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.work = self.tmp / 'work'
        self.work.mkdir()
        (self.tmp / 'bin').mkdir()
        uv = self.tmp / 'bin' / 'uv'
        uv.write_text(FAKE_UV)
        uv.chmod(0o755)
        self.env = {**os.environ, 'PATH': f'{uv.parent}:{os.environ["PATH"]}', 'UV_LOG': str(self.tmp / 'uv.log')}
        for name in ('odoo', 'enterprise'):
            origin = self.origin(name)
            origin.mkdir(parents=True)
            git(origin, 'init', '-q', '-b', '20.0')
            self.commit(name, 'a.txt', 'one')
            if name == 'odoo':
                (origin / 'odoo').mkdir()
                (origin / 'odoo' / 'release.py').write_text('MIN_PY_VERSION = (3, 13)\nMAX_PY_VERSION = (3, 14)\n')
                self.commit(name, 'requirements.txt', 'x==1')
            self.commit(name, 'a.txt', 'two')
            git(origin, 'checkout', '-q', '-b', 'saas-20.1')
            self.commit(name, 'a.txt', 'saas')
            git(self.work, 'clone', '-q', '--depth', '1', '--single-branch', '-b', '20.0', f'file://{origin}', name)

    def origin(self, name):
        return self.tmp / 'remote' / 'odoo' / name

    def commit(self, name, file, text):
        (self.origin(name) / file).write_text(text)
        git(self.origin(name), 'add', '-A')
        git(self.origin(name), 'commit', '-qm', text)

    def call(self, *args, ok=True):
        proc = subprocess.run([sys.executable, str(SCRIPT), '--workspace', str(self.work), *args],
                              capture_output=True, text=True, env=self.env)
        self.assertEqual(proc.returncode == 0, ok, proc.stderr)
        return json.loads(proc.stdout) if ok else proc.stderr

    def folder(self, name='odoo'):
        return self.work / 'versions' / 'saas-20.1' / name

    def test_main_folders_are_used_when_on_the_version(self):
        self.assertEqual(self.call('resolve', '20.0')['source'], 'main')
        git(self.work / 'enterprise', 'checkout', '-q', '-b', 'my-work')
        self.assertEqual(self.call('resolve', '20.0')['source'], 'missing')

    def test_setup_leaves_main_folders_alone(self):
        def snapshot():
            return [git(self.work / n, *c) for n in ('odoo', 'enterprise') for c in
                    (['for-each-ref'], ['status', '-sb'], ['rev-parse', 'HEAD'], ['rev-list', '--count', 'HEAD'])]
        before = snapshot()
        self.assertEqual(self.call('resolve', 'saas-20.1')['source'], 'missing')
        self.call('setup', 'saas-20.1')
        result = self.call('resolve', 'saas-20.1')
        self.assertEqual((result['source'], result['database']), ('version', 'odoo201'))
        self.assertEqual((self.folder() / 'a.txt').read_text(), 'saas')
        self.assertEqual(snapshot(), before)
        # Only the latest commit was downloaded, and the branch can still be opened elsewhere.
        self.assertEqual(git(self.folder(), 'rev-list', '--count', 'HEAD'), '1')
        self.assertEqual(git(self.folder(), 'branch', '--show-current'), '')
        self.assertIn('--python 3.13', (self.tmp / 'uv.log').read_text())

    def test_setup_twice_and_after_interruption(self):
        self.call('setup', 'saas-20.1')
        calls = (self.tmp / 'uv.log').read_text()
        self.call('setup', 'saas-20.1')
        self.assertEqual((self.tmp / 'uv.log').read_text(), calls)
        state = self.folder('.start-odoo.json')
        data = json.loads(state.read_text())
        data.update(enterprise=None, creating='enterprise')
        state.write_text(json.dumps(data))
        (self.folder('enterprise') / 'a.txt').unlink()
        self.assertEqual(self.call('resolve', 'saas-20.1')['source'], 'missing')
        self.call('setup', 'saas-20.1')
        self.assertTrue((self.folder('enterprise') / 'a.txt').exists())
        self.assertEqual(self.call('resolve', 'saas-20.1')['source'], 'version')

    def test_update(self):
        self.call('setup', 'saas-20.1')
        self.assertEqual(self.call('update', 'saas-20.1')['updated'], [])
        self.commit('odoo', 'requirements.txt', 'x==2')
        installs = (self.tmp / 'uv.log').read_text().count('pip install')
        self.assertEqual(self.call('update', 'saas-20.1')['updated'], ['odoo'])
        self.assertEqual((self.folder() / 'requirements.txt').read_text(), 'x==2')
        self.assertEqual((self.tmp / 'uv.log').read_text().count('pip install'), installs + 1)

    def test_writer_changes_are_kept(self):
        self.call('setup', 'saas-20.1')
        (self.folder() / 'a.txt').write_text('mine')
        for command in (['update', 'saas-20.1'], ['remove', 'saas-20.1', '--yes']):
            self.assertIn('changed files', self.call(*command, ok=False))
        git(self.folder(), 'commit', '-qam', 'mine')
        for command in (['update', 'saas-20.1'], ['remove', 'saas-20.1', '--yes']):
            self.assertIn('did not create', self.call(*command, ok=False))
        self.assertEqual((self.folder() / 'a.txt').read_text(), 'mine')

    def test_remove(self):
        self.call('setup', 'saas-20.1')
        self.assertFalse(self.call('remove', 'saas-20.1')['removed'])
        self.assertTrue(self.folder().is_dir())
        self.assertTrue(self.call('remove', 'saas-20.1', '--yes')['removed'])
        self.assertFalse(self.folder().parent.exists())
        self.assertEqual(len(git(self.work / 'odoo', 'worktree', 'list').splitlines()), 1)
        self.call('setup', 'saas-20.1')

    def test_in_use(self):
        self.call('setup', 'saas-20.1')
        proc = subprocess.Popen(['sleep', '60'], cwd=self.folder())
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)
        self.assertTrue(self.call('list')[0]['running'])
        self.assertIn('in use', self.call('update', 'saas-20.1', ok=False))
        self.assertIn('in use', self.call('remove', 'saas-20.1', '--yes', ok=False))

    def test_folder_deleted_by_hand(self):
        self.call('setup', 'saas-20.1')
        subprocess.run(['rm', '-rf', str(self.folder().parent)], check=True)
        self.call('setup', 'saas-20.1')
        self.assertTrue(self.folder().is_dir())

    def test_bad_versions(self):
        self.assertIn('not a version', self.call('setup', '../x', ok=False))
        self.assertIn('no saas-99.1 branch', self.call('setup', 'saas-99.1', ok=False))

    def test_doctor(self):
        checks = {c['name']: c for c in self.call('doctor')['checks']}
        self.assertEqual(checks['code:odoo']['status'], 'ok')
        self.assertEqual(checks['python:environment']['status'], 'fail')
        self.assertEqual(checks['python:environment']['who'], 'claude')
        self.assertIn('--python 3.13', checks['python:environment']['fix'])
        self.call('setup', 'saas-20.1')
        (self.folder() / 'requirements.txt').write_text('x==1')  # no venv python: the fake uv makes an empty file
        checks = {c['name']: c for c in self.call('doctor')['checks']}
        self.assertEqual(checks['version:saas-20.1']['status'], 'fail')

    def test_doctor_reads_logs(self):
        log = self.tmp / 'odoo.log'
        log.write_text("ModuleNotFoundError: No module named 'ldap'\n"
                       'build/ldap.c:3: fatal error: lber.h: No such file or directory\n'
                       'CRITICAL odoo: Odoo cannot run with superuser role\n'
                       "ModuleNotFoundError: No module named 'ldap'\n")
        result = self.call('doctor', '--log', str(log))
        self.assertFalse(result['ok'])
        self.assertEqual([f['who'] for f in result['log']], ['claude', 'user', 'user'])
        self.assertIn('libldap2-dev', result['log'][1]['fix'])
        self.assertIn('NOSUPERUSER', result['log'][2]['fix'])

    def test_python_limits_before_19(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import odoo_versions
        version = odoo_versions.Version(self.work, '18.0')
        (version.root / 'odoo' / 'odoo').mkdir(parents=True)
        (version.root / 'odoo' / 'odoo' / '__init__.py').write_text('MIN_PY_VERSION = (3, 13)\nMAX_PY_VERSION = (3, 14)\n')
        self.assertEqual(version.python_version(), '3.13')


if __name__ == '__main__':
    unittest.main()
