---
name: start-odoo
description: Starts a local Odoo Enterprise instance with demo data, at http://localhost:8069 by default or on another port next to instances that are already running. Can run different Odoo versions at the same time: a version that the main folders are not on gets its own code folder. Pulls the latest code, creates the database with demo data on first run (or updates it with -u all), waits until Odoo is ready, and opens it in the browser. Use when the user asks to start, launch, run, or open local Odoo, or wants a local instance with demo data for checking features or taking screenshots. Also stops the instance, and lists or removes the extra version folders, when asked. Falls back to the "Run Odoo locally" guide in odoo-writer-setup if a step fails.
---

Start a local Odoo Enterprise instance with demo data and open it in the browser, at http://localhost:8069 by default. This skill runs the commands from the **Run Odoo locally** guide in the `odoo-writer-setup` repo. When a step fails, use that guide as the fallback (see **FALLBACK**).

**SETTINGS**

- Version: from `$ARGUMENTS` if given (for example `20.0`, `saas-20.1`, `master`), otherwise `20.0`.
- Workspace: `~/Documents/odoo`. Main folders: `odoo` and `enterprise`, with the Python environment `.venv-odoo`. Extra versions: `versions/<version>/`, with their own `odoo`, `enterprise` and `.venv`. They are Git worktrees, managed by `odoo_versions.py`. Don't mention worktrees to the user unless they ask.
- Database: `odoo` + the version without dots or the `saas-` prefix (`20.0` → `odoo20`, `saas-20.1` → `odoo201`, `master` → `odoomaster`).
- Port: from `$ARGUMENTS` if given (a plain number such as `8070`), otherwise `8069`.
- Gevent port: any free port that no other instance uses. Start from the port + 100 (`8069` → `8169`) and go up until `ss -ltnH "sport = :<gevent port>"` prints nothing.
- Host name: browsers share cookies between ports on the same host name, so two instances on `localhost` log each other out. Give each running instance its own:
  - Port `8069`: `localhost`.
  - Any other port: `<database>.localhost`. Don't use `127.0.0.1`: the demo servers of `create-demo-data-plugin` use it.
- URL: `http://<host name>:<port>`. Login: `admin` / `admin`.
- Log file: `odoo-<database>.log` in the scratchpad directory (or `/tmp` if there is none).

**STEPS**

1. **Check the setup.** Run these checks in one command and stop at the first failure (go to **FALLBACK**, section "One-time setup"):
   - `~/Documents/odoo/odoo/odoo-bin` exists, `~/Documents/odoo/enterprise` exists, and `~/Documents/odoo/.venv-odoo/bin/python` exists.
   - `pg_isready` succeeds. If PostgreSQL isn't running, tell the user to run `sudo systemctl start postgresql` (it needs their password). Don't run sudo yourself.

2. **Choose the code folders:**
   ```bash
   python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/odoo_versions.py" resolve <version>
   ```
   It prints the folders, the Python environment and the database to use in the next steps. Look at `source`:
   - `main`: the main `odoo` and `enterprise` folders are on this version. Use them.
   - `version`: this version has its own folder in `~/Documents/odoo/versions/`. Use it.
   - `missing`: there is no folder for this version yet. Create it in step 4.

   Before you use `version` or `missing`, look at `main_branches`. If a main folder is on a work branch of the requested version (for example `20.0-my-fix`), ask the user whether to run their work from the main folders or a clean copy of the version.

   If `$ARGUMENTS` contains `main-folders`, only `main` is accepted: for any other `source`, stop and tell the user which main folder is on which branch. Never switch the branches of the main folders yourself: they can contain the user's work.

3. **Check the port and the database.** List what is running:
   ```bash
   ss -ltnpH "sport = :<port>"
   pgrep -af '[o]doo-bin' || echo "no Odoo running"
   ```
   - **This database is already running, on any port:** open that instance (step 8) and tell the user. Don't start a second copy of the same database.
   - **The port is free:** continue.
   - **Something else uses the port, and the user asked for that port:** tell the user what is using it and ask for another port. Don't stop the other process.
   - **Something else uses the port, and the user didn't ask for a port:** use the next free port, starting from `8070`, and tell the user.

   If other Odoo instances are running, leave them running. Then choose a free gevent port and the host name (see **SETTINGS**).

4. **Download the latest code.** It depends on `source`:

   **`main`:**
   ```bash
   git -C ~/Documents/odoo/odoo pull --ff-only
   git -C ~/Documents/odoo/enterprise pull --ff-only
   ```
   - If a pull fails because the machine is offline (`Could not resolve host`), continue with the code already there and tell the user.
   - For any other failure (local changes, no tracking information, can't fast-forward), continue with the current code, and report the error and the matching fix from the guide's **Troubleshooting → `git pull` fails** section. Never run `git reset --hard`, `git checkout -f`, or `git stash` yourself: they can delete the user's work.

   **`missing`:** tell the user that this is a one-time setup for this version, that it takes a few minutes and about 3 GB of disk space, and that their main folders don't change. Then run this with `run_in_background`:
   ```bash
   python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/odoo_versions.py" setup <version>
   ```
   If it stops halfway, run it again: it continues where it stopped.

   **`version`:**
   ```bash
   python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/odoo_versions.py" update <version>
   ```
   - If it reports changed files, or a branch or commit it didn't create, show the message to the user and ask what to do. Don't discard anything yourself.
   - If the machine is offline, continue with the code already there and tell the user.

5. **Start Odoo.** Check whether the database exists with `psql -lqt | cut -d'|' -f1 | grep -qw <database>`, then start Odoo with `run_in_background`, writing to the log file. `<odoo folder>` and `<python>` are the `odoo` and `python` values from step 2. Always keep `--db-filter`: without it, the instance can open another instance's database.
   - **Database doesn't exist yet:** create it with demo data:
     ```bash
     cd <odoo folder> && <python> odoo-bin -d <database> --db-filter='^<database>$' --http-port=<port> --gevent-port=<gevent port> --addons-path=addons,../enterprise -i web_enterprise --with-demo 2>&1 | tee <log file>
     ```
   - **Database exists:** update it to the code you just pulled:
     ```bash
     cd <odoo folder> && <python> odoo-bin -d <database> --db-filter='^<database>$' --http-port=<port> --gevent-port=<gevent port> --addons-path=addons,../enterprise -u all 2>&1 | tee <log file>
     ```

6. **Wait until it's ready.** Run a second background command that waits until the log contains `Modules loaded.` or a failure (`Traceback`, `CRITICAL`, `ERROR`, `Address already in use`), with a time limit of about 10 minutes. Then print the matching lines. If it fails, go to **FALLBACK**.
   - If the log says `Odoo cannot run with superuser role`: newer versions (`saas-20.1` and later) refuse a PostgreSQL account with superuser rights, and the setup guide used to give it these rights. Give the user this command to run in the prompt (it needs their password), then start again:
     ```
     ! sudo -u postgres psql -d postgres -c 'ALTER ROLE "<their user name>" WITH NOSUPERUSER CREATEDB'
     ```
     Their account can still create and delete its own databases, and older versions keep working.

7. **Check the demo data.** Run:
   ```bash
   psql -d <database> -tAc "select demo from ir_module_module where name = 'base'"
   ```
   - `t`: demo data is loaded.
   - `f`: the database was created without demo data. Tell the user how to load it: open `<URL>/odoo/settings?debug=1`, go to **Developer Tools**, and click **Load demo data**. "Activate the developer mode (with tests assets)" doesn't load demo data.

8. **Open it.** Run `xdg-open <URL>/web/login`, then tell the user:
   - the URL and the login (`admin` / `admin`), and to use exactly that host name if other instances are running,
   - the database name and branch,
   - whether demo data is loaded,
   - anything skipped or failed along the way (for example a `git pull` that failed),
   - that you can stop Odoo when they're done.

**STOPPING ODOO**

Stop only the instance the user means. If several are running and it isn't clear which one, list them (`pgrep -af '[o]doo-bin'`) and ask.

- If you started it in this session, stop the background task with `TaskStop`.
- Otherwise, stop the process that listens on its port, after checking that it is Odoo:
  ```bash
  pid=$(ss -ltnpH "sport = :<port>" | grep -oP 'pid=\K[0-9]+' | sort -n | head -1)
  if [ -n "$pid" ] && ps -o args= -p "$pid" | grep -q 'odoo-bin'; then kill "$pid"; else echo "No Odoo process found on port <port>"; fi
  ```
- Never run `pkill -f odoo-bin`: it stops every Odoo instance on the machine, including ones that other sessions use.
- Confirm with `ss -ltnH "sport = :<port>"`: no output means it's stopped (it can take a few seconds). Tell the user the database and its data are kept.

**EXTRA VERSIONS**

When the user asks which versions are on their laptop, or wants to free disk space:
- List them, with their size: `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/odoo_versions.py" list`.
- To remove one, run `remove <version>` first. It only shows what would be removed. Tell the user the folder and size, and after they agree, run `remove <version> --yes`.
- The database is kept. If the user also wants to delete it, give them the command `dropdb <database>` to run, and warn them that its data can't be recovered and that the main folders use the same database for this version.

Never delete a version folder with `rm`, and never edit the code in it: the user's own work belongs in the main folders.

**FALLBACK**

If any step fails and the cause isn't obvious from the error, read the **Run Odoo locally** guide and follow its matching section (**One-time setup**, **Start Odoo**, **Load demo data**, or **Troubleshooting**). Look for it in this order:

1. Local file: `~/Documents/odoo/odoo-writer-setup/docs/local-odoo-instance.md`
2. From git, if the local branch doesn't have it:
   ```bash
   git -C ~/Documents/odoo/odoo-writer-setup fetch -q origin
   git -C ~/Documents/odoo/odoo-writer-setup show origin/main:docs/local-odoo-instance.md \
     || git -C ~/Documents/odoo/odoo-writer-setup show origin/docs/run-odoo-locally:docs/local-odoo-instance.md
   ```
3. On GitHub: https://github.com/Felicious/odoo-writer-setup/blob/main/docs/local-odoo-instance.md (until PR #9 is merged: https://github.com/Felicious/odoo-writer-setup/blob/docs/run-odoo-locally/docs/local-odoo-instance.md)

Then tell the user what failed, quote the exact error line from the log, and give the fix from the guide. Steps that need `sudo` or that delete data (`dropdb`, `git reset --hard`) are for the user to run: give them the command and don't run it yourself.

If the guide doesn't cover the error, show the last 30 lines of the log file and say so.
