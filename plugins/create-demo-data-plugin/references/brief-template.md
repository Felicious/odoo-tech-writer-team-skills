# Demo brief template

Save as `brief.md` in the demo's folder (`~/Documents/odoo/demos/<slug>/`, one per tutorial: see
[`demo-setup.md`](demo-setup.md)), and fill in. If the folder already has a `brief.md`, update it.
Keep it short: the writer reads it to approve the data, and
[`build-demo-data`](../skills/build-demo-data/SKILL.md) uses it to write `build_module.py` and
`check_story.py`.

The brief has two parts:

- **Build part** (always): the target, the records, what is built into the data, and the checks.
  `build-demo-data` needs only this part. When the writer brings a list of records without a
  brief, `build-demo-data` writes this part from their request.
- **Story part** (only from [`demo-scenario`](../skills/demo-scenario/SKILL.md)): the value
  frame and the value check. It explains *why* each record exists. `build-demo-data` keeps the
  numbers it depends on, but doesn't fill it in.

```markdown
# Demo: <title>

**Target:** SaaS <version>
**Recording week:** <Mon date | not needed: no dates depend on "now">
**Company:** <country, currency, time zone, if the data depends on them>
**Script:** <path or link, if any>

<!-- ===== Build part ===== -->

## Records

| Record | Count | Role | Source |
|---|---|---|---|
| Oak Desk (product) | 1 | The order that misses its deadline | runbot |
| Assembly 1 (work center) | 1 | The bottleneck: 43 h of work for a 40 h week | runbot |

Scenarios are built off Odoo's runbot demo data, read from the demo XML files in the source code
(`addons/<app>/data/*demo*.xml`, `addons/<app>/demo/*.xml`, and the same in `enterprise`): the
same names and values, so the demo looks like Odoo's other docs and videos. The SaaS database
has no demo data, so the module creates every record, including the ones copied from runbot.

Role: why the record is there (the main story, a condition the demo depends on, or extra records
that make the database look full). Source: "runbot" (name and values copied from a runbot
record) or "new" (invented for the story: say why).

## Built into the data

- <Each condition the demo depends on, and the number that makes it work.>
  Example: Assembly 2 is nearly empty, because a kanban drop replans every card in the target
  column and would undo earlier fixes.

## Checks

What must be true in the database. `check_story.py` tests each line.

| Step | Action (on camera, or "none") | Expected result |
|---|---|---|
| 1 | none | 3 salespeople in the Europe team, 10 confirmed orders |
| 4 | Plan all orders | **Conflict shows:** Oak Desk #2 ends after its deadline |
| 8 | Move the card to Assembly 2 | **Proof:** Oak Desk #2 ends on time |

For a demo without a story, the checks are the states the writer asked for (counts, statuses,
totals). For a story, they follow the script's steps.

<!-- ===== Story part (demo-scenario only) ===== -->

## Value frame

- **Feature:** ...
- **Persona:** ...
- **Conflict:** ... (what the viewer sees that is wrong or painful)
- **Turning point:** ... (the on-camera actions)
- **Proof:** ... (what changes on screen)
- **Business outcome:** ... (the gain in time, money or risk)

## Value check

- The conflict is visible at step <n> without explanation: <how>.
- The proof is visible at step <n>: <how>.
- The business outcome the voice-over states: <sentence>. The data supports it because <reason>.

## Open questions

- ...
```
