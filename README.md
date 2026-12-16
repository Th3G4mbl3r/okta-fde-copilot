# Okta AI Solutions Engineering Copilot

A workspace for running Okta-for-AI-agents customer POCs with Claude Code. The full design is in `ARCHITECTURE_PLAN.md`.

## Set up (macOS)

You need Git, Python 3.9 or later, and Claude Code. The Okta MCP server also needs [`uv`](https://docs.astral.sh/uv/).

1. Extract the archive, open a terminal in that folder, and run:

   ```bash
   bash scripts/setup.sh
   python3 -m unittest discover -s tests
   ```

   Setup creates the Git repository if needed and installs the commit hooks. It does not commit.

2. Check that the default source links work from your network:

   ```bash
   python3 scripts/verify_citations.py --links templates/standards-catalog.json
   ```

3. Commit the workspace:

   ```bash
   git add -- .copilot-root .gitignore .claude ARCHITECTURE_PLAN.md CLAUDE.md README.md docs scripts templates tests
   git diff --cached --stat
   git commit -F - <<'EOF'
   chore(core): initialize Okta AI SE Copilot workspace

   What changed:
   - Added the core workspace: rules, templates, skills, scripts, hooks and tests

   Why:
   - Establish the baseline for customer POC work
   EOF
   ```

   This first commit is the one case where staging whole folders is fine.

## Start a customer project

```bash
./scripts/new-project.sh customers/acme/agent-gateway terraform
cd customers/acme/agent-gateway
claude
```

- `customers/acme/` becomes its own Git repository. Later Acme projects go in the same one.
- Use a comma for several stacks: `terraform,ui-runbook`.
- **Start Claude Code in the project folder.** It reads hooks only from the folder where it starts.
- Run `/hooks` in Claude Code to confirm the guardrails loaded.

### Back up a customer repository

No remote is added for you. Create a **private** repository for that customer, then:

```bash
git -C customers/acme remote add origin <private-repository-url>
git -C customers/acme push -u origin main
```

The core repository ignores `customers/`, so pushing it does not back up customer work.

After cloning a customer repository onto another machine, put it under `customers/` and install its Git hooks, because Git does not clone them:

```bash
cp templates/githooks/* customers/acme/.git/hooks/
git -C customers/acme config core.hooksPath .git/hooks
```

## Connect Okta MCP (optional)

- **Claude Code:** copy `templates/mcp/claude_code_mcp.example.json` to `.mcp.json` in the project folder and fill in that customer's org. Git ignores this file.
- **Claude Desktop:** use `templates/mcp/claude_desktop_config.example.json`. Give it one customer's folder, not all of `customers/`.

Both examples request read-only scopes and pin the server version.

## Check citations

```bash
python3 <COPILOT_ROOT>/scripts/verify_citations.py handoff-guide.md references.json
python3 <COPILOT_ROOT>/scripts/verify_citations.py --review handoff-guide.md references.json
```

The first command checks links, sources and missing citations. The second lists each claim beside its recorded fact so that you can judge whether the source supports it. The script cannot make that judgement.
