#!/usr/bin/env bash
# Runs inside the container. Signs in to Okta if needed, then starts Claude Code.
set -euo pipefail
mkdir -p "$HOME" "$CLAUDE_CONFIG_DIR"
args=()
if [[ -f /run/copilot/mcp.json ]]; then
  args+=(--mcp-config /run/copilot/mcp.json)
  if grep -q '"okta-mcp-server"' /run/copilot/mcp.json; then
    /opt/uv-tools/okta-mcp-server/bin/python /opt/copilot/okta_login.py /run/copilot/mcp.json \
      || echo "Okta sign-in did not finish. Okta MCP tools will not work in this session." >&2
  fi
fi
# Lets Claude read the notes without asking each time. They are mounted read-only.
if [[ -d /second-brain/wiki ]]; then args+=(--add-dir /second-brain); fi
# --mcp-config and --add-dir take several values, so another option must follow it.
args+=(--strict-mcp-config)
if [[ "${COPILOT_SHELL:-}" == 1 ]]; then exec bash; fi
exec claude "${args[@]}" "$@"
