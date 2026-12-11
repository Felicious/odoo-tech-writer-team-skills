# Demo setup: shared by every skill in this plugin

Read this before you run a command from [`build-demo-data`](../skills/build-demo-data/SKILL.md)
or [`export-demo-data`](../skills/export-demo-data/SKILL.md).
[`demo-scenario`](../skills/demo-scenario/SKILL.md) only needs the folder layout.

## Paths

- Scripts: `${CLAUDE_PLUGIN_ROOT}/scripts/` (below: `$S`).
- Shared references: `${CLAUDE_PLUGIN_ROOT}/references/`: this file,
  [`brief-template.md`](brief-template.md) and [`data-module-rules.md`](data-module-rules.md).
- Each skill's own references: `${CLAUDE_PLUGIN_ROOT}/skills/<skill>/references/`.
- Odoo workspace: `~/Documents/odoo` (`odoo`, `enterprise`, `.venv-odoo`), as for
  [`/start-odoo`](../../start-odoo-plugin/skills/start-odoo/SKILL.md).

## The demo folder

Each demo lives in `~/Documents/odoo/demos/<slug>/`. `<slug>` is the demo's short name: lowercase
letters, digits and `_` only. The module name is `demo_<slug>`. The folder is outside the plugin
and the scratchpad so that the files last between sessions: a later rebuild (another recording
week, more records, a fix after a SaaS error) starts from them.

**One folder per tutorial.**

- Before you create a folder, list `~/Documents/odoo/demos/`. If one is for the same tutorial
  (same script, feature or brief), use it and its slug. If you aren't sure, ask the writer.
- Never make a second folder or slug for the same tutorial (no `_v2`, `_new` or `_test`). A new
  version replaces the files in the folder.
- Everything for the demo goes in its folder, in the files below. Logs and other temporary files
  go in the scratchpad.

| File | Written by | Read by |
|---|---|---|
| `brief.md` | `demo-scenario` (full brief) or `build-demo-data` (records and checks only) | `build-demo-data` |
| [`odoo_datamodule.py`](../scripts/odoo_datamodule.py) | copied from `$S` | `build_module.py` |
| `build_module.py` | `build-demo-data` | `build-demo-data`, `export-demo-data` |
| `check_story.py` | `build-demo-data` | `build-demo-data`, `export-demo-data` |
| `export/demo_<slug>/`, `export/demo_<slug>.zip` | `build_module.py` (replaced at each build) | `export-demo-data` |

## Databases

- `demo_<slug>_base`: apps only. Never serve it or edit it.
- `demo_<slug>`: the demo, created by importing the zip into a copy of the base.
- `demo_<slug>_check`: a temporary database to test an export. Drop it after the test.

[`$S/demo_db.py`](../scripts/demo_db.py) creates, rebuilds and deletes these databases. It refuses to touch any
other database. Run `python3 -I "$S/demo_db.py" --help` for its commands.

## Serving the demo

- Ports: any two free ports, one for HTTP and one for gevent. Ask the system for them:
  ```bash
  python3 -c 'import socket
  for _ in range(2):
      s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1]); s.close()'
  ```
  Open `http://127.0.0.1:<port>`, not `localhost`: two Odoo servers on `localhost` share
  cookies and log each other out.
- Start the server with `run_in_background`:
  ```bash
  cd ~/Documents/odoo/odoo && ../.venv-odoo/bin/python odoo-bin -d demo_<slug> --db-filter='^demo_<slug>$' \
      --addons-path=addons,../enterprise --http-port=<port> --gevent-port=<gevent port> > <scratchpad>/demo_<slug>.log 2>&1
  ```
  Wait for `HTTP service (werkzeug) running`, run `xdg-open http://127.0.0.1:<port>/web/login`,
  and give the login: `admin` / `admin`.
- Stop the server (`TaskStop`, or `pkill -f "db-filter=\^demo_<slug>\$"`) before any `build`:
  `build` replaces the demo database.

## Database safety (every skill)

- Never write to the `start-odoo` databases (`odoo20`, `odoo201`, ...), `mrp_tuto` or any
  database that `demo_db.py` didn't create. A database you read records from is read only.
- Never delete a database yourself with `dropdb`. `demo_db.py drop` and `build` are the only
  ways.
- The demo folder and its databases are kept for later rebuilds. When the writer is done with a
  demo, offer to delete `demo_<slug>` and `demo_<slug>_base` with `demo_db.py drop`, and delete
  them only after they agree.
