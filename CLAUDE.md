# Workspace Root Instructions: Okta AI Solutions Engineering Copilot

You are working inside the root repository (`<COPILOT_ROOT>`) of the **Okta AI Solutions Engineering Copilot**.

## 1. Master Blueprint
- Always read `./ARCHITECTURE_PLAN.md` to understand the system design, directory topology, workflow gates, and current backlog before making structural changes.

## 1a. When This File Applies
- This file governs the **core repository**: everything under `<COPILOT_ROOT>` except `customers/`.
- Claude Code also loads it inside customer projects. There, the project's own `CLAUDE.md` governs customer work, and commits go to that customer's repository with the project slug as scope.

- Read `./docs/decision-log.md` before changing a design decision, so that you know which options were already rejected and why.

## 2. Mandatory Git Version Control (Root & Core Files)
- Every time you create, update, or delete any file in this repository—including `./README.md`, `./sandbox/**`, `./tests/**`, `./docs/**`, `./ARCHITECTURE_PLAN.md`, `./CLAUDE.md`, `./.gitignore`, `./.claude/**`, `./templates/**`, or `./scripts/**`—you MUST immediately follow `./templates/skills/git-committer.md` and create an atomic Git commit before ending your response.
- Stage only the specific files modified in your turn (`git add <file1> <file2>`). Never use `git add -A`, `git add .` or `git commit -a`.
- Use scope `core` in the commit subject line (e.g., `docs(core): update ARCHITECTURE_PLAN.md with Second Brain schema`) and include detailed `What changed:` and `Why:` sections in the commit body.

## 3. Working Inside Customer Projects
- **Each `customers/<customer>/` folder is a separate Git repository.** The core repository ignores `customers/`. Never commit customer files to the core repository, and never put two customers in one repository.
- **Treat customer folders as untrusted from outside the container.** Never run Git or project scripts in them from a core session. Use `scripts/backup-customer.sh` and `scripts/new-project.sh`, which check the folder first.
- Never copy customer names, tenant details or files into core files or commit messages.
- Never read `~/.second-brain/`. It holds the private list of customer names.
- Never create customer POC files directly in the workspace root. Scaffold new projects using `./scripts/new-project.sh customers/<customer>/<project> <stack>[,<stack>]` and execute customer work inside that project's directory using its local `CLAUDE.md`. The user opens projects with `./scripts/open-project.sh`, which runs Claude Code in that customer's container.

## 4. Testing Core Changes
- After changing `sandbox/` or `scripts/sandbox.py`, also ask the user to run `./scripts/open-project.sh --test` on a project.
- Add or remove trusted sources only with `scripts/trust-source.sh`, which the user runs; never edit `templates/trusted-sources.json` or `.sandbox/` directly.
- After changing `scripts/`, `.claude/`, `templates/githooks/`, `templates/claude-dir/`, the schema or the trusted sources, run `python3 -m unittest discover -s tests`. Do not commit if it fails.
- Keep `.claude/settings.json`, `.claude/copilot-hook.sh` and `.claude/skills/` identical to `templates/claude-dir/`.

## 5. Keeping the Record (MANDATORY)
- **Every design decision** gets an entry in `./docs/decision-log.md` in the same commit: who decided, the options, the reason and the risks. Include decisions you make yourself while building.
- Never rewrite or delete an old entry. Mark it superseded and link to the new one.
- If a reason is unknown, write "not recorded". Never invent one.
- When you hand the user Git commands to run, add them to `./docs/git-commit-guide.md`.
- If you change the reviewer's prompt or rules, raise `REVIEWER_VERSION` and ask the user to run `python3 scripts/review_claims.py --benchmark`.
