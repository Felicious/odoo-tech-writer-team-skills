#!/usr/bin/env python3
"""Makes, rebuilds and deletes the local databases of one demo.

<slug> is the demo's short name. It names the demo's folder (~/Documents/odoo/demos/<slug>/),
its module (demo_<slug>) and its two databases:
    demo_<slug>_base   only the apps, no records. Kept as a clean starting point.
    demo_<slug>        the demo: a copy of the base with the demo module imported.

base     Makes the base database with the apps the demo needs and no records, like a new SaaS
         database.
         demo_db.py base --slug <slug> --apps <app>,<app> [--replace]
build    Deletes the demo database and makes it again: copies the base, then imports the zip
         the way Apps > Import Module does on SaaS. Run it after each change to the records.
         demo_db.py build --slug <slug> --zip <file.zip> [--db <name>]
changes  Lists what someone changed by hand in the demo since the last build, so it is not
         lost at the next build.
         demo_db.py changes --slug <slug> --module demo_<slug>
status   Shows which demo databases exist and what is in them.
         demo_db.py status --slug <slug>
drop     Deletes a demo database.
         demo_db.py drop --db <name>

It only deletes or replaces databases that it made itself.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ.get('ODOO_WORKSPACE', Path.home() / 'Documents' / 'odoo'))
ODOO = WORKSPACE / 'odoo'
PYTHON = WORKSPACE / '.venv-odoo' / 'bin' / 'python'
ADDONS = 'addons,../enterprise'
FILESTORE = Path.home() / '.local' / 'share' / 'Odoo' / 'filestore'
MARK = 'demo_data.managed'

IMPORT_CODE = r'''
import os
try:
    with open(os.environ['DEMO_ZIP'], 'rb') as f:
        env['ir.module.module']._import_zipfile(f)
    # plain SQL: the ir.config_parameter API differs between versions
    env.cr.execute("""INSERT INTO ir_config_parameter (key, value) VALUES ('demo_data.imported_at', to_char(now() at time zone 'UTC', 'YYYY-MM-DD HH24:MI:SS'))
                      ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value""")
    env.cr.commit()
    print('DEMO_IMPORT_OK')
except Exception as e:
    env.cr.rollback()
    print('DEMO_IMPORT_FAILED')
    print(str(e)[-5000:])
'''

CHANGES_CODE = r'''
import os
mod = os.environ['DEMO_MODULE']
env.cr.execute("SELECT value FROM ir_config_parameter WHERE key = 'demo_data.imported_at'")
since = (env.cr.fetchone() or [None])[0]
if not since:
    raise SystemExit('No import recorded in this database.')
print(f'Last import: {since} (UTC)')
data = env['ir.model.data'].search([('module', '=', mod)])
own = {}
for d in data:
    own.setdefault(d.model, set()).add(d.res_id)
NOISE = ('ir.', 'bus.', 'mail.', 'res.users.log', 'res.users.apikeys', 'base.', 'web_tour', 'digest',
         'iap.', 'auth_', 'spreadsheet.', 'html.field.history', 'res.config', 'onboarding', 'res.device')
edited, created = [], []
for name in sorted(env.registry):
    Model = env[name]
    if Model._abstract or Model._transient or not Model._auto or not Model._log_access:
        continue
    if name.startswith(NOISE):
        continue
    M = Model.sudo().with_context(active_test=False)
    try:
        ids = own.get(name, set())
        if ids:
            n = M.search_count([('id', 'in', list(ids)), ('write_date', '>', since)])
            if n:
                edited.append((name, n))
        n = M.search_count([('id', 'not in', list(ids)), ('create_date', '>', since)])
        if n:
            created.append((name, n))
    except Exception:
        env.cr.rollback()
print('Records of the module edited since the import:')
for name, n in edited or [('none', '')]:
    print(f'  {name}: {n}')
print('Records created since the import (not in the module):')
for name, n in created or [('none', '')]:
    print(f'  {name}: {n}')
'''


def run(cmd, **kw):
    print('+', ' '.join(map(str, cmd)) if isinstance(cmd, list) else cmd, file=sys.stderr)
    return subprocess.run(cmd, check=True, **kw)


def psql(db, sql):
    r = subprocess.run(['psql', '-d', db, '-Atc', sql], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def exists(db):
    return db in subprocess.run(['psql', '-d', 'postgres', '-Atc', 'select datname from pg_database'],
                                capture_output=True, text=True, check=True).stdout.split()


def managed(db):
    return db.startswith('demo_') and psql(db, f"select value from ir_config_parameter where key='{MARK}'") == '1'


def connections(db):
    return int(psql('postgres', f"select count(*) from pg_stat_activity where datname='{db}'") or 0)


def drop(db):
    if not exists(db):
        return
    if not managed(db):
        sys.exit(f'Refusing to delete {db}: it was not created by demo_db.py.')
    if connections(db):
        sys.exit(f'{db} is in use (is its Odoo server still running?). Stop it, then try again.')
    run(['dropdb', db])
    shutil.rmtree(FILESTORE / db, ignore_errors=True)


def odoo(db, *args, stdin=None, env=None):
    cmd = [str(PYTHON), 'odoo-bin', *args, '-d', db, f'--addons-path={ADDONS}', '--no-http', '--log-level=warn']
    print('+', ' '.join(cmd), file=sys.stderr)
    return subprocess.run(cmd, cwd=ODOO, input=stdin, capture_output=True, text=True,
                          env={**os.environ, **(env or {})})


def cmd_base(a):
    db = f'demo_{a.slug}_base'
    if exists(db):
        if not a.replace:
            sys.exit(f'{db} already exists. Add --replace to recreate it.')
        drop(db)
    apps = ','.join(['base_import_module', 'web_enterprise', *[x for x in a.apps.split(',') if x]])
    help_text = subprocess.run([str(PYTHON), 'odoo-bin', 'server', '--help'], cwd=ODOO,
                               capture_output=True, text=True).stdout
    no_demo = [] if '--with-demo' in help_text else ['--without-demo=all']  # 20.0+: no demo by default
    r = odoo(db, '-i', apps, '--stop-after-init', *no_demo)
    if r.returncode == 0:
        psql(db, f"insert into ir_config_parameter (key, value) values ('{MARK}', '1') "
                 f"on conflict (key) do update set value='1'")
    elif exists(db):
        # The install failed before the mark was written. The name was free when this run
        # started, so this run created the database: delete it, or drop and --replace refuse it.
        run(['dropdb', db])
        shutil.rmtree(FILESTORE / db, ignore_errors=True)
    if r.returncode != 0 or not exists(db):
        print(r.stdout[-3000:], r.stderr[-3000:])
        sys.exit(f'Could not create {db}.')
    demo = psql(db, "select demo from ir_module_module where name='base'")
    print(f'{db} ready. Odoo demo data: {"yes" if demo == "t" else "no"}. Apps: {a.apps}')


def cmd_build(a):
    base = f'demo_{a.slug}_base'
    db = a.db or f'demo_{a.slug}'
    z = Path(a.zip).resolve()
    if not exists(base):
        sys.exit(f'{base} does not exist. Run: demo_db.py base --slug {a.slug} --apps ...')
    if not z.exists():
        sys.exit(f'{z} not found.')
    if connections(base):
        sys.exit(f'{base} is in use. Nothing must connect to the base database.')
    drop(db)
    run(['createdb', '-T', base, db])
    if (FILESTORE / base).exists():
        shutil.copytree(FILESTORE / base, FILESTORE / db, dirs_exist_ok=True)
    r = odoo(db, 'shell', stdin=IMPORT_CODE, env={'DEMO_ZIP': str(z)})
    out = r.stdout
    if 'DEMO_IMPORT_OK' in out:
        print(f'{db}: import OK: {z.name}')
        return
    print(out[out.find('DEMO_IMPORT_FAILED'):] if 'DEMO_IMPORT_FAILED' in out else out[-3000:] + r.stderr[-3000:])
    sys.exit(f'{db}: import FAILED: {z.name}')


def cmd_changes(a):
    db = a.db or f'demo_{a.slug}'
    r = odoo(db, 'shell', stdin=CHANGES_CODE, env={'DEMO_MODULE': a.module})
    print(r.stdout[r.stdout.find('Last import'):] if 'Last import' in r.stdout else r.stdout[-3000:] + r.stderr[-3000:])


def cmd_drop(a):
    if not exists(a.db):
        print(f'{a.db} does not exist.')
        return
    drop(a.db)
    print(f'{a.db} deleted.')



def cmd_status(a):
    for db in (f'demo_{a.slug}_base', f'demo_{a.slug}'):
        if not exists(db):
            print(f'{db}: missing')
            continue
        demo = psql(db, "select demo from ir_module_module where name='base'")
        imported = psql(db, "select value from ir_config_parameter where key='demo_data.imported_at'")
        mods = psql(db, "select string_agg(name, ', ') from ir_module_module where imported and state='installed'")
        print(f'{db}: managed={managed(db)} odoo_demo_data={demo == "t"} imported_at={imported} '
              f'data_modules=[{mods}] connections={connections(db)}')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('base')
    b.add_argument('--slug', required=True)
    b.add_argument('--apps', required=True, help='comma-separated technical names')
    b.add_argument('--replace', action='store_true')
    bl = sub.add_parser('build')
    bl.add_argument('--slug', required=True)
    bl.add_argument('--zip', required=True)
    bl.add_argument('--db')
    c = sub.add_parser('changes')
    c.add_argument('--slug', required=True)
    c.add_argument('--module', required=True)
    c.add_argument('--db')
    d = sub.add_parser('drop')
    d.add_argument('--db', required=True)
    s = sub.add_parser('status')
    s.add_argument('--slug', required=True)
    a = p.parse_args()
    if a.cmd != 'drop' and not a.slug.replace('_', '').isalnum():
        sys.exit('--slug: use lowercase letters, digits and _ only.')
    {'base': cmd_base, 'build': cmd_build, 'changes': cmd_changes, 'drop': cmd_drop, 'status': cmd_status}[a.cmd](a)


if __name__ == '__main__':
    main()
