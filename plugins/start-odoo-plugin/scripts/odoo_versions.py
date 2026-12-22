#!/usr/bin/env python3
"""Manage one folder of Odoo code per version, next to the main odoo and enterprise folders.

    odoo_versions.py resolve <version>        which folders to run this version from (JSON)
    odoo_versions.py setup <version>          create the version folder (safe to run again)
    odoo_versions.py update <version>         get the latest code for the version folder
    odoo_versions.py list                     the version folders and their size
    odoo_versions.py remove <version> [--yes] show what would be removed, or remove it
    odoo_versions.py doctor [--log <file>]    check the setup, and read an error log (JSON)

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
        low, high = python_limits(self.root / 'odoo')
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


def python_limits(odoo_folder):
    """The oldest and newest Python versions that this Odoo code supports."""
    # The limits are in odoo/release.py from 19.0, and in odoo/__init__.py before.
    source = ''.join(p.read_text() for p in (odoo_folder / 'odoo' / n for n in ('release.py', '__init__.py'))
                     if p.exists())
    limits = [re.search(rf'^{n}\s*=\s*\((\d+),\s*(\d+)', source, re.M) for n in ('MIN_PY_VERSION', 'MAX_PY_VERSION')]
    return tuple(tuple(map(int, m.groups())) if m else PREFERRED_PYTHON for m in limits)


def list_versions(workspace):
    result = []
    for path in sorted((workspace / 'versions').glob(f'*/{STATE}')):
        version = Version(workspace, path.parent.name)
        result.append({'version': version.version, 'folder': str(version.root), 'size': folder_size(version.root),
                       'ready': version.is_ready(), 'running': bool(running_from(version.root))})
    return result


# --- doctor: find what stops Odoo from installing or starting ---

APT_PACKAGES = {
    'postgresql': 'the database server',
    'libpq-dev': 'needed to build psycopg2',
    'libldap2-dev': 'needed to build python-ldap',
    'libsasl2-dev': 'needed to build python-ldap',
    'build-essential': 'the C compiler that builds psycopg2 and python-ldap',
}
# Modules that load C libraries: an import fails if a system library is missing or was upgraded.
IMPORTS = ('psycopg2', 'ldap', 'lxml', 'PIL', 'gevent')

# Lines of an Odoo, uv or git log, and what they mean. who: 'user' runs the fix (sudo, accounts),
# 'claude' can run it, 'ask' replaces something of the writer's, so Claude asks first.
LOG_PATTERNS = [
    (r"No module named '([\w.]+)'", 'The Python package that provides {0} is not installed.',
     'Install the Python packages again (see the python:packages check).', 'claude'),
    (r'(lib[\w.+-]+\.so[\w.]*): cannot open shared object file', 'The system library {0} is missing.',
     'Install the missing system packages (see the apt checks), then reinstall the Python packages.', 'user'),
    (r'fatal error: (lber\.h|ldap\.h|sasl/sasl\.h)', 'python-ldap cannot be built: {0} is missing.',
     'sudo apt-get install -y libldap2-dev libsasl2-dev', 'user'),
    (r'pg_config executable not found|libpq-fe\.h', 'psycopg2 cannot be built: libpq-dev is missing.',
     'sudo apt-get install -y libpq-dev', 'user'),
    (r"command '[\w./-]*gcc' failed|gcc: (not found|No such file)|error: command 'cc' failed",
     'A Python package cannot be built: there is no C compiler.', 'sudo apt-get install -y build-essential', 'user'),
    (r'Python\.h: No such file', 'A Python package cannot be built: the Python headers are missing.',
     'Create the environment with a Python from uv (uv venv --python 3.12), which has the headers.', 'ask'),
    (r'requires-python|Requires-Python|No solution found when resolving',
     'The packages do not support the Python version of the environment.',
     'Create the environment again with a supported Python (see the python_version check).', 'ask'),
    (r'Odoo cannot run with superuser role', 'The PostgreSQL account has superuser rights.',
     'sudo -u postgres psql -d postgres -c \'ALTER ROLE "$USER" WITH NOSUPERUSER CREATEDB\'', 'user'),
    (r'role "([^"]+)" does not exist', 'PostgreSQL has no account named {0}.',
     'sudo -u postgres createuser --createdb "$USER"', 'user'),
    (r'permission denied to create database', 'The PostgreSQL account cannot create databases.',
     'sudo -u postgres psql -d postgres -c \'ALTER ROLE "$USER" WITH CREATEDB\'', 'user'),
    (r'connection to server .* failed|could not connect to server', 'PostgreSQL is not running.',
     'sudo systemctl start postgresql', 'user'),
    (r'Address already in use', 'Another program uses the port.',
     'Use another port, or stop the other Odoo instance.', 'claude'),
    (r'Repository not found|ERROR: Permission to odoo/enterprise', 'The GitHub account has no access to odoo/enterprise.',
     'Ask the team lead for access to github.com/odoo/enterprise.', 'user'),
    (r'Permission denied \(publickey\)', 'GitHub refuses the SSH key.',
     'Add an SSH key to GitHub: https://github.com/settings/keys', 'user'),
    (r'No space left on device', 'The disk is full.', 'Free disk space, for example by removing a version folder.', 'user'),
    (r'Could not resolve host', 'The machine is offline.', 'Connect to the internet and try again.', 'user'),
]


def probe(*cmd, timeout=60, cwd=None, env=None):
    """Run a check command. Return (return code, stdout + stderr); 127 if it isn't installed."""
    try:
        proc = subprocess.run([str(c) for c in cmd], text=True, capture_output=True, timeout=timeout, cwd=cwd,
                              env={**os.environ, **(env or {})})
    except FileNotFoundError:
        return 127, f'{cmd[0]} is not installed.'
    except OSError as error:
        return 126, f'{cmd[0]} cannot run: {error.strerror}.'
    except subprocess.TimeoutExpired:
        return 124, f'{cmd[0]} did not answer within {timeout} seconds.'
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def read_log(text):
    """What the known error lines of a log mean, and how to fix them, once each."""
    found, seen = [], set()
    for pattern, problem, fix, who in LOG_PATTERNS:
        for match in re.finditer(pattern, text):
            message = problem.format(*match.groups())
            if message in seen:
                continue
            seen.add(message)
            line = text[text.rfind('\n', 0, match.start()) + 1:].split('\n', 1)[0].strip()
            found.append({'problem': message, 'line': line[:300], 'fix': fix, 'who': who})
    return found


class Doctor:
    def __init__(self, workspace):
        self.workspace = workspace
        self.checks = []

    def add(self, name, status, detail, fix=None, who=None):
        self.checks.append({'name': name, 'status': status, 'detail': detail, 'fix': fix, 'who': who})

    def run(self):
        self.tools()
        self.apt_packages()
        self.postgresql()
        self.code()
        self.python()
        self.versions()
        self.disk()
        problems = [c for c in self.checks if c['status'] == 'fail']
        return {'ok': not problems, 'problems': len(problems),
                'warnings': sum(c['status'] == 'warn' for c in self.checks), 'checks': self.checks}

    def tools(self):
        for tool, fix in (('git', 'sudo apt-get install -y git'),
                          ('uv', 'Run setup.sh in odoo-writer-setup, or: curl -LsSf https://astral.sh/uv/install.sh | sh'),
                          ('psql', 'sudo apt-get install -y postgresql')):
            if shutil.which(tool):
                self.add(f'tool:{tool}', 'ok', f'{tool} is installed.')
            else:
                self.add(f'tool:{tool}', 'fail', f'{tool} is not installed.', fix, 'user')
        if not shutil.which('xdg-open'):
            self.add('tool:xdg-open', 'warn', 'xdg-open is not installed: open the URL in the browser by hand.')

    def apt_packages(self):
        if not shutil.which('dpkg-query'):
            self.add('apt', 'warn', 'This is not Debian or Ubuntu: the system packages were not checked.')
            return
        missing = []
        for package, why in APT_PACKAGES.items():
            code, out = probe('dpkg-query', '-W', '-f=${Status}', package)
            if code or 'install ok installed' not in out:
                missing.append(package)
                self.add(f'apt:{package}', 'fail', f'{package} is not installed ({why}).')
            else:
                self.add(f'apt:{package}', 'ok', f'{package} is installed.')
        if missing:
            for check in self.checks:
                if check['name'] in {f'apt:{m}' for m in missing}:
                    check['fix'] = f'sudo apt-get update && sudo apt-get install -y {" ".join(missing)}'
                    check['who'] = 'user'

    def postgresql(self):
        code, out = probe('pg_isready', timeout=10)
        if code == 127:
            return  # tool:psql already reports it
        if code:
            self.add('postgresql:running', 'fail', f'PostgreSQL is not running ({out}).',
                     'sudo systemctl start postgresql', 'user')
            return
        self.add('postgresql:running', 'ok', 'PostgreSQL is running.')
        code, out = probe('psql', '-d', 'postgres', '-tAc',
                          'select rolsuper, rolcreatedb from pg_roles where rolname = current_user',
                          timeout=10, env={'PGCONNECT_TIMEOUT': '5'})
        if code:
            fix = 'sudo -u postgres createuser --createdb "$USER"' if 'does not exist' in out else None
            self.add('postgresql:account', 'fail', f'Cannot connect to PostgreSQL: {out}', fix, 'user')
            return
        superuser, createdb = out.split('|')
        if superuser == 't':
            self.add('postgresql:account', 'warn',
                     'The PostgreSQL account has superuser rights: saas-20.1 and later refuse to start.',
                     'sudo -u postgres psql -d postgres -c \'ALTER ROLE "$USER" WITH NOSUPERUSER CREATEDB\'', 'user')
        elif createdb != 't':
            self.add('postgresql:account', 'fail', 'The PostgreSQL account cannot create databases.',
                     'sudo -u postgres psql -d postgres -c \'ALTER ROLE "$USER" WITH CREATEDB\'', 'user')
        else:
            self.add('postgresql:account', 'ok', 'The PostgreSQL account can create databases.')

    def code(self):
        clone = 'git clone --branch 20.0 --single-branch --depth 1 git@github.com:odoo/{0}.git ' + str(self.workspace) + '/{0}'
        branches = {}
        for name in REPOS:
            repo = self.workspace / name
            if not (repo / '.git').exists():
                who = 'user' if name == 'enterprise' else 'claude'
                self.add(f'code:{name}', 'fail', f'{repo} is missing.', clone.format(name), who)
                continue
            branches[name] = branch_of(repo)
            self.add(f'code:{name}', 'ok', f'{repo} is on {branches[name] or "no branch"}.')
        if len(branches) == 2 and len(set(branches.values())) > 1:
            self.add('code:same-version', 'warn', 'odoo and enterprise are on different branches '
                     f'({branches["odoo"]} and {branches["enterprise"]}): apps or menus can break.')

    def python(self):
        odoo = self.workspace / 'odoo'
        venv = self.workspace / '.venv-odoo'
        python = venv / 'bin' / 'python'
        low, high = python_limits(odoo)
        wanted = '.'.join(map(str, min(max(PREFERRED_PYTHON, low), high)))
        install = f'uv pip install --python {python} -r {odoo}/requirements.txt'
        create = f'uv venv --clear --python {wanted} {venv} && {install}'
        if not python.exists():
            self.add('python:environment', 'fail', f'{venv} is missing.', create, 'claude')
            return
        code, out = probe(python, '-c', 'import sys; print("%d.%d" % sys.version_info[:2])')
        if code:
            self.add('python:environment', 'fail', f'{venv} is broken: {out}', create, 'ask')
            return
        current = tuple(map(int, out.split('.')))
        if current < low:
            self.add('python:version', 'fail', f'{venv} uses Python {out}; this Odoo needs {low[0]}.{low[1]} or later.',
                     create, 'ask')
        elif current > high:
            self.add('python:version', 'warn', f'{venv} uses Python {out}; this Odoo is tested up to {high[0]}.{high[1]}.',
                     create, 'ask')
        else:
            self.add('python:version', 'ok', f'{venv} uses Python {out}.')
        if (odoo / 'requirements.txt').exists():
            code, out = probe('uv', 'pip', 'install', '--dry-run', '--python', python, '-r', 'requirements.txt',
                              cwd=odoo, timeout=180)
            missing = re.findall(r'^ \+ (\S+)', out, re.M)
            if code == 127:
                pass  # tool:uv already reports it
            elif code:
                found = [f for f in read_log(out) if f['who'] != 'claude']
                detail = found[0]['problem'] if found else 'The packages cannot be installed:\n' + '\n'.join(out.splitlines()[-15:])
                self.add('python:packages', 'fail', detail, *((found[0]['fix'], found[0]['who']) if found else (install, 'claude')))
            elif missing:
                self.add('python:packages', 'fail', f'{len(missing)} packages are missing or outdated: {", ".join(missing[:10])}',
                         install, 'claude')
            else:
                self.add('python:packages', 'ok', 'The packages of odoo/requirements.txt are installed.')
        code, out = probe(python, '-c', f'import {", ".join(IMPORTS)}')
        if code:
            found = [f for f in read_log(out) if f['who'] != 'claude']
            self.add('python:imports', 'fail', out.splitlines()[-1] if out else 'An import failed.',
                     *((found[0]['fix'], found[0]['who']) if found else (f'{install} --reinstall', 'claude')))
        else:
            self.add('python:imports', 'ok', f'{", ".join(IMPORTS)} load.')

    def versions(self):
        for path in sorted((self.workspace / 'versions').glob(f'*/{STATE}')):
            version = Version(self.workspace, path.parent.name)
            setup = f'python3 -I {Path(__file__).resolve()} setup {version.version}'
            if not version.is_ready():
                self.add(f'version:{version.version}', 'fail', f'{version.root} is not set up completely.', setup, 'claude')
                continue
            code, out = probe(version.python, '-c', f'import {", ".join(IMPORTS)}')
            if code:
                self.add(f'version:{version.version}', 'fail', f'{version.version}: {out.splitlines()[-1] if out else "an import failed"}',
                         f'uv pip install --reinstall --python {version.python} -r {version.root}/odoo/requirements.txt', 'claude')
            else:
                self.add(f'version:{version.version}', 'ok', f'{version.version} is set up.')

    def disk(self):
        if not self.workspace.is_dir():
            self.add('disk', 'fail', f'{self.workspace} does not exist.', f'mkdir -p {self.workspace}', 'claude')
            return
        free = shutil.disk_usage(self.workspace).free / 1e9
        if free < MIN_FREE_GB:
            self.add('disk', 'warn', f'Only {free:.1f} GB of disk space is free. A new version needs {MIN_FREE_GB} GB.')
        else:
            self.add('disk', 'ok', f'{free:.0f} GB of disk space is free.')


def version_arg(value):
    if not VERSION_RE.fullmatch(value):
        raise argparse.ArgumentTypeError(f'{value!r} is not a version such as 20.0, saas-20.1 or master')
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--workspace', type=Path, default=Path.home() / 'Documents' / 'odoo')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('list')
    doctor = commands.add_parser('doctor')
    doctor.add_argument('--log', type=Path, help='an Odoo, uv or git log to read for known errors')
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
        elif args.command == 'doctor':
            result = Doctor(workspace).run()
            if args.log:
                result['log'] = read_log(args.log.read_text(errors='replace'))
                result['ok'] = result['ok'] and not result['log']
        else:
            version = Version(workspace, args.version)
            result = version.remove(args.yes) if args.command == 'remove' else getattr(version, args.command)()
    except Stop as error:
        sys.exit(f'ERROR: {error}')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
