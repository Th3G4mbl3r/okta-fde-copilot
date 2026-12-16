#!/usr/bin/env bash
# Create a POC project inside the customer's own Git repository.
# Works with macOS Bash 3.2. Needs git and python3 (3.9+).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"

usage() {
  cat <<'EOF'
Usage: scripts/new-project.sh customers/<customer>/<project> <stack>[,<stack>...]

Stacks: terraform, sdk-python, sdk-node, admin-api, okta-mcp, ui-runbook

Examples:
  scripts/new-project.sh customers/acme/agent-gateway terraform
  scripts/new-project.sh customers/acme/2026/xaa terraform,ui-runbook
  scripts/new-project.sh customers/sandbox/mcp-test okta-mcp

Each customers/<customer>/ folder is a separate Git repository. It is created
the first time you add a project for that customer.
EOF
}
fail() { echo "Error: $*" >&2; exit 1; }

[[ $# -eq 2 ]] || { usage >&2; exit 1; }
PROJECT_PATH="${1%/}"
STACKS="$(printf '%s' "$2" | tr '+' ',' | tr -d ' ')"

# Lowercase slugs only. This also rules out '..', absolute paths and spaces.
SLUG='[a-z0-9][a-z0-9_-]*'
[[ "$PROJECT_PATH" =~ ^customers/${SLUG}(/${SLUG})+$ ]] \
  || fail "path must be customers/<customer>/<project>, using lowercase letters, digits, '-' or '_'."

REST="${PROJECT_PATH#customers/}"
CUSTOMER="${REST%%/*}"
PROJECT_REL="${REST#*/}"
PROJECT="$(basename "$PROJECT_REL")"
[[ ${#CUSTOMER} -le 40 && ${#PROJECT} -le 40 ]] || fail "customer and project names are limited to 40 characters."

OLD_IFS="$IFS"; IFS=','
SEEN=','
for stack in $STACKS; do
  case "$stack" in
    terraform|sdk-python|sdk-node|admin-api|okta-mcp|ui-runbook) ;;
    *) fail "unknown stack '$stack'." ;;
  esac
  case "$SEEN" in *",$stack,"*) fail "stack '$stack' is listed twice." ;; esac
  SEEN="$SEEN$stack,"
done
IFS="$OLD_IFS"
[[ "$SEEN" != ',' ]] || fail "choose at least one stack."

command -v python3 >/dev/null || fail "python3 is required."
git var GIT_COMMITTER_IDENT >/dev/null 2>&1 || fail "set your Git user.name and user.email first."

REPO="$ROOT/customers/$CUSTOMER"
TARGET="$REPO/$PROJECT_REL"
[[ ! -L "$ROOT/customers" && ! -L "$REPO" ]] || fail "customer folders cannot be symbolic links."
[[ ! -e "$TARGET" ]] || fail "project already exists: $TARGET"
if [[ -e "$REPO" && ! -e "$REPO/.git" ]]; then
  fail "$REPO exists but is not its own Git repository. Move it aside or initialise it first."
fi

# A container may have changed an existing repository. Check before using Git.
if [[ -e "$REPO" ]]; then
  python3 "$ROOT/scripts/sandbox.py" check "customers/$CUSTOMER" || exit 1
fi

# Do not nest a project inside another project.
parent="$(dirname "$TARGET")"
while [[ "$parent" != "$REPO" && "$parent" != "/" ]]; do
  [[ ! -e "$parent/discovery.md" ]] || fail "$parent is already a project."
  [[ ! -L "$parent" ]] || fail "$parent is a symbolic link."
  parent="$(dirname "$parent")"
done

# Remove only what this run created if any later step fails.
NEW_REPO=0
DONE=0
FIRST_NEW="$TARGET"
while [[ "$(dirname "$FIRST_NEW")" != "$REPO" && ! -e "$(dirname "$FIRST_NEW")" ]]; do
  FIRST_NEW="$(dirname "$FIRST_NEW")"
done
cleanup() {
  [[ $DONE -eq 1 ]] && return
  if [[ $NEW_REPO -eq 1 ]]; then
    rm -rf "$REPO"
  else
    git -C "$REPO" rm -r -q --cached --ignore-unmatch -- "$PROJECT_REL" >/dev/null 2>&1 || true
    rm -rf "$FIRST_NEW"
  fi
  echo "Nothing was created." >&2
}
trap cleanup EXIT

if [[ ! -e "$REPO" ]]; then
  NEW_REPO=1
  mkdir -p "$REPO"
  git -C "$REPO" init -q
  git -C "$REPO" symbolic-ref HEAD refs/heads/main
  mkdir -p "$REPO/.git/hooks"
  cp "$ROOT/templates/githooks/pre-commit" "$ROOT/templates/githooks/commit-msg" "$REPO/.git/hooks/"
  chmod +x "$REPO/.git/hooks/pre-commit" "$REPO/.git/hooks/commit-msg"
  # A local value stops a global core.hooksPath from bypassing these hooks.
  git -C "$REPO" config core.hooksPath .git/hooks
  cp "$ROOT/templates/customer.gitignore" "$REPO/.gitignore"
  cp -R "$ROOT/templates/claude-dir" "$REPO/.claude"
  git -C "$REPO" add -- .gitignore .claude
  git -C "$REPO" commit -q -F - -- .gitignore .claude <<EOF
chore($CUSTOMER): create customer repository

What changed:
- Added .gitignore and .claude/ guardrails for $CUSTOMER

Why:
- Keep this customer's files and history separate from every other customer
EOF
fi

mkdir -p "$TARGET/poc"
cp "$ROOT/templates/CLAUDE.md" "$TARGET/CLAUDE.md"
cp "$ROOT/templates/standards-catalog.json" "$TARGET/references.json"
# Claude Code reads settings.json from the folder where the session starts.
mkdir -p "$TARGET/.claude"
cp "$ROOT/templates/claude-dir/settings.json" "$ROOT/templates/claude-dir/copilot-hook.sh" "$TARGET/.claude/"
touch "$TARGET/poc/.gitkeep"

python3 - "$ROOT/templates" "$TARGET" "$CUSTOMER" "$PROJECT" "$STACKS" <<'EOF'
import sys
from datetime import date
from pathlib import Path

templates, target, customer, project, stacks = sys.argv[1:]
values = {
    "{{CUSTOMER}}": customer,
    "{{PROJECT}}": project,
    "{{DATE}}": date.today().isoformat(),
    "{{STACKS}}": "[" + ", ".join(s for s in stacks.split(",") if s) + "]",
}
for name in ("discovery.md", "adr.md"):
    text = (Path(templates) / name).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace(key, value)
    (Path(target) / name).write_text(text, encoding="utf-8")
EOF

git -C "$REPO" add -- "$PROJECT_REL"
# The path limit leaves anything else you had staged out of this commit.
git -C "$REPO" commit -q -F - -- "$PROJECT_REL" <<EOF
chore($PROJECT): scaffold POC workspace

What changed:
- Created $PROJECT_REL/ with project rules, discovery form, draft ADR and poc/
- Added references.json with the default standards catalog
- Set provisioning stack: $STACKS

Why:
- Start discovery and POC work for $CUSTOMER
EOF
DONE=1

echo "Created project:  $TARGET"
echo "Customer repo:    $REPO"
echo "Stack:            $STACKS"
if [[ "$SEEN" == ",okta-mcp," ]]; then
  cat >&2 <<'EOF'

Warning: okta-mcp is the only stack. Okta's MCP server has no tools for
authorization servers, so it cannot inspect or configure their scopes, claims
or access policies. For a token-flow POC, also add terraform, sdk-python,
sdk-node, admin-api or ui-runbook to provisioning_stack in discovery.md.
EOF
fi
echo "Next:             scripts/open-project.sh $PROJECT_PATH"
