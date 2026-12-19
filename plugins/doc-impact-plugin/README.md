# doc-impact-plugin

Triages a change for documentation impact, and posts the writer's decision to its triage issue in
[mktus-tools/dashboard](https://github.com/mktus-tools/dashboard). A change is all the odoo/odoo and
odoo/enterprise PRs of one Odoo task, or one PR whose description names no task. Run it with nothing to
pick from your changes waiting for triage and your backlog items waiting for analysis on the Docs work Project, or give it the issue, or any one of
the change's PRs.

## Usage

```
/doc-impact-plugin:doc-impact
/doc-impact-plugin:doc-impact https://github.com/mktus-tools/dashboard/issues/123
/doc-impact-plugin:doc-impact https://github.com/odoo/enterprise/pull/134736
```

1. Claude analyzes all the change's PRs together against your local docs clone and shows the result.
2. You choose **Docs needed** or **No docs**. For **No docs**, you give a one-line reason.
3. You say what, if anything, was wrong in the analysis. Each answer becomes an evaluation flag.
4. Claude posts the analysis as a comment on the triage issue and sets its labels:
   - **Docs needed:** label `docs-needed`.
   - **No docs:** label `no-docs`, and the issue is closed as "not planned" with `No docs: <reason>`.
   - The evaluation flags from step 3.
   - On the Docs work Project, Status becomes **Needs docs** or **No docs needed**.
5. For **Docs needed**, Claude can also copy the task description and open the Odoo task page.

### Backlog items

Backlog items come from a shipped release's release notes, with the label `release-note` and Kind
**Backlog** on the Project. A release note means users see the change, so a backlog item always needs
docs. For a backlog item, the skill finds the change's PRs from its R&D tasks, searches the docs of
that release (for example the `saas-20.1` branch), and shows the doc pages and lines to update. You
don't choose **Docs needed** or **No docs**. You check the analysis and say what was wrong in it, and
Claude posts it as a comment. The labels, Status and open state stay as they are.

### Evaluation flags

The flags measure how good this skill's analysis is. No flag on a decided issue means the analysis was right.

| Label | Meaning |
| --- | --- |
| `eval: wrong verdict` | Claude said docs were needed when they weren't, or the reverse. Added automatically when your decision differs from Claude's. |
| `eval: missed pages` | Claude missed doc pages or lines that need a change. |
| `eval: wrong pages` | Claude listed doc pages or lines that need no change. |
| `eval: wrong summary` | Claude described the change wrongly. |

If you find a problem later, for example a missed page while you write the docs, add the flag to the issue by hand.

Nothing is posted before you choose. The dashboard's feed opens one triage issue for each US-scope PR
and assigns it to the module's writers, and puts it on the Docs work Project. Run the skill with no
argument to list yours, or open the Project's My triage view.

## Requirements

- `gh` CLI, logged in with an account that can read odoo/enterprise
- **Triage** access (or higher) to mktus-tools/dashboard, to add labels and close issues
- **Write** access to the Docs work Project (https://github.com/orgs/mktus-tools/projects/2), and the
  `project` scope for `gh`: run `gh auth refresh -h github.com -s project` once
- A clone of odoo/documentation at `/home/odoo/Documents/odoo/documentation` (the team's standard path),
  or give another path on a `Docs:` line after the URL
- Optional: `xclip` and `xdg-open`, for the Odoo task step
