# Odoo Technical Writer Team Skills

A Claude Code plugin marketplace maintained by the Odoo technical writing team.

## Setup

### Install all plugins (quick start)

Clone this repo, then run the bootstrap script from its root:

```
./bootstrap.sh
```

It registers the plugin marketplace, installs every plugin, flags duplicate personal skills, and checks what `/start-odoo` needs, including the `sudo` commands to run in a normal terminal. Then run `/reload-plugins` in Claude Code. Use `./bootstrap.sh --check` to check without changing anything.

### Initialize CLAUDE.md

When you run `/init` in a Claude Code session, it will scan the codebase and generate a `CLAUDE.md` summarizing the repo's structure, conventions, and build/test commands, so future Claude Code sessions have that context automatically.

#### Prerequisites

- Claude Code installed and authenticated
- A local clone of the `odoo/documentation` repository

##### Steps

1. Open a terminal in the repo root:

```
cd <path_to_documentation_repo_root>
```

2. Start Claude Code:

```
claude
```

3. Run the init command:

```
/init
```

4. Review the generated `CLAUDE.md` and edit anything inaccurate or missing before relying on it.

5. [Keep CLAUDE.md local-only](#ensure-claudemd-is-local-only).

> **Notes**
>
> - If a `CLAUDE.md` already exists in your clone, `/init` will offer to update it rather than overwrite blindly. Review the diff before accepting.
> - Re-run `/init` any time the repo structure or conventions change significantly.

#### Ensure CLAUDE.md is local-only

When using a local `CLAUDE.md` for Claude Code, you don't want it tracked, committed, or causing merge or divergence noise across branches. Ignore it via your local git config instead of the repo's `.gitignore`.

> **Important**
>
> Do not update `.gitignore` because it is a tracked file. If you add `CLAUDE.md` to it, that change lives on your branch only, so as soon as you switch branches (or someone else does), you'll see it as an untracked/diverged change. `.git/info/exclude` is local-only. It is never committed, never pushed, and works the same regardless of which branch you're on.

##### Steps

1. Make sure `CLAUDE.md` isn't already tracked by git:

```
git ls-files --error-unmatch CLAUDE.md
```

If this returns an error (did not match any files), move on to step 2.

If it succeeds, the file is tracked; run this first (to untrack it; doesn't touch your local file):

```
git rm --cached CLAUDE.md
```

2. Add `CLAUDE.md` to your local exclude file:

```
echo "CLAUDE.md" >> .git/info/exclude
```

3. Verify it's being ignored:

```
git check-ignore -v CLAUDE.md
```

You should see `.git/info/exclude:<line>:CLAUDE.md.`

`CLAUDE.md` will now stay local to your clone, untouched by branch switches, pulls, or status checks, and won't show up in `git status`.

### Plugin setup

1. Clone the repo:

   ```
   git clone git@github.com:Felicious/odoo-tech-writer-team-skills.git
   ```

2. In Claude Code, add the clone as a local plugin marketplace (run from the directory that contains your clone, or swap in the absolute path):

   ```
   /plugin marketplace add ./odoo-tech-writer-team-skills
   ```

3. Install the plugins:

   ```
   /plugin install get-pr-links-plugin@odoo-tech-writer-team-skills
   /plugin install doc-impact-plugin@odoo-tech-writer-team-skills
   /plugin install pr-to-task-plugin@odoo-tech-writer-team-skills
   /plugin install pr-summarizer-plugin@odoo-tech-writer-team-skills
   /plugin install rst-meta-description-plugin@odoo-tech-writer-team-skills
   /plugin install check-redirects-plugin@odoo-tech-writer-team-skills
   /plugin install start-odoo-plugin@odoo-tech-writer-team-skills
   /plugin install audit-odoo-tutorials-plugin@odoo-tech-writer-team-skills
   /plugin install tutorial-audit-sheet-plugin@odoo-tech-writer-team-skills
   /plugin install doc-quality-review-plugin@odoo-tech-writer-team-skills
   /plugin install create-demo-data-plugin@odoo-tech-writer-team-skills
   /reload-plugins
   ```

Because the marketplace is added from your local clone, `git pull` in that directory picks up new skills without re-adding the marketplace — see [Updating](#updating).

### Available plugins

| Plugin | Skill command | Description |
|---|---|---|
| `get-pr-links-plugin` | `/get-pr-links-plugin:get-pr-links-from-freeze-runbot` | Extracts PR links from runbot freeze HTML and writes them to the release notes Google Sheet |
| `doc-impact-plugin` | `/doc-impact-plugin:doc-impact <pr-url>` | Analyzes a GitHub PR for documentation impact and drafts a task for writers |
| `pr-to-task-plugin` | `/pr-to-task-plugin:pr-to-task <pr-url-or-number>` | Resolves GitHub PR(s) to their Odoo task URL |
| `pr-summarizer-plugin` | `/pr-summarizer-plugin:pr-summarizer` | Summarizes code changes to document them in a PR description |
| `rst-meta-description-plugin` | `/rst-meta-description-plugin:rst-meta-description` | Drafts a meta description for a single .rst file by suggesting highlights, asking user for emphasis, and writing the description into a ..meta:: block based on Odoo's style guidelines |
| `check-redirects-plugin` | `/check-redirects` | Builds the docs, serves them locally, and opens test URLs for redirect rules added or changed in a commit |
| `start-odoo-plugin` | `/start-odoo [version] [port]` | Starts a local Odoo Enterprise instance with demo data and the latest code, on port 8069 or next to other running instances. With the Odoo dashboard, also starts quick tests (`/start-odoo 20.0 quick`) |
| `audit-odoo-tutorials-plugin` | `/audit-odoo-tutorials <app> [google-doc-url]` | Tutorial audit phase 1: lists an app's Odoo Tutorials videos by publication date and writes them to a Google Doc tab (one tab per app) |
| `tutorial-audit-sheet-plugin` | `/tutorial-audit-sheet` | Tutorial audit phase 2: turns the phase 1 list into a Google Sheet that finds duplicates and sets priorities. Needs `gws` |
| `doc-quality-review-plugin` | `/doc-quality-review-plugin:doc-quality-review <files> [--branch] [--browser [url]]` | Reviews docs pages for accuracy against the odoo/enterprise source and for style against the US or Not US rules, and proposes numbered fixes. The check in a running Odoo instance is opt-in (`--browser`) |
| `create-demo-data-plugin` | `/create-demo-data` (entry point), `/demo-scenario`, `/build-demo-data`, `/export-demo-data` | Builds demo data for a tutorial as a data module in a local Odoo instance, checks it, and exports a zip to import on SaaS. Needs `start-odoo-plugin` |

See each plugin's own `README.md` under `plugins/<name>/` for details.

The two tutorial audit plugins work together: run `audit-odoo-tutorials` first, then `tutorial-audit-sheet` on its output. See the [tutorial audit workflow](plugins/audit-odoo-tutorials-plugin/README.md#tutorial-audit-workflow), including [how to set up `gws`](plugins/tutorial-audit-sheet-plugin/README.md#set-up-gws).

`create-demo-data-plugin` holds several skills that hand off to each other. Start with `/create-demo-data` if you're not sure which one you need. See [how the skills work together](plugins/create-demo-data-plugin/README.md#how-the-skills-work-together).

### Updating

Since the marketplace points at your local clone, pull the latest changes and refresh the marketplace:

```
cd odoo-tech-writer-team-skills
git pull
```

```
/plugin marketplace update odoo-tech-writer-team-skills
/reload-plugins
```

You can also toggle auto-update for the marketplace via `/plugin` → Marketplaces, so a `git pull` is all you need going forward.

### Adding a new skill

1. Create `plugins/<new-plugin>/.claude-plugin/plugin.json` and `plugins/<new-plugin>/skills/<skill-name>/SKILL.md`.
2. Reference any bundled scripts with `${CLAUDE_PLUGIN_ROOT}/scripts/...` instead of hardcoded personal paths.
   A plugin can hold several skills (`plugins/<plugin>/skills/<skill-a>/`, `skills/<skill-b>/`). Keep a reference used by one skill in that skill's `references/`, and one shared by several skills in `plugins/<plugin>/references/` (see `create-demo-data-plugin`).
3. Add an entry for the plugin in `.claude-plugin/marketplace.json`.
4. Bump the plugin's `version` on every subsequent change.
5. Commit and push — team members with auto-update enabled pick it up automatically after their next `git pull`; others run `git pull` followed by `/plugin marketplace update odoo-tech-writer-team-skills`.
