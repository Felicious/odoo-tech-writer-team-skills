# start-odoo-plugin

Starts a local Odoo Enterprise instance with demo data and opens it in your
browser. Use it to check a feature or take screenshots for the documentation.

## Install

```
/plugin install start-odoo-plugin@odoo-tech-writer-team-skills
/reload-plugins
```

See the [main README](../../README.md#setup) to add the marketplace first.

## What it does

Ask Claude in your own words, for example "open Odoo 19.0" or "check this on
saas-20.1". You don't need a command.

- Claude starts Odoo on the latest code with demo data and opens it in your
  browser. Log in with `admin` / `admin`.
- To test a PR branch, check it out in your `odoo` and `enterprise` folders,
  then ask Claude to start Odoo.
- Other workflows, such as doc-quality-review, use it to check UI labels
  against Odoo while they work.
- If Odoo fails to install or start, Claude finds the cause and fixes what it
  can.

For every command and argument, see [All commands](#all-commands).

## The Odoo dashboard

The [Odoo dashboard](https://github.com/Felicious/odoo-writer-setup/blob/main/scripts/odoo-dashboard/README.md)
runs each Odoo version at a fixed address, such as http://odoo19.localhost,
with your own databases. `setup.sh` in
[odoo-writer-setup](https://github.com/Felicious/odoo-writer-setup) installs
it. The plugin works without it.

With the dashboard, Claude can also open your own dashboard databases and run
quick tests.

### Your dashboard databases

Ask Claude for "my 19.0", or for `odoo19.localhost`, to open your own
dashboard database of that version. If it's stopped, Claude starts it.

- Before Claude changes anything in it, Claude saves a snapshot named
  "Before Claude: ..." and tells you its name. Restore it on the dashboard
  under **Snapshots**.
- Claude never resets, restores, archives, or updates a dashboard database.
  These replace your data or your code, so Claude asks you to use the
  dashboard instead.
- Claude doesn't stop a dashboard database when it's done. Stop it on the
  dashboard.

### Quick tests

A quick test is a throwaway copy of a version, with demo data and the apps you
test with most. It starts in about 2 seconds and never changes your own
databases. Claude's workflows, such as
[doc-quality-review](../doc-quality-review-plugin/README.md), run one when
they need Odoo for a short check. Before Claude deletes it, Claude asks
whether you want to look at it yourself.

A quick test runs the code that the dashboard last installed or updated, not
your main folders. To test a PR branch, ask for a full start instead.

The [dashboard README](https://github.com/Felicious/odoo-writer-setup/blob/main/scripts/odoo-dashboard/README.md#quick-tests)
explains how to choose the apps and how to stop a quick test.

## Fix setup problems

```
/start-odoo doctor
```

Claude checks what local Odoo needs: the system packages, PostgreSQL and
your database account, the `odoo` and `enterprise` code, the Python
environment and its packages, and each extra version. Then it fixes what it
can, and gives you the commands that need `sudo` to run yourself. Claude also
runs this check on its own when Odoo fails to install or start.

The check is `python3 scripts/odoo_versions.py doctor` (add `--log <file>` to
also read an Odoo or install log for known errors). It only reads, and never
changes anything. `bootstrap.sh` at the top of this repo runs the same check.

## Requirements

Complete the one-time setup in the
[Run Odoo locally](https://github.com/Felicious/odoo-writer-setup/blob/main/docs/local-odoo-instance.md)
guide in `odoo-writer-setup` first:

- PostgreSQL installed and running
- `odoo` and `enterprise` cloned in `~/Documents/odoo/`
- `uv`, to run more than one version (`setup.sh` in `odoo-writer-setup` installs it)
- A Python environment at `~/Documents/odoo/.venv-odoo` with Odoo's
  requirements installed
- Linux (`xdg-open` opens the browser)
- For `saas-20.1` and later: a PostgreSQL account without superuser rights.
  If Odoo refuses to start because of this, Claude gives you the command to fix
  it

The dashboard is optional. Quick tests and your dashboard databases need it.

## Run several instances

Browsers share cookies between ports on the same host name, so two instances
on `localhost` log each other out. Claude gives each instance its own host
name: `localhost` for port 8069, and `<database>.localhost` for any other port
(for example `http://odoo20.localhost:8070`). Always use the URL Claude gives
you.

`/start-odoo` uses port 8069, then 8070 and up. The dashboard skips ports
8069 to 8079, so the dashboard and `/start-odoo` can run at the same time.

## Run different versions

If your `odoo` and `enterprise` folders are on the version you ask for, Claude
uses them. For any other version, Claude creates a separate folder the first
time, for example `~/Documents/odoo/versions/saas-20.1/`. Your main folders
don't change, and both versions can run at the same time.

- The first start of a version takes a few minutes and about 3 GB of disk
  space. Later starts only download what changed.
- Don't edit the code in `versions/`. It's only for running Odoo. If you do,
  Claude stops before it overwrites your changes.
- To see your versions and their size, ask "which Odoo versions do I have?".
- To free disk space, ask Claude to remove a version. The database is kept.

The dashboard uses the same folders, so each version is downloaded once.

- If the dashboard or a quick test is running a version, `/start-odoo` doesn't
  update its folder. It starts with the code already there, and tells you.
- After `/start-odoo` updates a folder, the dashboard updates its own database
  of that version the next time it starts it.
- To remove a version that the dashboard has, use **Archive** on the
  dashboard. Claude refuses to remove it.

The folders are managed by
[`scripts/odoo_versions.py`](scripts/odoo_versions.py) (tests:
`python3 plugins/start-odoo-plugin/tests/test_odoo_versions.py`).

## All commands

| Command | What it does | Needs the [dashboard](#the-odoo-dashboard) |
| --- | --- | --- |
| `/start-odoo [version] [port]` | A full start, from your main folders or a version folder | No |
| `/start-odoo [version] main-folders` | A full start from your main folders only | No |
| `/start-odoo doctor` | Checks and fixes your setup | No |
| `/start-odoo 20.0 quick` | A quick test. Claude's workflows run it. | Yes |
| "Open my 19.0" | Opens your own dashboard database of that version | Yes |

```
/start-odoo [version] [port] [quick | main-folders | doctor]
```

| Argument | What it does |
| --- | --- |
| `version` | `20.0` (the default), `saas-20.1`, `master`, and so on. See [Run different versions](#run-different-versions). |
| `port` | A port number, for example `8070`. Without one, Claude uses 8069, or the next free port from 8070 if 8069 is taken. |
| `quick` | Starts a quick test instead of a full start. See [Quick tests](#quick-tests). |
| `main-folders` | Runs only from your main `odoo` and `enterprise` folders. If they aren't on that version, Claude stops and tells you which branch each one is on. |
| `doctor` | Checks and fixes your setup. See [Fix setup problems](#fix-setup-problems). |

For a full start, Claude:

1. Checks that the Odoo code, Python environment, and PostgreSQL are set up.
2. Gets the latest code for the version you asked for.
3. Starts Odoo. The first time, it creates the database (for example `odoo20`)
   with demo data. After that, it updates the database to the new code with
   `-u all`. Each instance can only open its own database.
4. Waits until Odoo is ready, checks that demo data is loaded, and opens it in
   your browser. Log in with `admin` / `admin`.

To stop Odoo, ask Claude to stop it. Only that instance stops. Other Odoo
instances keep running.

## Notes

- If a step fails, Claude runs the doctor. If the doctor doesn't explain the
  error, Claude reads the **Run Odoo locally** guide and gives you the
  matching fix.
- Claude never switches the branches of your main folders, force-resets git,
  runs `sudo`, or deletes databases. When a fix needs one of these, Claude
  gives you the command to run.
- Odoo keeps running in the background until you ask Claude to stop it. Your
  database and its data are kept between sessions.
- If another skill named `start-odoo` is also installed (for example, a copy in
  `~/.claude/skills/`), the short name is ambiguous. Remove the duplicate, or
  use the full name `/start-odoo-plugin:start-odoo`.
