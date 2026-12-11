---
name: demo-scenario
description: Turns an Odoo tutorial or video script into a demo scenario. Reads the script with the writer, works out the business goal, the conflict the feature solves and the proof on screen, then proposes the records and a run sheet in a brief.md that build-demo-data builds from. Optional step, for when the writer has a script but not yet a clear idea of the data. Use when a writer asks for help with a demo scenario, asks what data a script needs, or wants the demo to show the feature's business value. Doesn't create any records.
---

# Demo scenario from a script

The writer knows what they want to show. Your job is to find the data that makes the feature's
**business value** visible on camera, and write it down in a brief. You don't build anything:
[`build-demo-data`](../build-demo-data/SKILL.md) does that from the approved brief.

**FILES**

| File | What it's for |
|---|---|
| [`${CLAUDE_PLUGIN_ROOT}/references/demo-setup.md`](../../references/demo-setup.md) | The demo folder |
| [`${CLAUDE_PLUGIN_ROOT}/references/brief-template.md`](../../references/brief-template.md) | The brief: fill in both parts |

**RULES**

- The story comes first. Prefer Odoo's runbot demo data (names, products, partners, values), but
  change or add whatever the script needs to show its point. Never drop a beat of the script to
  keep runbot data.
- Don't guess the business goal. If the script doesn't make clear **what problem the feature
  solves and what the viewer gains**, ask. Data that shows the clicks but not the value is a
  failed demo.
- Plan the starting state only. The on-camera steps stay undone in the data (don't plan what the
  presenter plans, don't confirm what the presenter confirms).
- Stop at each **CHECKPOINT** for the writer's answer.

## 1. Understand the script

1. **Get the script.** Ask for the script or outline: a file path, a Google Doc link (read it with
   the Google Drive connector), pasted text, or a description. If there is none yet, ask the
   writer to describe the demo in a few sentences.
2. **Extract the value frame.** From the script, fill in these six lines:
   - **Feature:** the app and feature shown.
   - **Persona:** who uses it (role, company type).
   - **Conflict:** the problem the viewer recognizes (late order, overbooked team, manual work).
   - **Turning point:** the on-camera actions that use the feature.
   - **Proof:** what changes on screen that shows it worked (a red date turns black, a total
     drops, a status changes).
   - **Business outcome:** why it matters (on-time delivery, hours saved, less risk).
3. **Ask the practical questions** with AskUserQuestion:
   - **Target database** (required, no default): the SaaS version (Settings > About, for example
     20.0 or saas-20.1). It has no Odoo demo data: the module creates every record.
   - **Recording week:** only if the script shows something Odoo plans from "now" (planning,
     deadlines, availability, overdue items). Otherwise skip it.
   - **Company:** country, currency and time zone, if the story depends on them (taxes, working
     hours, addresses).
4. **CHECKPOINT.** Restate the value frame in six lines and list each missing or unclear part as
   a question. A conflict or proof that isn't visible in the script is the most common gap: ask
   for it, and offer two or three ways the data could show it. Don't go on until the writer
   confirms the value frame.

## 2. Propose the scenario

1. **Find what drives the conflict and the proof.** Read the feature's code in
   `~/Documents/odoo/odoo` and `~/Documents/odoo/enterprise` to learn which fields, settings and
   conditions make them appear (for example: which date makes a status red, which setting shows
   a column). Start from the runbot demo data: find the Odoo demo records that already tell a
   similar story in the source code, `addons/<app>/data/*demo*.xml` and `addons/<app>/demo/*.xml`
   in `odoo` and `enterprise`, on the target version's branch. Build the scenario by changing them
   or adding to them.
2. **Write `brief.md`** in the demo's folder, `~/Documents/odoo/demos/<slug>/`, from the template.
   Use the folder that already exists for this tutorial, if any (see `demo-setup.md`). Write
   both the build part (records, what is built into the data, checks that follow the script's
   steps) and the story part (value frame, value check).
3. **CHECKPOINT.** Show the writer a short summary of the brief (the records table and the value
   check), and ask:
   - Does the conflict look real to your audience?
   - Is anything in the script missing from the checks?
   - Are the names and amounts right for the market (US or not US)?

   Change the brief until the writer approves it.

## 3. Hand off

Tell the writer where `brief.md` is, then use `create-demo-data-plugin:build-demo-data` with it.
