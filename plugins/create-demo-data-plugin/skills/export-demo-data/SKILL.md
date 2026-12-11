---
name: export-demo-data
description: Tests an Odoo demo data module the way SaaS imports it, hands the zip over with the steps for Apps > Import Module, and fixes the build when the SaaS import fails. Works on the demo folder that build-demo-data created. Use when a writer's local demo is ready to move to a SaaS database, or when a demo zip fails to import on SaaS.
---

# Export demo data to SaaS

The demo is a data module zip. Your job is to test it like SaaS, give it to the writer with the
import steps, and fix it if SaaS refuses it.

**FILES** (`$S` is `${CLAUDE_PLUGIN_ROOT}/scripts`)

| File | What it's for |
|---|---|
| [`${CLAUDE_PLUGIN_ROOT}/references/demo-setup.md`](../../references/demo-setup.md) | Paths, the demo folder, databases, database safety |
| [`${CLAUDE_PLUGIN_ROOT}/references/data-module-rules.md`](../../references/data-module-rules.md) | Rules for the module, including the rules only SaaS enforces |

Find the demo folder `~/Documents/odoo/demos/<slug>/` first. It has `build_module.py` and
`check_story.py` from [`build-demo-data`](../build-demo-data/SKILL.md). Follow the database
safety rules in `demo-setup.md`.

## 1. Test the export

Stop the demo server, then:

1. **Check for manual changes.** Run
   `python3 -I "$S/demo_db.py" changes --slug <slug> --module demo_<slug>`. For each change the
   writer wants to keep, add it to `build_module.py`. If a change is hard to write by hand
   (for example a website page built in the editor), read the record in the demo database and
   write its values into `build_module.py`.
2. **Rebuild and import into a new database** (add `WEEK=<recording monday>` in front of the
   first command if the demo has a recording week):
   ```bash
   python3 build_module.py
   python3 -I "$S/demo_db.py" build --slug <slug> --zip export/demo_<slug>.zip --db demo_<slug>_check
   ```
   Run `check_story.py` on `demo_<slug>_check`, then
   `python3 -I "$S/demo_db.py" drop --db demo_<slug>_check`. This is the same import SaaS does
   into a new database.

## 2. Hand over the zip

If the test passes, give the zip path and these steps, adjusted to the demo:

- The SaaS database must be on the same series as the local branch, and should be new or empty:
  an import into a database that already has records creates duplicates (a second "Assembly 1").
- Turn on developer mode, go to **Apps > Import Module**, upload the zip, and click **Install**.
  Don't tick **Load demo data**: the records are regular data.
- The import installs the apps the module needs. If it times out, install those apps first and
  import again.
- If the demo has a recording week: the dates are fixed for the week of `<monday>`. To record in
  another week, ask for a rebuild. Re-importing doesn't reset a rehearsed demo: use a new
  database for that.

## 3. Report

Give the zip path, what was tested (import and checks), what wasn't (the SaaS
database itself, and the rules only SaaS enforces: see the rules file), and the record numbers
the demo uses.

## 4. If the SaaS import fails

1. Ask for the full error. It names the file, the line and the record.
2. Fix the cause in `build_module.py`, rebuild, and test again as in step 1.
3. Give the new zip **a new file name**: copy it to `export/demo_<slug>_v<n>.zip` and delete the
   previous `_v` copy. A browser can upload the old file again if the name is the same.
4. If the cause is a rule that isn't in `data-module-rules.md` yet, add it.

## Clean up

When the writer is done with the demo, offer to delete its databases as described in
`demo-setup.md`.
