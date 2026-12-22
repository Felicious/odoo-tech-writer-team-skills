# start-odoo-plugin

Starts your local Odoo Enterprise instance with demo data, using the latest
code, and opens it in your browser (http://localhost:8069 by default).
Use it to check a feature or take screenshots for the documentation.

## Install

```
/plugin install start-odoo-plugin@odoo-tech-writer-team-skills
/reload-plugins
```

See the [main README](../../README.md#setup) to add the marketplace first.

## Usage

```
/start-odoo
```

Add a version to start a different one, for example `/start-odoo saas-20.1`
or `/start-odoo master`. Without one, it uses `20.0`. See
[Run different versions](#run-different-versions).

Add a port to use a different one, for example `/start-odoo 20.0 8070`. If you
don't give a port and 8069 is taken, Claude uses the next free port.

To stop Odoo, ask Claude to stop it. Only that instance stops. Other Odoo
instances keep running.

If another skill named `start-odoo` is also installed (for example, a copy in
`~/.claude/skills/`), the short name is ambiguous. Remove the duplicate, or
use the full name `/start-odoo-plugin:start-odoo`.

Claude will:

1. Check that the Odoo code, Python environment, and PostgreSQL are set up.
2. Get the latest code for the version you asked for.
3. Start Odoo. The first time, it creates the database (for example `odoo20`)
   with demo data. After that, it updates the database to the new code with
   `-u all`. Each instance can only open its own database.
4. Wait until Odoo is ready, check that demo data is loaded, and open
   it in your browser. Log in with `admin` / `admin`.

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
changes anything.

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

## Run several instances

Browsers share cookies between ports on the same host name, so two instances
on `localhost` log each other out. Claude gives each instance its own host
name: `localhost` for port 8069, and `<database>.localhost` for any other port
(for example `http://odoo20.localhost:8070`). Always use the URL Claude gives
you.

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

The folders are managed by
[`scripts/odoo_versions.py`](scripts/odoo_versions.py) (tests:
`python3 plugins/start-odoo-plugin/tests/test_odoo_versions.py`).

## With the Odoo dashboard

If you have the Odoo dashboard from `odoo-writer-setup` (http://odoo.localhost),
`/start-odoo` works with it:

- `/start-odoo 20.0 quick` starts a quick test: a throwaway copy of the
  dashboard's 20.0, with demo data and the 2 to 5 apps you test with most. It's
  ready in about 2 seconds, at an address such as `odoo20-test1.localhost`, and
  never changes your own databases. Claude deletes the copy when the check is
  done. Workflows use the same quick tests when they need Odoo for a short check.
  The first time, Claude asks which apps you test with most. You can change them
  on the dashboard.
- Ask for "my 19.0" or `odoo19.localhost` to open your own dashboard database.
  Before Claude changes anything in it, it saves a snapshot that you can restore
  on the dashboard.
- `/start-odoo` without `quick` still does a full start with its own databases
  (`odoo20`, `odoo201`), for example to test a PR branch in your main folders.

The dashboard and `/start-odoo` share the version folders in
`~/Documents/odoo/versions/`. Remove a dashboard version with **Archive** on the
dashboard, not with `/start-odoo`.

## Notes

- If a step fails, Claude reads the **Run Odoo locally** guide and gives you
  the matching fix.
- Claude never switches the branches of your main folders, force-resets git, runs `sudo`, or deletes
  databases. When a fix needs one of these, Claude gives you the command to
  run.
- Odoo keeps running in the background until you ask Claude to stop it. Your
  database and its data are kept between sessions.
