# Okta AI Solutions Engineering Copilot

A workspace for running Okta-for-AI-agents customer POCs with Claude Code. The full design is in `ARCHITECTURE_PLAN.md`.

## Set up (macOS)

You need Git, Python 3.9 or later, Claude Code, and Docker Desktop with Docker Engine 28 or later.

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

3. Commit the workspace. If you are upgrading from an earlier version, follow `docs/git-commit-guide.md` instead:

   ```bash
   git add -- .copilot-root .gitignore .claude ARCHITECTURE_PLAN.md CLAUDE.md README.md docs sandbox scripts templates tests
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
./scripts/open-project.sh --test customers/acme/agent-gateway
./scripts/open-project.sh customers/acme/agent-gateway
```

1. The first command creates the project. `customers/acme/` is its own Git repository, shared by later Acme projects.
2. The second builds the container and checks that its limits work. **Do not use it for customer work unless it says PASS.** Run it again after Docker or workspace updates.
3. The third opens Claude Code in that customer's container. The first time, it asks for the Okta org and client ID, then you sign in to Claude and Okta using links.

Files, sign-ins and history are kept when you exit. The container itself is removed.

| To do this | Add |
| :--- | :--- |
| Continue the last conversation | `-- --continue` at the end |
| Open a shell in the container | `--shell` |
| Install Python or Node packages this session | `--allow-packages` |
| Reach one more site this session | `--allow-host api.example.com` |
| Change the Okta org or client ID | `--configure` |
| See the Docker command without running it | `--dry-run` |

### Rules that keep the sandbox useful

- **Do not start `claude` directly in a customer folder.** That bypasses the container.
- **Do not run Git or project scripts in a customer folder from your Mac.** The container can write there, so a planted setting or script would run with your access. Use `--shell` for Git, and `backup-customer.sh` to push.
- **Approved sites are not risk-free.** Claude can still send what it reads to any approved site, including in web searches.

### Back up a customer

```bash
./scripts/backup-customer.sh customers/acme <private-repository-address>
```

Give the address once. Later, leave it out. The script checks the folder for tampering, copies the commits to `.sandbox/backups/`, scans them for secrets, and pushes from there.

The core repository ignores `customers/`, so pushing it does not back up customer work.

### Restore a customer on another Mac

```bash
git clone <private-repository-address> customers/acme
cp templates/githooks/* customers/acme/.git/hooks/
git -C customers/acme config core.hooksPath .git/hooks
```

### Remove a customer's sign-ins and Claude history

```bash
docker volume rm okta-copilot-acme-state
```

### Free disk space after updates

Each update builds a new shared image. List them with `docker image ls okta-copilot`, then remove old ones with `docker image rm okta-copilot:<tag>`.

## Connect Okta MCP

- **In the container:** enter the client ID when asked. Claude gets read-only scopes. To change them, edit `okta_scopes` in `.sandbox/<customer>.json` on your Mac. Claude cannot see or change that file.
- **In Claude Desktop:** this runs outside the container. Use `templates/mcp/claude_desktop_config.example.json` and give it one customer's folder.

## Check citations and claims

```bash
python3 <COPILOT_ROOT>/scripts/review_claims.py handoff-guide.md references.json
```

This checks links, sources and missing citations. Then a separate agent judges whether each cited page supports its claim, using `claude -p` and your Claude plan. Results are saved in `claim-review.json`.

- **Before relying on it,** run `python3 scripts/review_claims.py --benchmark`. It scores the reviewer on 20 claims with known answers.
- **To accept a claim the reviewer could not confirm,** run the command with `--accept <claim-id>` in your own terminal.
- **It can be wrong.** Skim the results before a guide goes to a customer.

You need Claude Code 2.1.259 or later. For the citation checks alone, use `verify_citations.py`.

## More documents

- `docs/decision-log.md`: why decisions were made, and what else was considered
- `docs/git-commit-guide.md`: every setup and Git command, in order
