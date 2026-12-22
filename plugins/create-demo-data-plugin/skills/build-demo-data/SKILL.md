---
name: build-demo-data
description: Builds demo data in a local Odoo database as an importable data module (XML records and function calls, reusing Odoo's runbot demo names and values), checks that the records end up in the expected states, serves the demo for the writer to verify, and adds more records on request. Works from a list of the records the writer wants and the target SaaS version, a brief.md written by demo-scenario, or records already in a local database (built by hand). Use when a technical writer wants demo data, sample records or a populated database for a tutorial, demo or video and can say what records they need, or wants more records in an existing demo.
---

# Build demo data

The writer says what data they want. Your job is the database: records built as a **data
module**, so the same data can be imported on SaaS with Apps > Import Module. The local demo
database is created by importing that module, exactly like SaaS does. So what the writer checks
locally is what gets exported, and the export is already tested.

**FILES** (`$S` is `${CLAUDE_PLUGIN_ROOT}/scripts`)

| File | What it's for |
|---|---|
| [`${CLAUDE_PLUGIN_ROOT}/references/demo-setup.md`](../../references/demo-setup.md) | **Read it first.** Paths, the demo folder, databases, serving, database safety |
| [`${CLAUDE_PLUGIN_ROOT}/references/data-module-rules.md`](../../references/data-module-rules.md) | Rules for `build_module.py` |
| [`${CLAUDE_PLUGIN_ROOT}/references/brief-template.md`](../../references/brief-template.md) | The build part of `brief.md` |
| [`${CLAUDE_PLUGIN_ROOT}/skills/build-demo-data/references/check_story_skeleton.py`](references/check_story_skeleton.py) | Skeleton of `check_story.py` |

**RULES**

- Start from Odoo's runbot demo data: copy the demo records that fit the request, then change
  them or add to them. The SaaS database has no demo data, so the module creates every record,
  including the copied ones. The local demo database has no demo data either, so what the writer
  checks is what SaaS gets.
- Build the starting state only. Don't do the on-camera steps in the data (don't plan what the
  presenter plans, don't confirm what the presenter confirms).
- If a `brief.md` has a story part (from [`demo-scenario`](../demo-scenario/SKILL.md)), keep
  every number the conflict and the proof depend on.
- Follow the database safety rules in `demo-setup.md`.
- Stop at each **CHECKPOINT** for the writer's answer.

## 1. Get the request

1. **Read what the writer gave.** An approved `brief.md` (from `demo-scenario`) or a request in
   their words, such as "3 salespeople, 10 confirmed orders, posted invoices, 1 tiered commission
   plan". If they only have a script and no idea of the records, offer `demo-scenario` in one
   line and let them choose.
   If the records already exist in a local database (built by hand in the UI), read them there
   in `odoo-bin shell` and turn them into the request: models, counts, states, and the names and
   values to reuse. Only read that database.
2. **Ask only for what's missing**, with AskUserQuestion:
   - **Target version** (required, no default): the SaaS version (Settings > About, for example
     20.0 or saas-20.1). Everything below runs on that version's branch.
   - **The records** (required): models, counts, and the state each must be in.
   - **Recording week** (only if needed): ask only when the data has dates Odoo plans from "now"
     (work orders, deadlines, availability, overdue invoices). Otherwise leave it out: the build
     uses next Monday as its reference week.
3. **Look up the models.** Before you write the brief, read the code in
   `~/Documents/odoo/odoo` and `~/Documents/odoo/enterprise` for each model the request names:
   - **Required fields and relations:** what each record needs before it imports (a sales order
     needs a customer, a manufacturing order needs a bill of materials).
   - **Business methods for each state:** the method the form's button calls (find the button in
     the view XML, then the method). "Confirmed" is `action_confirm`, not `state='sale'`.
   - **What decides each expected result:** the field, compute or setting behind it (which date
     makes a status red, which group shows a column), so the data hits it and `check_story.py`
     can test it.
   - **The runbot records to start from:** find the Odoo demo records that already tell a
     similar story in the source code: `addons/<app>/data/*demo*.xml` and `addons/<app>/demo/*.xml`,
     in `odoo` and `enterprise`. Copy their names, values and links into the brief, then change or
     add what the request needs.

   Skip what the brief already settles. Field names change between versions: confirm them in the
   base database once it exists (section 3, step 1; see the rules file).
4. **Write the build part of `brief.md`** (if there is no brief): the records with their counts
   and states, what is built into the data, and the checks: one line per state the writer asked
   for (counts, statuses, totals).
5. **CHECKPOINT.** Show the records table and the checks. Change them until the writer agrees.

## 2. Start Odoo

Run the `start-odoo` skill with the target version and `main-folders` (for example
`/start-odoo saas-20.1 main-folders`). Always pass both: `start-odoo` uses 20.0 when it gets no
version, and the scripts of this plugin only run from the main folders. It checks that `odoo` and `enterprise`
are on that branch and pulls the code. If they are on another branch, stop: the export only
imports on the same series.

## 3. Build the data

1. **Create the folder and the base database.** If the tutorial already has a folder (see
   `demo-setup.md`), use it and its slug, and skip `mkdir`:
   ```bash
   mkdir -p ~/Documents/odoo/demos/<slug> && cp "$S/odoo_datamodule.py" ~/Documents/odoo/demos/<slug>/
   python3 -I "$S/demo_db.py" base --slug <slug> --apps <app1>,<app2>
   ```
   `--apps` lists technical module names (for example `mrp_workorder,purchase_stock`). The base
   takes about a minute.
2. **Write `build_module.py`.** Follow the rules file and the API in the docstring of
   `odoo_datamodule.py`. Read the models of the apps in the source code for field names and
   business methods.
3. **Build and fix.** Run from the demo folder (add `WEEK=<monday>` in front of the first command
   only if there is a recording week):
   ```bash
   python3 build_module.py
   python3 -I "$S/demo_db.py" build --slug <slug> --zip export/demo_<slug>.zip
   ```
   If the import fails, the error names the file line and record. Fix the build script and run
   both commands again. The rules file lists the usual causes.
4. **Check the data.** Write `check_story.py` from `check_story_skeleton.py`. It tests each line
   of the brief's checks. For an on-camera step, it plays the step server-side with the method
   the button or drag calls, checks the expected result, and rolls back. To find what a button or
   drag calls, read the view: `<button name=...>` in the XML, or the JS of the view for drags and
   drops. Run it:
   ```bash
   cd ~/Documents/odoo/odoo && ../.venv-odoo/bin/python odoo-bin shell -d demo_<slug> \
       --addons-path=addons,../enterprise --no-http --log-level=error < ~/Documents/odoo/demos/<slug>/check_story.py
   ```
   Prefix it with `WEEK=<monday>` if the build uses one. Every check must pass. If a step can't
   run server-side (a pure UI interaction), check the data that step depends on instead, and say
   which steps only the writer can check.
5. **Serve it** as described in `demo-setup.md`, and give the URL and the login.

## 4. Let the writer verify

1. **Give the verification steps:** at most 10 numbered steps that follow the checks. Each step
   gives the menu path, the record to open by its name, and the expected result. If the brief has
   a story part, mark the step where the conflict shows and the step where the proof shows. Then
   add the record numbers from the database (for example `WH/MO/00010 = Oak Desk #2`).
2. **Offer more data.** Say in one line that you can make the database look fuller (more
   salespeople on a team, more products, more past orders). When the writer asks for it:
   - Add the records in `build_module.py` with loops, using runbot-style names and values.
   - Keep the checked numbers intact: don't fill the idle resource, don't add stock that hides a
     shortage, don't add orders that change a total the script reads out.
   - Rebuild, and run `check_story.py` again. Extra records must never break a check.
3. **Rebuild after each change.** Stop the server first. Before a rebuild, run
   `python3 -I "$S/demo_db.py" changes --slug <slug> --module demo_<slug>`. If it lists edits the
   writer made on purpose in the UI, add them to `build_module.py` first, or they are lost.
   Changes from rehearsing the steps can be discarded: a rebuild resets the demo.
4. **CHECKPOINT.** Loop until the writer says the local demo is ready to export.

## 5. Hand off

Stop the demo server, then use [`create-demo-data-plugin:export-demo-data`](../export-demo-data/SKILL.md) with the slug.
