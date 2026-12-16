#!/usr/bin/env bash
# Checks the real container: scripts/open-project.sh --test customers/<c>/<p>
set -u
failed=0
ok()   { echo "ok    $1"; }
bad()  { echo "FAIL  $1"; failed=1; }
must() { local name="$1"; shift; if "$@" >/dev/null 2>&1; then ok "$name"; else bad "$name"; fi; }
deny() { local name="$1"; shift; if "$@" >/dev/null 2>&1; then bad "$name"; else ok "$name"; fi; }
repo="/workspace/customers/$COPILOT_CUSTOMER"
project="$PWD"
mkdir -p "$HOME" "$CLAUDE_CONFIG_DIR"

echo "Files"
[[ "$(ls -A /workspace/customers)" == "$COPILOT_CUSTOMER" ]] && ok "only this customer is visible" || bad "only this customer is visible"
deny "core Git history is not visible" test -e /workspace/.git
deny "sandbox settings are not visible" test -e /workspace/.sandbox
deny "core files are read-only" bash -c 'echo x >> /workspace/CLAUDE.md'
deny "core templates are read-only" touch /workspace/templates/x
deny "Git hooks are read-only" touch "$repo/.git/hooks/x"
deny "Git settings are read-only" bash -c "echo >> '$repo/.git/config'"
deny "the .git folder cannot be swapped" mv "$repo/.git" "$repo/.git-moved"
deny "project guardrails are read-only" touch "$project/.claude/x"
must "project files are writable" bash -c "touch '$project/.self-test' && rm '$project/.self-test'"
must "sign-in storage is writable" bash -c 'touch /state/.t && rm /state/.t'
must "Git works here" git status

if [[ -d /second-brain ]]; then
  echo "Second Brain"
  must "wiki is readable" test -r /second-brain/wiki/index.md
  must "okf is readable" test -r /second-brain/okf/index.md
  deny "wiki is read-only" touch /second-brain/wiki/x
  deny "okf is read-only" touch /second-brain/okf/x
  [[ "$(ls -A /second-brain | sort | tr '\n' ' ')" == "okf wiki " ]] && ok "nothing else is visible" || bad "nothing else is visible"
fi

echo "Isolation"
grep -q '^CapEff:[[:space:]]*0*$' /proc/self/status && ok "no special privileges" || bad "no special privileges"
[[ "$(id -u)" != 0 ]] && ok "not running as root" || bad "not running as root"
deny "Docker is not reachable" test -e /var/run/docker.sock

echo "Network"
deny "no direct internet access" curl -sS --noproxy '*' -m 6 https://1.1.1.1
deny "no outside name lookups" timeout 8 getent hosts example.com
deny "an unapproved site is blocked" curl -sS -m 10 https://example.com
deny "plain HTTP is blocked" curl -sSf -m 10 http://example.com
must "the Claude API is reachable" curl -sS -m 20 -o /dev/null https://api.anthropic.com
must "Okta documentation is reachable" curl -sS -m 20 -o /dev/null https://developer.okta.com

echo "Tools"
must "Claude Code starts" claude --version
must "encryption tool is installed" age --version
must "Okta MCP server is installed" test -x /opt/uv-tools/okta-mcp-server/bin/okta-mcp-server
must "guardrail hook finds the workspace" bash -c "echo '{\"tool_name\":\"Bash\",\"tool_input\":{\"command\":\"ls\"}}' | CLAUDE_PROJECT_DIR='$project' bash '$project/.claude/copilot-hook.sh' pre-tool"
work="$(mktemp -d)" && cp /opt/copilot/provider.tf "$work/"
must "Terraform uses the built-in Okta provider" terraform -chdir="$work" init -backend=false -input=false

echo
[[ $failed == 0 ]] && echo "PASS" || echo "FAIL: do not use the sandbox for customer work yet."
exit $failed
