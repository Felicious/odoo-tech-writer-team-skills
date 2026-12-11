# Writing the data module

`build_module.py` ([`build-demo-data`](../skills/build-demo-data/SKILL.md)) uses
[`odoo_datamodule.py`](../scripts/odoo_datamodule.py) and writes one XML file of records and
function calls. The docstring of `odoo_datamodule.py` is the API reference.

## Order of the script

1. Constants from the brief at the top (records, quantities, dates), so the data is easy to
   change.
2. Settings, then master data (partners, employees, products, configuration), then
   transactions (orders, tickets, requests).
3. Confirm the transactions with `function()` calls, then `write` the values that the
   confirmation overwrites.
4. Extra records last.

Put an `m.comment()` before each group that says why it exists, above all for the records a
check depends on.

## Rules only SaaS enforces

The local import test can't catch these. `odoo_datamodule.py` refuses the ones it can check.

- **Logins must be email addresses.** SaaS refuses any other login ("Login must be a valid email
  address : demo"). Use the user's email as the login. The build fails on a login without `@`.
- **Each internal user counts as a paid user** on the SaaS subscription. Create only the users
  the story needs, and make the others portal users or contacts. Employees (`hr.employee`) and
  contacts have no login and cost nothing.
- **Use the same series.** A module only imports on the series it was tested on (20.0, saas-20.1).

## References and external IDs

- **Give every record its own ID** in the module (`m.record('vendor', ...)`). Refer to another
  module's record (`Ref('uom.product_uom_unit')`) only if it exists in a **clean** install of the
  module's `depends`: `base.main_company`, `base.user_admin`, `uom.*`, `stock.warehouse0`,
  groups, and data records (not demo) of the apps.
- **Never refer to Odoo demo records** (`hr.employee_*`, `mrp.product_*`,
  `product.product_category_office`, `base.res_partner_1`). They don't exist on a SaaS database
  without demo data, and the import stops. To reuse a demo record, copy its name and values into
  a new record of the module. To check an ID, look it up in the clean base:
  `env.ref('<xmlid>', raise_if_not_found=False)` in `odoo-bin shell -d demo_<slug>_base`.
- **Records come before the records that refer to them.** A `Ref` to an ID defined later fails.
- **Don't refer to taxes, accounts, journals or payment terms** by ID: their IDs depend on the
  localization (`account.1_tax_...`). Leave them empty and Odoo applies the target's defaults.
  Totals with tax then depend on the SaaS database's localization: tell the writer.
- **Users who are also customers:** create the contact first, then the user with
  `partner_id=Ref(<contact>)`, so orders can refer to the same contact.
- **Don't recreate what the apps create.** The admin user is already a member of the default
  Sales team: adding that membership again stops the import ("duplicate membership").

## Workflow states

- **Use the business methods**, and write `state` only when no method exists (a sales order's
  "Quotation Sent" is set by sending an email). Confirm with `function()` calls:
  `action_confirm` (sales, manufacturing), `button_confirm` (purchases), `action_apply_inventory`
  (stock counts on `stock.quant` created with `context="{'inventory_mode': True}"`),
  `action_post` (invoices), `action_approve` (commission plans). They create the moves,
  pickings and work orders a real flow creates. Call the approval last, once the record's lines
  are in place.
- **Set values that the confirmation overwrites afterwards** with a `write` call (for example a
  manufacturing order's deadline, a receipt's scheduled date, a sales order's `date_order`:
  confirming sets it to today).
- **Records an app generates from another record** (commission plan targets and tiers are
  generated from the plan's dates and type): `unlink` the generated ones with a function call,
  then create yours. Writing them as new records next to the generated ones creates duplicates.
- **Fields that default to the current user** (`invoice_user_id` on invoices, `user_id` on
  orders) are filled with the importing user: OdooBot locally, the admin on SaaS. Write
  `invoice_user_id=None` (`eval="False"`) to keep one empty.
- **Without Inventory, delivered quantities are typed in.** An order whose products are invoiced
  on delivery stays "To Invoice" until `qty_delivered` is written on its lines.
- **Document numbers:** leave `name` empty and the sequence numbers the record. A `name` set by
  the module (to keep `S00022`) doesn't move the sequence: the next order created on
  SaaS starts at `S00001`.
- Leave the on-camera steps undone.

## Expressions

- `Eval` text runs at import with `ref()`, `Command`, `datetime`, `timedelta` and
  `relativedelta`. `obj()` exists only when `Eval` has a `model`: `obj()` is
  `env[model].browse`, so `Eval("obj(ref('p_desk')).product_tmpl_id.id", 'product.product')`.
- Find a record by its position: `Eval("obj().env.ref('stock.warehouse0').lot_stock_id.id", 'stock.warehouse')`.

## Field names change between versions

Check every model's fields in the base database before you write them:
`print(sorted(env['resource.calendar.attendance']._fields))` in `odoo-bin shell -d demo_<slug>_base`.
Examples from 20.0: attendances have no `name`; `product.product` has `is_storable`, not
`type='product'`; `ir.config_parameter` has `set_str`, not `set_param`. An `Invalid field` error at
import means a wrong name.

## Settings

A setting in **Settings** that only shows a feature is usually a group. Add it to all users:
`m.record('base.group_user', 'res.groups', implied_ids=Eval("[Command.link(ref('mrp.group_mrp_routings'))]"))`.
Find the group in the app's `res_config_settings.py` (`implied_group=`). Don't run
`res.config.settings` `execute`: it can install or remove apps.

## Dates and time zones

- Pass `datetime` and `date` objects or text without microseconds: `2026-12-03 00:30:35.27`
  fails at import. `odoo_datamodule.py` writes `datetime` and `date` values in Odoo's format.

- Use `week_clock(tz=...)`: `at(day_offset, hour, minute)` returns the UTC text Odoo stores for a
  local time in the demo week. The week comes from `WEEK=<monday>` (default: next Monday).
- **Anything Odoo plans from "now" must be in the future** on the recording day (work orders,
  availability, delivery dates). A demo built for a past week plans from today and breaks.
- **Working hours use each resource's time zone**, not the company's. Set `tz` on the
  `resource.resource` of the records that have working hours (for example work centers and
  employees), and use a calendar of the module:
  ```python
  m.function('resource.resource', 'write',
             Eval(f"obj().browse({refs(['emp_anita', 'emp_eli'])}).resource_id.ids", 'hr.employee'),
             {'tz': TZ})
  ```
  The browser's time zone decides what the presenter sees: tell the writer which one the checks
  assume.

## Content

- **Names:** reuse runbot names (the demo company, Wood Corner, Deco Addict, Anita Oliver, Office
  Chair). Invent only what the story needs, in the same style, for the market of the
  documentation (US or not US).
- **Abundance:** generate extra records in loops, after the story records. Extra records must not
  change a number the story depends on. Run `check_story.py` again after adding them.
- **Leave out** images, attachments and binary fields unless the script shows them. Leave out
  lot or serial tracking unless the story needs it: it adds required steps.
- **One company:** use the default company. Multi-company stories need extra care (each record's
  `company_id`, the allowed companies of the admin user).

## Check the result in the XML

After `python3 build_module.py`, `export/demo_<slug>/data/demo_records.xml` is the exact content
that SaaS imports. Read a few records of each model once, to catch a wrong value early.
