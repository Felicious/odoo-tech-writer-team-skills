# create-demo-data-plugin

Generate demo data for Odoo tutorials by building and testing records in a local Odoo database. Once ready, have it exported as a **data module** zip file. Then, you'll import the zip on SaaS with
**Apps > Import Module**.

This skill is meant to bypass our rather manual process of creating database records manually through the SaaS UI.

- [Install](#install)
- [For writers](#for-writers): which skill to start with, what you give and get, how to import
- [For programmers](#for-programmers): the build loop, the databases, what each file does
- [Requirements](#requirements)

## Install

```
/plugin install create-demo-data-plugin@odoo-tech-writer-team-skills
/reload-plugins
```

See the [main README](../../README.md#setup) to add the marketplace first. This plugin also needs
`start-odoo-plugin`.

## For writers

### How the skills work together

```mermaid
flowchart LR
    A["A script or an idea"] --> R{{"/create-demo-data<br/>picks the skill"}}
    B["A list of records"] --> R
    C["Records in a local database"] --> R
    D["A SaaS import that failed"] --> R
    R --> S["demo-scenario<br/>optional<br/><b> (🧍‍♂️ must approve brief 🧍‍♀️) </b>"]
    R --> BD
    R --> E
    S -- "brief.md" --> BD["build-demo-data<br/>the core: builds and checks<br/><b> (🧍‍♂️verifies in the local database's UI 🧍‍♀️) </b>"]
    BD -- ".zip" --> E["export-demo-data<br/>tests the zip like SaaS<br/><b> (🧍‍♂️ gets the zip 🧍‍♀️) </b>"]
    E -- "you import" --> SaaS[("SaaS database")]
```

Start from what you have. `/create-demo-data` only picks the skill. Each skill then offers the
next one, so you don't have to remember the order. At each 🧍‍♂️ checkpoint, Claude stops and waits
for your answer.

### Pick a starting point

| You have | Start with | You give | You get |
|---|---|---|---|
| A script, an outline or an idea | `/demo-scenario` | The script (file, Google Doc link or pasted text) and the SaaS version | An approved `brief.md`, then the build starts |
| A list of records | `/build-demo-data` | The SaaS version and the records, for example "3 salespeople, 10 confirmed orders" | A local demo to click through, and `export/demo_<slug>.zip` |
| Records you made by hand in a local database | `/build-demo-data` | The name of the database | The same records, rebuilt as a module |
| A zip that SaaS refused | `/export-demo-data` | The full error message | A fixed zip with a new file name |
| You aren't sure | `/create-demo-data` | Any of the above | The right skill, with what you said passed on |

The SaaS version is always required (Settings > About, for example `20.0` or `saas-20.1`). Claude
builds on that version's branch, because a module only imports on the series it was built on.

### Ask for data

You get the most reliable result when the request says:

> Create demo data for a SaaS `<version>` database. It needs
> `<records, for example 3 salespeople, 10 confirmed orders, posted invoices, 1 tiered commission plan>`.

Add the recording week only if the data has dates that depend on "now" (planning, deadlines,
overdue invoices):

> We record in the week of `<date>`.

To plan the data from a script instead:

> Help me plan the demo data for `<script path or Google Doc link>`, for a SaaS `<version>`
> database.

### Example: from request to import

1. Asked Claude to create demo data from an outline

   ![A request to create demo data from an outline, and the table of records that Claude proposes](images/request-records.png)

2. Get back a `localhost` link to the local database and steps to check out the data that was generated. (btw the login is set to `admin/admin` by default).

   ![The link to the local database and the numbered steps to verify the records](images/verify-steps.png)

3. In the local database, go through the data and workflow to check whether the records are correct. Feel free to keep prompting Claude to generate more records, or directly add them yourself in the local database. If you do the latter, remember to prompt Claude to save those records if you'd like to keep them!
4. Once the data it's ready, run the Claude prompt to export the data as a zip file.
5. **Import the zip file.** Once Claude has created the zip file, open your SaaS database, which must be on the same version as the build.
6. In developer mode, go to **Apps > Import Module**, upload the zip file, and click **Install**. Leave **Load demo data** unticked.

   ![The Import Module window in the Apps app, with the Module file field and the Install button](images/import-module.png)

See [Import the zip on SaaS](#import-the-zip-on-saas) for what to do if the import times out.

### What each skill does with you

**`demo-scenario`** (optional)

- Reads the script and fills in six lines: the feature, the persona, the **conflict** (the
  problem the viewer recognizes), the turning point (the on-camera clicks), the **proof** (what
  changes on screen) and the business outcome.
- If the script doesn't show the conflict or the proof, Claude asks you, and offers two or three
  ways the data could show it.
- Writes `brief.md`: the records, their role in the story, and the expected result of each step.
  You approve it.

**`build-demo-data`** (the core)

- Shows a table of the records and the checks (counts, states, totals). You approve it.
- Starts Odoo on your version with `start-odoo`, builds the data, and checks every expected state.
- Opens the demo at `http://127.0.0.1:<port>` (login `admin` / `admin`) and gives you up to 10
  steps to check it yourself.
- Ask for "more data" to make the database look full. Claude adds records without breaking any
  check.

**`export-demo-data`**

- Asks which edits you made by hand in the UI to keep, adds them to the build, and imports the
  zip into a new test database, the same way SaaS does.
- Gives you the zip and the import steps. If SaaS still refuses it, paste the error: Claude fixes
  the build and gives you a zip with a new name.

### Import the zip on SaaS

1. Use a SaaS database on the **same version** as the build, ideally new or empty.
2. Turn on developer mode.
3. Go to **Apps > Import Module**, upload the zip, and click **Install**. Don't tick **Load demo
   data**: the records are regular data.
4. If the import times out, install the apps it needs first, then import again.

### Five things that surprise writers

- **Dates are fixed when the zip is built.** If the demo has anything Odoo plans from "now" (work
  orders, deadlines, overdue invoices), give the recording week. To record in another week, ask
  for a rebuild.
- **Existing records are duplicated.** The zip creates every record itself, including its copies
  of Odoo's demo records such as "Wood Corner". An import into a database that already has
  records makes a second "Wood Corner". Use a new, empty SaaS database, and a new one again to
  reset a rehearsed demo.
- **Every user costs money.** Each internal user is a paid SaaS user, so only the users the story
  needs get a login. Logins must be email addresses.
- **UI edits are lost at a rebuild** unless Claude copies them into the build first. Before a
  rebuild, Claude lists what changed in the UI since the last import. Tell Claude which records
  you added on purpose.
- **A `demos` folder shows up on your computer.** It's in `~/Documents/odoo/demos/`, and each
  project gets its own folder in there. Could potentially be handy for backing up or duplicating
  databases, but not sure what to do with it yet!

### Where your demo lives

One folder per tutorial: `~/Documents/odoo/demos/<slug>/`. It stays between sessions, so a later
rebuild (a new week, more records, a SaaS fix) starts from it. You only need to open `brief.md`
and the zip in `export/`.

## For programmers

### The build loop

```mermaid
flowchart LR
    L["odoo_datamodule.py"] -. "imported by" .-> B["build_module.py<br/>Claude writes it for each demo"]
    B -- "writes" --> Z["export/demo_slug.zip<br/>demo_records.xml + the manifest"]
    Z --> DB["demo_db.py build<br/>copies the base, imports the zip"]
    DB -- "creates" --> D[("demo_slug")]
    D -- "odoo-bin shell" --> C["check_story.py<br/>tests, then rolls back"]
    D --> SV["served on a free port<br/>the writer verifies"]
    DB -. "import fails: the error names the XML line" .-> B
    C -. "a check fails, or the writer asks for more records" .-> B
    SV -. "demo_db.py changes: UI edits to keep" .-> B
```

This loop runs inside `build-demo-data`. A rebuild always starts from the clean base, so it takes
about 10 seconds and gives the same result every time. `export-demo-data` runs the same loop once
more into `demo_slug_check`.

### The databases

```mermaid
flowchart LR
    F["Fresh install of the apps<br/>no Odoo demo data"] -- "demo_db.py base" --> BASE[("demo_slug_base<br/>apps only, like a new SaaS database<br/>never served or edited")]
    BASE -- "createdb -T, then import the zip" --> DEMO[("demo_slug<br/>served to the writer")]
    BASE -- "createdb -T, then import the zip" --> CHECK[("demo_slug_check<br/>export test, dropped after")]
```

- Every database that `demo_db.py` creates has the flag `demo_data.managed = 1` in
  `ir_config_parameter`. `drop` and `build` refuse any database without it.
- No demo database starts from Odoo's demo data, because a SaaS database doesn't have it. Claude
  reads runbot names and values from the demo XML files in the source code
  (`addons/<app>/data/*demo*.xml`, `addons/<app>/demo/*.xml`) and copies them into the module.
- The `start-odoo` databases (`odoo20`, `odoo201`, ...) are never written to.

### What each file does

A file used by one skill is in that skill's `references/`. A file used by several skills is at
the plugin root, and skills reach it through `${CLAUDE_PLUGIN_ROOT}`. In the skills, `$S` means
`${CLAUDE_PLUGIN_ROOT}/scripts`.

```
create-demo-data-plugin/
├── references/                       # shared by several skills
│   ├── demo-setup.md                 #   demo folder, databases, serving, database safety
│   ├── brief-template.md             #   build part (records, checks) + story part (demo-scenario)
│   └── data-module-rules.md          #   rules for build_module.py
├── scripts/                          # shared by several skills
│   ├── demo_db.py                    #   creates, rebuilds and deletes the demo databases
│   └── odoo_datamodule.py            #   writes the data module, refuses what SaaS would refuse
└── skills/
    ├── create-demo-data/             # entry point: routes only
    ├── demo-scenario/
    ├── build-demo-data/
    │   └── references/
    │       └── check_story_skeleton.py
    └── export-demo-data/
```

| File | What it does | Used by |
|---|---|---|
| `skills/create-demo-data/SKILL.md` | Routes only. Picks the first row of a table that fits (failed import, records, script). Asks the writer if two rows fit or none does. Passes on the version, the records and the week. | The writer's entry point |
| `skills/demo-scenario/SKILL.md` | Turns a script into the six-line value frame, then into `brief.md`. Reads the feature's code to find which fields make the conflict and the proof appear. Two checkpoints. Creates no records. | Optional first step |
| `skills/build-demo-data/SKILL.md` | The core. Gets the request and looks up the models (required fields, the business method for each state), runs `start-odoo`, builds and fixes, writes and runs `check_story.py`, serves the demo, gives verification steps, adds more data, hands off. | Main path |
| `skills/export-demo-data/SKILL.md` | Runs `changes`, rebuilds into `demo_slug_check`, runs the story check there, drops it, and hands over the zip and the SaaS steps. On a SaaS error: fix, rebuild, rename to `_v<n>.zip`, add the rule to the rules file. | Last step |
| `scripts/demo_db.py` | Command line tool with 5 commands. `base`: installs the apps (plus `base_import_module` and `web_enterprise`) into `demo_slug_base`. `build`: drops the demo database, copies the base with `createdb -T`, imports the zip with `_import_zipfile` in `odoo-bin shell`, and records `demo_data.imported_at`. `changes`: counts, for each model, the module records edited and other records created since the import. `status` and `drop`. Refuses databases it didn't create, and databases in use. | build, export |
| `scripts/odoo_datamodule.py` | Python builder for an XML-only data module. Its docstring is the API reference. Fails the build on a login that isn't an email address. | Copied into each demo folder |
| `references/demo-setup.md` | Shared ground rules: paths, one folder per tutorial, who writes which file, database names, serving on two free ports, database safety. | All skills |
| `references/brief-template.md` | Template for `brief.md`. The build part (records, built-in conditions, checks) is always there. The story part (value frame, value check) comes only from `demo-scenario`. | scenario, build |
| `references/data-module-rules.md` | Lessons from failed imports: the order of the script, rules only SaaS enforces, no references to demo records or to localized IDs, business methods instead of `state` writes, field names that change between versions, groups for settings, dates and time zones. | build, export |
| `skills/build-demo-data/references/check_story_skeleton.py` | Skeleton of `check_story.py`: helpers for records and times, one placeholder step, OK or FAIL for each check, then `env.cr.rollback()`. | Template for new checks |

### Files made for each demo

In `~/Documents/odoo/demos/<slug>/`:

| File | Written by | Read by |
|---|---|---|
| `brief.md` | `demo-scenario` (full) or `build-demo-data` (build part only) | `build-demo-data` |
| `odoo_datamodule.py` | copied from `$S` | `build_module.py` |
| `build_module.py` | `build-demo-data` | build, export. Run it again with `WEEK=<monday>` for another week. |
| `check_story.py` | `build-demo-data` | build, export |
| `export/demo_<slug>/`, `export/demo_<slug>.zip` | `build_module.py`, replaced at each build | `demo_db.py build`, the writer |

### odoo_datamodule in one screen

```python
from odoo_datamodule import DataModule, Ref, Refs, Eval, refs, week_clock

at = week_clock(tz='Europe/Brussels')            # $WEEK, else next Monday
m = DataModule('demo_x', 'Demo: X', depends=['purchase_stock'])
m.comment('Hinges on order')
m.record('vendor', 'res.partner', name='Wood Corner', supplier_rank=1)
m.record('po', 'purchase.order', partner_id=Ref('vendor'))
m.function('purchase.order', 'button_confirm', Eval("[ref('po')]"))   # a business method, not state=
m.function('stock.picking', 'write',
           Eval("obj(ref('po')).picking_ids.ids", 'purchase.order'), {'scheduled_date': at(2, 10)})
m.write('export')                                # export/demo_x/ + export/demo_x.zip
```

Values:

- `str`, `int`, `float`: written as text.
- `datetime`, `date`: written without microseconds.
- `bool`, `None`: written as `eval`.
- `Ref`: a many2one. `Refs`: a many2many `Command.set`.
- `Eval(expr, model)`: anything else. `obj()` exists only when a model is given.

The manifest version is `'1.0'`, so Odoo adds the target series at import.

### Other skills and tools it uses

- **`start-odoo`** (`start-odoo-plugin`, in this repo, required). Checks the workspace and
  PostgreSQL, checks that `odoo` and `enterprise` are on the requested branch, and pulls both.
  `build-demo-data` always passes the target version, because `start-odoo` uses 20.0 when it gets
  none.
- **odoo-writer-setup** (a repo). Sets up the workspace once:
  `~/Documents/odoo/{odoo,enterprise,.venv-odoo}` and PostgreSQL. Its "Run Odoo locally" guide is
  the fallback of `start-odoo`. This plugin doesn't call it.
- **Odoo.** `base_import_module` (the module behind Apps > Import Module; `_import_zipfile` is its
  server method), `odoo-bin shell` for imports, checks and `changes`, and the `odoo` and
  `enterprise` source code, where Claude finds required fields, button methods and demo XML.
- **Claude Code tools.** AskUserQuestion for checkpoints and routing, `run_in_background` and
  TaskStop to serve and stop the demo, the Google Drive connector to read a script from a Google
  Doc link, and the scratchpad for logs.

## Requirements

- The `start-odoo-plugin` setup: PostgreSQL, `odoo` and `enterprise` in `~/Documents/odoo/` on
  the same branch, and `~/Documents/odoo/.venv-odoo`.
- A SaaS database on the same series as the target version, ideally new or empty.
- SaaS refuses some data that a local import accepts, such as logins that aren't email
  addresses. `odoo_datamodule.py` catches the ones it can.
- Claude never writes to the `start-odoo` databases or to other databases it didn't create, and
  asks before it deletes a demo's databases.
