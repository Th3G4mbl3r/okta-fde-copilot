#!/usr/bin/env bash
# Finds <COPILOT_ROOT> and runs the shared hook. Fails closed (exit 2 blocks).
dir="${OKTA_COPILOT_ROOT:-}"
if [[ -z "$dir" ]]; then
  dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
  while [[ "$dir" != "/" && ! -f "$dir/.copilot-root" ]]; do dir="$(dirname "$dir")"; done
fi
hook="$dir/.claude/hooks/copilot_hooks.py"
if [[ ! -f "$hook" ]]; then
  echo "Copilot guardrails not found. Keep this repository under <COPILOT_ROOT>/customers/ or set OKTA_COPILOT_ROOT." >&2
  exit 2
fi
command -v python3 >/dev/null || { echo "Copilot guardrails need python3." >&2; exit 2; }
exec python3 "$hook" "$@"
