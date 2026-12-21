#!/usr/bin/env bash
# bootstrap.sh - one-step onboarding for the Odoo tech writer team skills.
#
# What it does:
#   1. Registers this repo's plugin marketplace from GitHub (so it always tracks the
#      default branch, whichever branch you have checked out locally).
#   2. Installs every plugin listed in .claude-plugin/marketplace.json.
#   3. Warns about personal skills in ~/.claude/skills that duplicate a plugin skill.
#   4. Checks everything the start-odoo skill needs, with the start-odoo plugin's doctor, and
#      prints the commands to fix what's missing. It never runs sudo.
#
# Usage:
#   ./bootstrap.sh               install plugins and check prerequisites
#   ./bootstrap.sh --check       only check (no changes)
#   DRY_RUN=1 ./bootstrap.sh     print the claude commands instead of running them

set -uo pipefail

MARKETPLACE_NAME="odoo-tech-writer-team-skills"
MARKETPLACE_SOURCE="Felicious/odoo-tech-writer-team-skills"
RAW_URL="https://raw.githubusercontent.com/${MARKETPLACE_SOURCE}/master/.claude-plugin/marketplace.json"
WORKSPACE="${ODOO_WORKSPACE:-$HOME/Documents/odoo}"

CHECK_ONLY=0
[[ "${1:-}" == "--check" ]] && CHECK_ONLY=1

ok()   { printf '  \033[32m✔\033[0m %s\n' "$*"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }
bad()  { printf '  \033[31m✘\033[0m %s\n' "$*"; }
step() { printf '\n\033[1m%s\033[0m\n' "$*"; }
run()  { if [[ "${DRY_RUN:-0}" == 1 ]]; then echo "  [dry-run] $*"; else "$@"; fi; }

# ---------------------------------------------------------------- 1. Claude CLI
step "1. Claude Code"
if ! command -v claude >/dev/null 2>&1; then
  bad "'claude' isn't installed or isn't on your PATH. Install Claude Code first, then rerun."
  exit 1
fi
ok "claude found"
if ! command -v python3 >/dev/null 2>&1; then
  bad "python3 is required to read marketplace.json."
  exit 1
fi

# ---------------------------------------------------------------- 2. Marketplace
step "2. Plugin marketplace"
if [[ $CHECK_ONLY == 0 ]]; then
  if claude plugin marketplace list 2>/dev/null | grep -q "❯ ${MARKETPLACE_NAME}\b"; then
    source_line=$(claude plugin marketplace list 2>/dev/null | grep -A1 "❯ ${MARKETPLACE_NAME}\b" | tail -1)
    if grep -qi 'folder' <<<"$source_line"; then
      warn "Marketplace is registered from a local folder, so it only shows the branch you have checked out."
      warn "To track GitHub instead: claude plugin marketplace remove ${MARKETPLACE_NAME} && rerun this script."
    fi
    run claude plugin marketplace update "$MARKETPLACE_NAME" >/dev/null 2>&1
    ok "marketplace '${MARKETPLACE_NAME}' updated"
  else
    if run claude plugin marketplace add "$MARKETPLACE_SOURCE"; then
      ok "marketplace added from GitHub (${MARKETPLACE_SOURCE})"
    else
      bad "Couldn't add the marketplace. Check that you have access to ${MARKETPLACE_SOURCE}."
      exit 1
    fi
  fi
fi

# ---------------------------------------------------------------- 3. Plugins
step "3. Plugins"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
manifest="$script_dir/.claude-plugin/marketplace.json"
manifest_tmp=""
if [[ -f "$manifest" ]] && git -C "$script_dir" rev-parse --abbrev-ref HEAD 2>/dev/null | grep -qx master; then
  :
else
  # Not on master (or not run from a checkout): read the published list instead.
  manifest_tmp=$(mktemp)
  if curl -fsSL "$RAW_URL" -o "$manifest_tmp" 2>/dev/null; then
    manifest="$manifest_tmp"
  elif [[ ! -f "$manifest" ]]; then
    bad "Couldn't read marketplace.json (offline, or no access to the repo)."
    exit 1
  else
    warn "Offline: using the local marketplace.json (branch may not list every plugin)."
  fi
fi

mapfile -t plugins < <(python3 -c '
import json, sys
for p in json.load(open(sys.argv[1]))["plugins"]:
    print(p["name"])' "$manifest")
[[ -n "$manifest_tmp" ]] && rm -f "$manifest_tmp"

installed=$(claude plugin list 2>/dev/null)
plugin_fail=0
for p in "${plugins[@]}"; do
  if grep -q "❯ ${p}@${MARKETPLACE_NAME}" <<<"$installed"; then
    ok "$p (already installed)"
  elif [[ $CHECK_ONLY == 1 ]]; then
    bad "$p (not installed)"; plugin_fail=1
  elif run claude plugin install "${p}@${MARKETPLACE_NAME}" >/dev/null 2>&1; then
    ok "$p installed"
  else
    bad "$p failed to install. Try: claude plugin install ${p}@${MARKETPLACE_NAME}"; plugin_fail=1
  fi
done
[[ $CHECK_ONLY == 0 ]] && echo "  Run /reload-plugins in Claude Code to load them."

# ---------------------------------------------------------------- 4. Duplicates
step "4. Duplicate skills"
dups=0
if [[ -d "$HOME/.claude/skills" ]]; then
  for p in "${plugins[@]}"; do
    skill="${p%-plugin}"
    if [[ -d "$HOME/.claude/skills/$skill" ]]; then
      warn "~/.claude/skills/$skill duplicates $p. Move it to ~/.claude/skills/.trash/ to use the plugin version."
      dups=1
    fi
  done
fi
[[ $dups == 0 ]] && ok "no personal copies shadowing plugin skills"
echo "  Note: a pr-summarizer synced from claude.ai may also appear. That's separate from the plugin."

# ---------------------------------------------------------------- 5. Odoo prereqs
step "5. Local Odoo prerequisites (for /start-odoo)"
# The start-odoo plugin's doctor does the checks, so this script and /start-odoo doctor agree.
doctor="$script_dir/plugins/start-odoo-plugin/scripts/odoo_versions.py"
if [[ ! -f "$doctor" ]]; then
  doctor=$(find "$HOME/.claude/plugins" -path '*start-odoo-plugin/scripts/odoo_versions.py' 2>/dev/null | head -1)
fi
if [[ -z "$doctor" || ! -f "$doctor" ]]; then
  warn "Couldn't find the start-odoo doctor. After /reload-plugins, run /start-odoo doctor in Claude Code."
  odoo_fail=0
else
  python3 -I "$doctor" --workspace "$WORKSPACE" doctor | python3 -c '
import json, sys
result = json.load(sys.stdin)
icons = {"ok": "\033[32m✔\033[0m", "warn": "\033[33m!\033[0m", "fail": "\033[31m✘\033[0m"}
for check in result["checks"]:
    print("  " + icons[check["status"]] + " " + check["detail"])
fixes = {}
for check in result["checks"]:
    if check["fix"] and check["status"] != "ok":
        fixes.setdefault(check["who"], [])
        if check["fix"] not in fixes[check["who"]]:
            fixes[check["who"]].append(check["fix"])
if fixes:
    print("\n\033[1mTo fix what is missing\033[0m")
if fixes.get("user"):
    print("  Run these yourself in a normal terminal window. They need sudo or your GitHub access,")
    print("  and Claude Code cannot show a password prompt:\n")
    print("\n".join(f"    {fix}" for fix in fixes["user"]))
    print()
if fixes.get("claude") or fixes.get("ask"):
    print("  Then run /start-odoo doctor in Claude Code. Claude runs these for you:\n")
    print("\n".join(f"    {fix}" for fix in fixes.get("claude", []) + fixes.get("ask", [])))
    print()
if any("apt-get install" in fix for fix in fixes.get("user", [])):
    print("  Install the system packages first, or the Python install fails building python-ldap.")
if fixes:
    print("  Rerun ./bootstrap.sh --check to confirm.")
sys.exit(0 if result["ok"] else 2)
'
  odoo_fail=$?
fi
(( odoo_fail )) && exit 2

if (( plugin_fail )); then
  step "Some plugins are missing. Rerun ./bootstrap.sh (without --check) to install them."
  exit 3
fi
step "All set. Run /reload-plugins, then try /start-odoo."
