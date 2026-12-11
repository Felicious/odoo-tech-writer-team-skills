---
name: create-demo-data
description: Entry point for demo data in Odoo. Works out what the writer has (a script, a list of records, records in a local database, or a SaaS import that failed) and hands off to the right skill of this plugin - demo-scenario, build-demo-data or export-demo-data. Use when a technical writer asks for demo data, sample records or a populated database for a tutorial, demo, video or script and it isn't clear which step they need, or when they run /create-demo-data.
---

# Demo data: pick the right skill

This skill only routes. It does no work of its own. The three skills it routes to share the demo
folder and databases described in
[`${CLAUDE_PLUGIN_ROOT}/references/demo-setup.md`](../../references/demo-setup.md).

```
A script or an idea ─────▶ demo-scenario ── brief.md ──┐
A list of records ─────────────────────────────────────┼─▶ build-demo-data ── zip ──▶ export-demo-data ──▶ SaaS
Records in a local database ───────────────────────────┘                                    ▲
A SaaS import that failed ──────────────────────────────────────────────────────────────────┘
```

## Route

Read the request (and any file or link it gives), then pick the **first** row that fits:

| The writer has | Use | Then |
|---|---|---|
| A SaaS import of a demo zip that failed, or a zip ready to test and hand over | [`export-demo-data`](../export-demo-data/SKILL.md) | Done |
| A list of the records they want (models, counts, states), an approved `brief.md`, or records already in a local database (built by hand) | [`build-demo-data`](../build-demo-data/SKILL.md) | It offers `export-demo-data` |
| A script, outline or idea, but no clear records yet, or they ask for help with the scenario | [`demo-scenario`](../demo-scenario/SKILL.md) | It hands off to `build-demo-data` |

If two rows fit, or none does, ask the writer with AskUserQuestion. Offer the rows as options,
in the words of the table.

Then use the chosen skill (`create-demo-data-plugin:<skill>`), and pass on everything the writer
already gave: the script, the target version, the records, the recording week.
