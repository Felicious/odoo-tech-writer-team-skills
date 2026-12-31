# docs-reorg-plugin

The docs-reorg skill is designed to classify documentation pages according to the Diátaxis framework. This README provides an overview of its functionality and usage.

## Functionality

- **Classification**: The skill evaluates documentation pages against the 4+1 content types defined by the Diátaxis framework.
- **Mixed Content Detection**: It flags pages that contain mixed content types and provides recommendations for splitting them into more coherent sections.
- **Navigation Structure Generation**: The skill can generate a navigation structure suitable for a Diátaxis-organized documentation site.

## Usage

1. **Install the plugin**: `/plugin install docs-reorg-plugin@odoo-tech-writer-team-skills`, then `/reload-plugins`.
2. **Run classification**: run `/docs-reorg-plugin:docs-reorg <file-or-folder>`, or use one of the prompts below from your documentation repository.
3. **Review output**: Analyze the classification results and follow the recommendations for reorganization.

## Example Prompts

- Classify a specific documentation page:
  ```
  Classify docs/getting-started.md
  ```

- Check if a page is a reference or another type:
  ```
  Is docs/api/authentication.md a reference page or something else?
  ```

- Request a split plan for a mixed-content page:
  ```
  This page feels mixed — can you produce a split plan for docs/concepts/overview.md?
  ```

## Output

**Classification table** — one row per type, with confidence (high / medium / low) and a one-line reason:

| Type | Confidence | Reasoning |
|---|---|---|
| Tutorial | low | No learning goal or stated outcome |
| How-to | high | Imperative steps, specific goal, assumes competence |
| Explanation | medium | Two paragraphs of background before the steps |
| Reference | low | No parameter tables or lookup structure |
| Way-finding/Landing | low | Contains procedural content |

**Primary type and mixed verdict**

**Split plan** (mixed pages only) — a lean list of proposed output pages with their types. No rewriting — the user decides where content goes during implementation.

## Content types

| Type | The reader wants to… |
|---|---|
| Tutorial | Learn by doing, for the first time |
| How-to | Get a specific thing done |
| Explanation | Understand — concepts, decisions, context |
| Reference | Look up a fact while working |
| Way-finding/Landing | Find the right page to go to |

Full definitions and diagnostic signals: [`skills/docs-reorg/references/page-types.md`](skills/docs-reorg/references/page-types.md)
Reasoning and boundary decisions: [`skills/docs-reorg/references/reasoning.md`](skills/docs-reorg/references/reasoning.md)

## Files in this skill

| File | Purpose |
|---|---|
| `skills/docs-reorg/SKILL.md` | Workflow instructions for Claude |
| `skills/docs-reorg/references/page-types.md` | Type definitions, confidence scoring, diagnostic signals, common mixed patterns |
| `skills/docs-reorg/references/reasoning.md` | Conceptual foundation — the Diátaxis axes, what each type actually is, how to reason about boundaries |

