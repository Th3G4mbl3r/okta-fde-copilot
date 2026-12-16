#!/usr/bin/env bash
# Prepare the core workspace. Safe to run again. It does not commit anything.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$ROOT"

command -v git >/dev/null || { echo "Error: git is required." >&2; exit 1; }
python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null \
  || { echo "Error: python3 3.9 or later is required." >&2; exit 1; }

chmod +x sandbox/*.sh scripts/*.sh scripts/*.py .claude/copilot-hook.sh templates/claude-dir/copilot-hook.sh templates/githooks/*
if [[ ! -e .git ]]; then
  git init -q
  git symbolic-ref HEAD refs/heads/main
  echo "Initialised the core Git repository."
fi

current="$(git config --local core.hooksPath || true)"
if [[ -n "$current" && "$current" != ".git/hooks" ]]; then
  echo "Error: this repository already uses core.hooksPath=$current. Add the copilot hooks there yourself." >&2
  exit 1
fi
hooks=".git/hooks"
mkdir -p "$hooks"
for name in pre-commit commit-msg; do
  if [[ -e "$hooks/$name" ]] && ! cmp -s "templates/githooks/$name" "$hooks/$name"; then
    echo "Error: $hooks/$name already exists and is different. Merge it yourself." >&2
    exit 1
  fi
  cp "templates/githooks/$name" "$hooks/$name"
  chmod +x "$hooks/$name"
done
git config core.hooksPath .git/hooks

if [[ -n "$(git ls-files customers)" ]]; then
  echo "Warning: the core repository still tracks files under customers/. Move them to customer repositories." >&2
fi
echo "Setup complete. Run: python3 -m unittest discover -s tests"
