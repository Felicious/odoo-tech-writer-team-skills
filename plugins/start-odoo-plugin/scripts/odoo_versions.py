#!/usr/bin/env python3
"""Manage one folder of Odoo code per version, next to the main odoo and enterprise folders.

    odoo_versions.py resolve <version>        which folders to run this version from (JSON)
    odoo_versions.py setup <version>          create the version folder (safe to run again)
    odoo_versions.py update <version>         get the latest code for the version folder
    odoo_versions.py list                     the version folders and their size
    odoo_versions.py remove <version> [--yes] show what would be removed, or remove it

Layout, in the workspace (~/Documents/odoo):

    odoo/  enterprise/  .venv-odoo/           the main folders: never changed by this script
    versions/<version>/odoo/                  Git worktree, no branch checked out
    versions/<version>/enterprise/            Git worktree, no branch checked out
    versions/<version>/.venv/                 Python environment of this version
    versions/<version>/.start-odoo.json       the commits this script installed

The version folders are for running Odoo, not for editing it. If a folder has changes or commits
that this script didn't make, update and remove stop. Databases are never deleted.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPOS = ('odoo', 'enterprise')
STATE = '.start-odoo.json'
VERSION_RE = re.compile(r'(\d+\.\d|saas-\d+\.\d|master)')
MIN_FREE_GB = 5
PREFERRED_PYTHON = (3, 12)


class Stop(Exception):
    """A problem to report to the writer."""


def log(message):
    print(message, file=sys.stderr, flush=True)


def run(*cmd, show=False):
    """Run a command and return its output. With show, its output goes to stderr."""
    try:
        proc = subprocess.run([str(c) for c in cmd], text=True, stdout=sys.stderr if show else subprocess.PIPE,
                              stderr=None if show else subprocess.PIPE)
    except FileNotFoundError:
        raise Stop(f'{cmd[0]} is not installed.')
    if proc.returncode:
        detail = '' if show else '\n' + proc.stderr.strip()
        raise Stop(f'This command failed: {" ".join(map(str, cmd))}{detail}')
    return '' if show else proc.stdout.strip()


def git(repo, *args, **kwargs):
    return run('git', '-C', repo, '-c', 'core.hooksPath=/dev/null', *args, **kwargs)


def has_commit(repo, sha):
    return subprocess.run(['git', '-C', str(repo), 'cat-file', '-e', f'{sha}^{{commit}}'],
                          stderr=subprocess.DEVNULL, env={**os.environ, 'GIT_NO_LAZY_FETCH': '1'}).returncode == 0


def branch_of(repo):
    return git(repo, 'branch', '--show-current') if repo.is_dir() else None


def database_name(version):
    return 'odoo' + version.replace('saas-', '').replace('.', '')


def folder_size(path):
    return run('du', '-sh', path).split()[0]


def running_from(folder):
    """PIDs of the processes that run from this folder (Linux only)."""
    pids = []
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            cwd = Path(os.readlink(proc / 'cwd'))
        except OSError:
            continue
        if cwd == folder or folder in cwd.parents:
            pids.append(proc.name)
    return pids


class Version:
    def __init__(self, workspace, version):
        self.workspace = workspace
        self.version = version
        self.root = workspace / 'versions' / version
        self.python = self.root / '.venv' / 'bin' / 'python'

    # --- state: what this script installed ---

    def state(self):
        path = self.root / STATE
        return json.loads(path.read_text()) if path.exists() else {}

    def save(self, **changes):
        state = {**self.state(), **changes}
        tmp = self.root / (STATE + '.tmp')
        tmp.write_text(json.dumps(state, indent=2) + '\n')
        tmp.replace(self.root / STATE)

    def is_ready(self):
        state = self.state()
        return bool(state.get('requirements') and self.python.exists()
                    and all(state.get(r) and (self.root / r).is_dir() for r in REPOS))

    # --- checks ---

    def check_untouched(self):
        """Stop if a code folder holds work that this script didn't put there."""
        state = self.state()
        for name in REPOS:
            folder = self.root / name
            if not folder.is_dir() or state.get('creating') == name:
                continue
            changes = git(folder, 'status', '--porcelain')
            if changes:
                raise Stop(f'{folder} has changed files:\n{changes}\n'
                           'Move this work to the main folders or discard it first.')
            if branch_of(folder) or git(folder, 'rev-parse', 'HEAD') != state.get(name):
                raise Stop(f'{folder} has a branch or a commit that this script did not create. '
                           'Move this work to the main folders first.')

    def check_not_running(self):
        pids = running_from(self.root)
        if pids:
            raise Stop(f'{self.version} is in use (process {", ".join(pids)}). Stop it first.')

    # --- code ---

    def fetch_latest(self, name):
        """Fetch the latest commit of this version into the shared Git history. Return its hash."""
        repo = self.workspace / name
        if not (repo / '.git').exists():
            raise Stop(f'{repo} is missing. Complete the one-time setup first.')
        remote = self.remote(repo, name)
        line = git(repo, 'ls-remote', '--heads', remote, f'refs/heads/{self.version}')
        if not line:
            raise Stop(f'There is no {self.version} branch in odoo/{name}.')
        sha = line.split()[0]
        # The clones are shallow: without --depth, Git could download years of history. Fetching by
        # hash, and only if the commit is missing, leaves the history of the main folders as it is.
        if not has_commit(repo, sha):
            log(f'Downloading {name} {self.version}...')
            git(repo, 'fetch', '--depth', '1', '--no-tags', '--no-write-fetch-head', '--refmap=', remote, sha)
        return sha

    @staticmethod
    def remote(repo, name):
        for remote in git(repo, 'remote').splitlines():
            if re.search(rf'[:/]odoo/{name}(\.git)?/?$', git(repo, 'remote', 'get-url', remote)):
                return remote
        raise Stop(f'{repo} has no Git remote for odoo/{name}.')

    def create_worktree(self, name):
        repo, folder = self.workspace / name, self.root / name
        if folder.is_dir() and self.state().get('creating') == name:
            log(f'Removing the incomplete {name} folder of an interrupted setup...')
            shutil.rmtree(folder)
        if folder.is_dir():
            return
        sha = self.fetch_latest(name)
        git(repo, 'worktree', 'prune')
        log(f'Creating {folder}...')
        self.save(creating=name)
        git(repo, 'worktree', 'add', '--quiet', '--detach', folder, sha)
        self.save(**{name: sha, 'creating': None})

    # --- Python ---

    def requirements(self):
        return [p for p in (self.root / r / 'requirements.txt' for r in REPOS) if p.exists()]

    def python_version(self):
        # The limits are in odoo/release.py from 19.0, and in odoo/__init__.py before.
        source = ''.join(p.read_text() for p in (self.root / 'odoo' / 'odoo' / n for n in ('release.py', '__init__.py'))
                         if p.exists())
        limits = [re.search(rf'^{n}\s*=\s*\((\d+),\s*(\d+)', source, re.M) for n in ('MIN_PY_VERSION', 'MAX_PY_VERSION')]
        low, high = (tuple(map(int, m.groups())) if m else PREFERRED_PYTHON for m in limits)
        return '.'.join(map(str, min(max(PREFERRED_PYTHON, low), high)))

    def install_python(self):
        files = self.requirements()
        digest = hashlib.sha256(b''.join(p.read_bytes() for p in files)).hexdigest()
        if self.python.exists() and self.state().get('requirements') == digest:
            return
        if not self.python.exists():
            run('uv', 'venv', '--no-project', '--clear', '--python', self.python_version(), self.root / '.venv', show=True)
        log('Installing the Python packages...')
        args = [a for p in files for a in ('-r', p)]
        run('uv', 'pip', 'install', '--quiet', '--python', self.python, *args, show=True)
        self.save(requirements=digest)

    # --- commands ---

    def describe(self, source):
        main = source == 'main'
        root = self.workspace if main else self.root
        return {
            'version': self.version,
            'source': source,
            'odoo': str(root / 'odoo'),
            'enterprise': str(root / 'enterprise'),
            'python': str(root / '.venv-odoo/bin/python' if main else self.python),
            'database': database_name(self.version),
            'main_branches': {r: branch_of(self.workspace / r) for r in REPOS},
        }

    def resolve(self):
        if all(branch_of(self.workspace / r) == self.version for r in REPOS):
            return self.describe('main')
        return self.describe('version' if self.is_ready() else 'missing')

    def setup(self):
        if not self.is_ready():
            free = shutil.disk_usage(self.workspace).free / 1e9
            if free < MIN_FREE_GB:
                raise Stop(f'Only {free:.1f} GB of disk space is free. {MIN_FREE_GB} GB is needed.')
            if not shutil.which('uv'):
                raise Stop('uv is not installed. Run setup.sh in odoo-writer-setup first.')
        self.root.mkdir(parents=True, exist_ok=True)
        for name in REPOS:
            self.create_worktree(name)
        self.install_python()
        return self.describe('version')

    def update(self):
        if not self.is_ready():
            raise Stop(f'{self.version} is not set up. Run setup first.')
        self.check_not_running()
        self.check_untouched()
        # Fetch both before changing either, so that they stay in step if the network fails.
        latest = {name: self.fetch_latest(name) for name in REPOS}
        state = self.state()
        updated = [name for name in REPOS if latest[name] != state[name]]
        for name in updated:
            git(self.root / name, 'checkout', '--quiet', '--detach', latest[name])
            self.save(**{name: latest[name]})
        self.install_python()
        return {**self.describe('version'), 'updated': updated}

    def remove(self, confirmed):
        if not (self.root / STATE).exists():
            raise Stop(f'{self.root} was not created by this script, or does not exist.')
        self.check_not_running()
        self.check_untouched()
        result = {'version': self.version, 'folder': str(self.root), 'size': folder_size(self.root),
                  'database_kept': database_name(self.version), 'removed': confirmed}
        if not confirmed:
            return result
        creating = self.state().get('creating')
        for name in REPOS:
            folder = self.root / name
            if not folder.is_dir():
                continue
            if creating == name:
                shutil.rmtree(folder)
            else:
                git(self.workspace / name, 'worktree', 'remove', folder)
        for name in REPOS:
            git(self.workspace / name, 'worktree', 'prune')
        shutil.rmtree(self.root / '.venv', ignore_errors=True)
        (self.root / STATE).unlink()
        left = [p.name for p in self.root.iterdir()]
        if left:
            raise Stop(f'Removed the code, but kept {self.root}: it also contains {", ".join(left)}.')
        self.root.rmdir()
        return result


def list_versions(workspace):
    result = []
    for path in sorted((workspace / 'versions').glob(f'*/{STATE}')):
        version = Version(workspace, path.parent.name)
        result.append({'version': version.version, 'folder': str(version.root), 'size': folder_size(version.root),
                       'ready': version.is_ready(), 'running': bool(running_from(version.root))})
    return result


def version_arg(value):
    if not VERSION_RE.fullmatch(value):
        raise argparse.ArgumentTypeError(f'{value!r} is not a version such as 20.0, saas-20.1 or master')
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--workspace', type=Path, default=Path.home() / 'Documents' / 'odoo')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('list')
    for name in ('resolve', 'setup', 'update', 'remove'):
        command = commands.add_parser(name)
        command.add_argument('version', type=version_arg)
        if name == 'remove':
            command.add_argument('--yes', action='store_true', help='remove it, instead of only showing it')
    args = parser.parse_args()
    workspace = args.workspace.expanduser().resolve()
    try:
        if args.command == 'list':
            result = list_versions(workspace)
        else:
            version = Version(workspace, args.version)
            result = version.remove(args.yes) if args.command == 'remove' else getattr(version, args.command)()
    except Stop as error:
        sys.exit(f'ERROR: {error}')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
