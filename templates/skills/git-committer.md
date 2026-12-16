# Skill: Atomic Git Commit & Audit Trail Enforcer

## When to Use
Invoke immediately after creating, modifying, or deleting any file in `<COPILOT_ROOT>` (including `README.md`, `tests/`, `docs/`, `ARCHITECTURE_PLAN.md`, `CLAUDE.md`, `.claude/`, `templates/`, `scripts/`, or any project file under `discovery.md`, `references.json`, `adr.md`, `poc/`, or `handoff-guide.md`).

## Which Repository
- Core files go in the `<COPILOT_ROOT>` repository. Customer files go in that customer's own repository at `customers/<customer>/`.
- Run `git rev-parse --show-toplevel` first and check that it is the right one. Never make one commit for two customers.

## Pre-Commit Safety Check
1. Run `git status`, stage the specific files, then read `git diff --cached`. Plain `git diff` does not show new files, so review after staging.
2. **Secret Scan:** Verify zero real Okta org URLs (unless anonymized/demo), API tokens (`00...`), client secrets, or private keys appear in staged files. If found, abort commit, move secrets to `.env` / `terraform.tfvars`, and replace with placeholders.
3. The `pre-commit` hook repeats the secret scan and `commit-msg` checks the format. Never skip them with `--no-verify`. They catch known patterns, not every secret.

## Commit Message Format (MANDATORY)
Every commit MUST include both a concise **descriptive title** (`<= 72 chars`) and a **detailed body** explaining **What Changed** and **Why**:

```text
<type>(<scope>): <concise descriptive title>

What changed:
- <Exact file and component created, modified, or deleted>
- <Additional file or configuration change>

Why:
- <Architectural rationale, gate completion, customer requirement update, or bug fix reason>
- <Reference ID from references.json if driven by Okta docs/specs>
```

### Allowed `<type>` Prefixes
- `feat`: New POC artifact, skill, script, or architecture milestone
- `docs`: Updates to `ARCHITECTURE_PLAN.md`, `discovery.md`, `adr.md`, `handoff-guide.md`, or skills
- `fix`: Bug fix, broken citation fix, or configuration correction
- `chore`: Workspace scaffolding, `.gitignore`, or dependency updates
- `refactor`: Restructuring code or templates without changing behavior

### `<scope>` Convention
- Use `core` for `README.md`, `tests/`, `docs/`, `ARCHITECTURE_PLAN.md`, `CLAUDE.md`, `.claude/`, `templates/`, or `scripts/`
- Use `<project-slug>` (from `./discovery.md`) for customer project commits (e.g., `feat(acme-xaa): implement ID-JAG token exchange poc`)

## Execution Command
Stage and review first:
```bash
git add -- <specific-files>
git diff --cached
```
Then commit. Naming the files again keeps anything else the user had staged out of the commit:
```bash
git commit -F - -- <specific-files> <<'EOF'
<type>(<scope>): <concise descriptive title>

What changed:
- ...

Why:
- ...
EOF
```
