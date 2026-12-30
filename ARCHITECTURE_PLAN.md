# Okta AI Solutions Engineering Copilot — System Architecture Plan

> **For AI Assistants & Humans:** This document is the single source of truth for the Okta AI Solutions Engineering Copilot workspace. Any AI model reading this file must strictly obey all architectural decisions, directory conventions, citation rules, and mandatory Git commit workflows defined below—including when modifying this file itself.

**Version 2, 2026-12-15.** Replaced decisions stay in section 2, marked SUPERSEDED. Section 7 lists what changed.

---

## 1. System Purpose & Domain Scope
This workspace provides a structured, citation-enforced, Git-audited engineering workflow for an Enterprise Solutions Engineer / Technical Support Specialist advising customers on **Okta Identity and Access Management (IAM) for AI Agents and AI Systems**.

### Covered Okta AI & Identity Standards
- Cross App Access (XAA)
- Identity Assertion Authorization Grant (ID-JAG) token exchange
- Client ID Metadata Documents (CIMD)
- Okta Agent Gateway
- SPIFFE JWT-SVID workload identity
- Model Context Protocol (MCP) authorization and token validation
- Okta OAuth 2.0 / OIDC custom authorization servers, policies, scopes, and claims

### Core Capabilities
1. **Customer Discovery:** Scope customer requirements, tenant topology, and environmental constraints.
2. **Dynamic POC/POV Generation:** Build runnable Proof-of-Concept implementations across varying provisioning stacks (`terraform`, `sdk-python`, `sdk-node`, `admin-api`, `okta-mcp`, `ui-runbook`, or hybrid combinations).
3. **Citation-Enforced Documentation:** Produce customer-facing implementation guides (`handoff-guide.md`) and Architecture Decision Records (`adr.md`) where every claim maps to a live (`HTTP 200`) page from a trusted primary source (`templates/trusted-sources.json`).
4. **Full Git Audit Trail:** Commit every creation, update, or deletion in the repository that owns the file—from `ARCHITECTURE_PLAN.md` and `templates/` down to individual customer POC files—with a descriptive title and detailed **What changed / Why** commit body.
5. **Second Brain Integration:** Customer sessions read the Second Brain's `wiki/` and `okf/`. The Second Brain reads POCs through an anonymising tool and turns them into general lessons that the user approves.

---

## 2. Core Architectural Decisions & Rationale

1. **Ready-Made Harness Over Custom Harness:**
   - **Decision:** Do not build a custom agent orchestration harness. Use **Claude Code CLI** (execution engine, file generation, bash/verification hooks) paired with **Claude Desktop** (customer discovery, research, architectural planning) sharing a local filesystem and MCP server configuration.
   - **Rationale:** Native MCP harnesses handle planning loops, context compaction, and local file operations, while Okta's AI security primitives (Okta Agent Gateway, XAA, CIMD, ID-JAG) enforce token isolation and authorization externally via standard OAuth/MCP protocols.
2. **Strict IDE Separation:**
   - **Decision:** All AI orchestration occurs exclusively in Claude Code CLI and Claude Desktop. VS Code and JetBrains IDEs are strictly reserved for manual code authoring and human review.
3. **Path-Agnostic Workspace & Flexible Project Hierarchy:**
   - **Decision:** Never hardcode the root directory path (e.g., `~/okta-copilot`) or a rigid `<customer-slug>/<project-slug>` depth.
   - **Rationale:** The root directory name and project nesting hierarchy remain intentionally flexible. All scripts and AI instructions resolve `<COPILOT_ROOT>` dynamically via `$OKTA_COPILOT_ROOT` or by walking up parent directories to locate the `.copilot-root` marker file.
4. **Context Efficiency via Modular On-Demand Skills:**
   - **Decision:** Store provisioning and documentation instructions as modular Markdown skill files under `templates/skills/` (`stack-router.md`, `okta-terraform.md`, `okta-sdk-api.md`, `okta-mcp-ops.md`, `okta-ui-runbook.md`, `cited-doc-writer.md`, `git-committer.md`) rather than a single monolithic prompt.
   - **Rationale:** `stack-router.md` inspects `./discovery.md` and loads only the skill matching `provisioning_stack`, preventing Terraform HCL syntax from bleeding into Python SDK or UI runbook projects.
5. **Deterministic Citation Verification:**
   - **Decision:** Enforce a "Docs-First" rule backed by a per-project `references.json` registry (validated against `templates/references.schema.json`) and a standalone Python verifier (`scripts/verify_citations.py`).
   - **Rationale:** Guarantees that every architectural decision in `adr.md` and every step in `handoff-guide.md` links to a registered, reachable (`HTTP 200`) official `developer.okta.com`, `help.okta.com`, `okta.com`, or IETF RFC URL.
   - **SUPERSEDED IN PART by decision 8:** the source list is wider, and reachability is no longer treated as proof that a page supports a claim.
6. **Mandatory Git Integration Across All Layers (Including Self-Updates):**
   - **SUPERSEDED IN PART by decision 9:** there is no longer one repository for everything. The rule to commit every change still applies.
   - **Original decision:** The entire `<COPILOT_ROOT>` directory is a single Git repository. Every change—whether to `ARCHITECTURE_PLAN.md`, `CLAUDE.md`, `.claude/`, `templates/`, `scripts/`, or any customer project artifact (`discovery.md`, `references.json`, `adr.md`, `poc/*`, `handoff-guide.md`)—must be committed immediately upon completion with a structured commit message detailing **What changed** and **Why**.
   - **Rationale:** Provides a complete, reproducible chronological audit trail of architectural evolution, customer requirement pivots, and POC iterations across machines and AI sessions.
7. **Separation of Concerns (Customer Workspace vs. Second Brain):**
   - **Decision:** Keep customer project workspaces isolated under `<COPILOT_ROOT>` while exporting sanitized, client-anonymized knowledge notes into the external Second Brain via `templates/commands/capture-lesson.md`.
   - **SUPERSEDED IN PART by decision 14:** the separation still applies, but projects no longer export notes. The Second Brain reads them.
8. **Trusted Primary Sources for Every In-Scope Standard (2026-12-15):**
   - **Decision:** `templates/trusted-sources.json` lists the allowed hosts: Okta, RFC Editor, IETF Datatracker, IETF OAuth working group repositories, OpenID Foundation, MCP, SPIFFE, IANA, OASIS SAML and the Okta Terraform provider. Every new project starts with `templates/standards-catalog.json` as its `references.json`.
   - **Rationale:** The original list excluded SPIFFE and MCP. It also excluded ID-JAG and CIMD, which are IETF Internet-Drafts and not RFCs.
   - **Repositories:** Official repositories are supporting evidence for behaviour, not requirements. Their links are pinned to a commit or version tag.
   - **Safeguards:** Drafts must be called drafts where they are cited. `title-only` entries cannot be cited until someone reads the source. A separate agent compares claims with sources (decision 11). **Superseded:** the manual `--review` step.
9. **One Git Repository Per Customer (2026-12-15):**
   - **Decision:** `<COPILOT_ROOT>` is the core repository and ignores `customers/`. Each `customers/<customer>/` folder is an independent repository that can hold several projects. `new-project.sh` creates it. No remote is added automatically.
   - **Rationale:** Sharing, archiving or deleting one customer's work must not expose or affect another's history.
   - **Consequence:** Project nesting is flexible only below `customers/<customer>/`. This narrows decision 3.
10. **Guardrails Installed Where Sessions Start (2026-12-15):**
    - **Decision:** The core root, each customer repository and each project get `.claude/settings.json` and a small launcher. The launcher runs the one shared `copilot_hooks.py`. Each repository also gets Git `pre-commit` and `commit-msg` hooks.
    - **Rationale:** Claude Code reads the shared `.claude/settings.json` from the session's starting folder ([documentation](https://code.claude.com/docs/en/settings)). Root-only hooks would never have run inside a project. Git hooks also cover commits made by people.
    - **Limit:** These are guardrails, not a sandbox. Shell commands can be written in ways pattern matching cannot detect.
11. **A Separate Agent Reviews Claim Support (2026-12-15):**
    - **Decision:** At Gates 2 and 5, `scripts/review_claims.py` gives each cited page and its claims to a fresh `claude -p` process with no tools. Unsupported claims block the gate. Uncertain ones go to a person.
    - **Rationale:** A reachable page is not proof of support, and the agent that wrote a claim should not be the one to check it.
    - **Safeguards:** Quotes must appear on the page. Only a person can accept an exception. Results are committed in `claim-review.json`.
    - **Limit:** The reviewer can be wrong. Score it with `--benchmark` before relying on it.
12. **One Container Per Customer (2026-12-15):**
    - **Decision:** `scripts/open-project.sh` runs Claude Code in a disposable Docker container. Only that customer's folder is writable. Core files, Git settings, Git hooks and `.claude/` are read-only. Other customers, the core Git history and `.sandbox/` are not mounted.
    - **Network:** The container has no route out except a small proxy that allows exact host names on port 443: Claude, the citation sources and that customer's Okta org.
    - **State:** Claude and Okta sign-ins are kept in one Docker volume per customer. Okta settings stay in `.sandbox/` on the host.
    - **Git:** The host never runs ordinary Git commands in a customer folder without checking it first. `scripts/backup-customer.sh` copies commits to a private store, scans them and pushes from there.
    - **Limits:** Data can still leave through an approved site or a web search. Claude can read its own sign-in tokens. The proxy sees host names, not content.
    - **Rationale:** Options, costs and rejected designs are in `docs/decision-log.md`, D11 to D13.
13. **Sharing by Taking Turns, and Encrypted Moves (2026-12-16):**
    - **Decision:** Colleagues share a customer through its private repository, one person at a time. `sync-customer.sh` accepts only new commits on top of existing ones. If both sides changed, `--combine` keeps local work on a `saved/...` branch, which is merged inside the container.
    - **Moving:** `move-check.sh` reports what would be left behind. `restore-customer.sh` rebuilds a customer. `export-state.sh` and `import-state.sh` carry Terraform state and secrets in a passphrase-encrypted file.
    - **Scope:** Macs only. Working at the same time on branches, and shared Terraform state, are possible later.
    - **Rationale:** `docs/decision-log.md`, D15 and D16.
14. **Second Brain Connected in Both Directions (2026-12-16):**
   - **Decision:** Customer containers get the Second Brain's `wiki/` and `okf/` read-only. The Second Brain reads POC folders directly through its own tool, `tools/brain.py`, which shows Claude only an anonymised copy.
   - **Safeguards:** a private list of names outside every repository; a hook and commit checks in the Second Brain; a check each time a project opens; and the user's approval of every lesson.
   - **Limit:** the tool cannot recognise an unlisted name, or a customer described without a name.
15. **Lessons from the Fictional Trial (2026-12-24):**
   - **Decision:** Gate 2 now records every identity and credential and any conflicting sources. The Second Brain's sources and approved observations count as evidence. The claim reviewer ignores design columns, keeps stable verdicts and records the real person who accepts a claim.
   - **Why:** see decisions D20 to D22 in `docs/decision-log.md`.

---

## 3. Complete Directory Topology

```text
<COPILOT_ROOT>/                        # Core Git repository (name flexible)
├── .copilot-root                      # Root marker file for dynamic path resolution
├── .gitignore                         # Ignores customers/, secrets, state and OS noise
├── .claude/
│   ├── settings.json                  # Claude Code hooks (same as templates/claude-dir/)
│   ├── copilot-hook.sh                # Finds the root and runs the shared hook
│   ├── hooks/copilot_hooks.py         # All guardrails: Claude Code and Git hooks
│   └── skills/capture-lesson/         # Provides /capture-lesson
├── CLAUDE.md                          # Core repository AI instructions
├── ARCHITECTURE_PLAN.md               # This master specification
├── README.md                          # Setup guide
├── docs/
│   ├── decision-log.md                # Why decisions were made, and alternatives
│   ├── git-commit-guide.md            # Setup and Git commands, in order
│   ├── first-run-tests.md             # Sign-in and reviewer tests with a made-up customer
│   └── handover-brief.md              # Audit of the original Gemini workspace
├── sandbox/                           # Shared container image, network proxy, self-test
├── .sandbox/                          # Host only, ignored by Git: settings and backups
├── templates/
│   ├── CLAUDE.md                      # Project AI instructions
│   ├── discovery.md, adr.md           # Project starter documents
│   ├── references.schema.json         # Format of references.json
│   ├── standards-catalog.json         # Default references for every project
│   ├── trusted-sources.json           # Hosts that may be cited
│   ├── customer.gitignore             # .gitignore for customer repositories
│   ├── claude-dir/                    # .claude/ contents for customers and projects
│   ├── githooks/                      # pre-commit and commit-msg
│   ├── mcp/                           # Example MCP configs
│   ├── skills/                        # stack-router, okta-terraform, okta-sdk-api, okta-mcp-ops,
│   │                                  # okta-ui-runbook, cited-doc-writer, git-committer
│   └── commands/capture-lesson.md     # Records lessons in the project
├── scripts/
│   ├── setup.sh                       # Prepares the core repository
│   ├── new-project.sh                 # Creates customer repositories and projects
│   ├── verify_citations.py            # Citation audit
│   ├── review_claims.py               # Agent review of claim support
│   ├── open-project.sh                # Opens a project in its customer's container
│   ├── backup-customer.sh             # Checks, scans and pushes a customer repository
│   ├── sync-customer.sh               # Brings in a colleague's commits
│   ├── restore-customer.sh            # Sets up a customer from its repository
│   ├── move-check.sh                  # Lists what a move would leave behind
│   ├── export-state.sh, import-state.sh  # Encrypted Terraform state and secrets
│   ├── connect-second-brain.sh        # Gives sessions read-only wiki/ and okf/
│   ├── update-project.sh              # Applies current template rules to existing projects
│   ├── trust-source.sh                # Adds or removes trusted sources, globally or for one customer
│   ├── scrub-secrets.sh               # Removes passwords and keys from a brief
│   ├── check_guide.py                 # Checks a handoff guide against poc/
│   └── sandbox.py                     # Implements these commands
├── tests/                             # Automated tests and the reviewer benchmark
└── customers/                         # Ignored by the core repository
    └── <customer>/                    # SEPARATE Git repository for this customer
        ├── .gitignore, .claude/
        └── <project>/                 # One or more; may be nested, e.g. 2026/<project>/
            ├── .claude/               # Hooks for sessions started here
            ├── CLAUDE.md
            ├── discovery.md
            ├── references.json
            ├── adr.md                 # Includes the Gate 2 approval record
            ├── claim-review.json      # Reviewer results and human decisions
            ├── poc/
            ├── lessons.md             # Optional; from /capture-lesson
            └── handoff-guide.md
```

---

## 4. Mandatory Git Version Control Specification

Every AI assistant operating anywhere inside `<COPILOT_ROOT>` MUST obey these Git rules without exception:

1. **Scope of Version Control:**
   - Core files are committed to the core repository. Customer files are committed to that customer's repository. A commit never spans two repositories.
   - **Master & Core Files:** Any edit to `ARCHITECTURE_PLAN.md`, `CLAUDE.md`, `.gitignore`, `.claude/**`, `templates/**`, `scripts/**`, `tests/**`, `docs/**` or `README.md` MUST be committed before the AI ends its turn.
   - **Customer Project Files:** Any creation or modification of `discovery.md`, `references.json`, `adr.md`, files inside `poc/`, or `handoff-guide.md` MUST be committed before the AI ends its turn. Each workflow gate also ends with its own commit.
2. **Pre-Commit Secret Hygiene:**
   - Never stage or commit real Okta API tokens, client secrets, private keys (`.pem`, `.key`), real `.env` files, `.tfvars` files, or Terraform state. Only `.env.example` and `terraform.tfvars.example` with placeholder values may be committed.
3. **Granular Staging Only:**
   - Never run `git add -A`, `git add .` or `git commit -a`. Always stage explicitly by file path (`git add <file1> <file2>`) so unrelated work-in-progress files remain untouched.
4. **Mandatory Commit Message Schema (`templates/skills/git-committer.md`):**
   - Subject line: `<type>(<scope>): <concise descriptive title>` (`<= 72` characters).
     - `<type>`: `feat` | `docs` | `fix` | `chore` | `refactor`
     - `<scope>`: `core` (for every file in the core repository) or `<project-slug>` (for customer project changes).
   - Body (required on every commit):
     ```text
     What changed:
     - <Exact file(s) created, modified, or deleted and summary of edits>

     Why:
     - <Reason for change: gate completion, customer requirement update, bug/citation fix, or architecture refinement>
     ```

---

## 5. End-to-End Execution Pipeline

1. **Phase 0 — Project Scaffolding (`scripts/new-project.sh`):**
   - Run `./scripts/new-project.sh customers/<customer>/<project> <stack>[,<stack>]`. The stack is required.
   - Creates the customer repository if it is new, then the project. `references.json` starts with the standards catalog. The project commit is `chore(<project-slug>): scaffold POC workspace`. If any step fails, everything it created is removed.
   - Open the project with `./scripts/open-project.sh customers/<customer>/<project>`. Phases 1 to 6 run in the container.
2. **Phase 1 — Discovery & Second Brain Lookup (Gate 1):**
   - Populate `discovery.md` with customer goals, IdP topology, AI agent architecture, and `provisioning_stack`.
   - Search the Second Brain at `/second-brain` (read-only) for prior patterns and lessons. Cite their public sources, never the Second Brain itself.
   - **Git Checkpoint:** Commit `discovery.md` (`docs(<project-slug>): complete discovery and stack selection`).
3. **Phase 2 — Architecture Decision Record (Gate 2):**
   - Perform Docs-First lookup against the hosts in `templates/trusted-sources.json`.
   - Populate `references.json` and write `adr.md` explaining *why* each standard/flow was selected, with inline Markdown citations.
   - **Git Checkpoint:** Commit `references.json` and `adr.md` (`docs(<project-slug>): add verified references and architecture decision record`).
   - Run `scripts/review_claims.py` on `adr.md` (decision 11).
   - **Human Gate:** Pause and obtain explicit user confirmation before writing POC code. Record it in the Approval section of `adr.md` and commit it.
4. **Phase 3 — Stack-Specific POC Implementation (Gate 3):**
   - Read `templates/skills/stack-router.md` and load only the skill(s) matching `provisioning_stack` in `discovery.md`.
   - Generate clean, modular, runnable artifacts in `./poc/` plus `./poc/README.md` and `.env.example` / `terraform.tfvars.example`.
   - Run the stack skill's checks and record the results in `./poc/README.md`.
   - **Git Checkpoint:** Commit `./poc/` artifacts (`feat(<project-slug>): implement <stack> POC artifacts`).
5. **Phase 4 — Cited Customer Documentation (Gate 4):**
   - Read `templates/skills/cited-doc-writer.md` and generate `./handoff-guide.md` directly from `./adr.md`, `./references.json`, and `./poc/`.
   - **Git Checkpoint:** Commit `./handoff-guide.md` (`docs(<project-slug>): generate customer implementation handoff guide`).
6. **Phase 5 — Deterministic Verification (Gate 5):**
   - Run `python3 <COPILOT_ROOT>/scripts/verify_citations.py ./handoff-guide.md ./references.json` after the guide is complete. The `PostToolUse` hook runs the same audit without fetching links after each edit to `adr.md`, `handoff-guide.md` or `references.json`.
   - Then run `scripts/review_claims.py`, which repeats the audit and adds the agent review (decision 11).
   - If any error is reported, fix both `references.json` and `handoff-guide.md`, re-run verification until exit code `0`, and commit the fix (`fix(<project-slug>): resolve citation verification findings`).
7. **Phase 6 — Second Brain Knowledge Extraction (`/capture-lesson`):**
   - `templates/commands/capture-lesson.md` records lessons in the project's `lessons.md`.
   - A separate Claude Code session in the Second Brain reads the POC through `tools/brain.py`, which hides listed names, addresses, IDs and tokens. The user approves each lesson before it is published (decision 14).

---

## 6. Current Implementation Status & Remaining Backlog
- **Built and covered by `tests/`:** `new-project.sh`, `setup.sh`, `verify_citations.py`, `review_claims.py` (with a fake reviewer), `sandbox.py` (with a fake Docker), the network proxy, the Claude Code hooks (with simulated events) and the Git hooks.
- **Written but not tested end to end:** skills, `CLAUDE.md` files, MCP configs and the gate workflow. A trial with a fictional customer is still needed.
- **Pending backlog:**
  1. **Score the reviewer** with `python3 scripts/review_claims.py --benchmark`.
  2. **Finish `docs/first-run-tests.md`**: Claude sign-in, reviewer benchmark and Okta sign-in.
  3. **Run the tests on macOS** and confirm the hooks fire in a live Claude Code session.
  4. **Check the catalog links** with `python3 scripts/verify_citations.py --links templates/standards-catalog.json`.
  5. **Second Brain:** built in version 9. Run section 5 of `docs/first-run-tests.md` on the Mac.
  6. **Fictional customer trial** through all gates.

---

## 7. Change Log

| Date | Change | Status of the earlier position |
| :--- | :--- | :--- |
| 2026-12-15 | One Git repository per customer (decision 9) | Decision 6's single repository is superseded |
| 2026-12-15 | Wider trusted sources and default catalog (decision 8) | Decision 5's Okta-and-RFC-only list is superseded |
| 2026-12-15 | Guardrails at every session start point (decision 10) | Version 1 listed the hooks as complete, but the files did not exist |
| 2026-12-15 | `new-project.sh` and `verify_citations.py` rewritten | Version 1 marked both complete; testing found the defects listed in `docs/handover-brief.md` |
| 2026-12-15 | Authorization server lookups removed from the Okta MCP skill | `okta-mcp-server` 1.1.8 has no tools for them |
| 2026-12-15 | Official repositories added as supporting sources, with pinned GitHub links enforced | Six SPIFFE links to `main` and one unpinned Okta MCP link are superseded |
| 2026-12-15 | Warning when `okta-mcp` is the only stack | New safeguard |
| 2026-12-15 | Agent claim reviewer at Gates 2 and 5 (decision 11) | The manual `--review` step is superseded |
| 2026-12-15 | Decision log and Git commit guide added | Reasons and alternatives now live in `docs/decision-log.md` |
| 2026-12-15 | One container per customer (decision 12) | Running Claude Code directly in a project folder, and pushing customer repositories with plain Git, are superseded |
| 2026-12-16 | Okta Terraform provider pinned to 8.0.0 | 8.1.0 is superseded: it was tagged in Git but not published |
| 2026-12-16 | Sharing by turns, restore, move check and encrypted state export (decision 13) | Manual restore steps in the README are superseded |
| 2026-12-16 | Second Brain connected in both directions (decision 14) | Exporting notes from projects is superseded |
| 2026-12-24 | Version 10, after the fictional trial (decision 15) | "Second Brain is background, not evidence" is superseded |
| 2026-12-24 | Version 11: project updates, brief scrubbing, guide checks, name suggestions, automatic exports (D23) | |
| 2026-12-24 | Version 12: every catalog entry read, links checked, private-repository check before backups (D24) | New sources can still be added as `title-only` |
| 2026-12-29 | Version 13: reasons for Gemini's decisions recorded, IDE note (D25) | |
| 2026-12-29 | Version 14: page check and blind marking for the reviewer benchmark (D26) | |
| 2026-12-29 | Version 15: any assistant can mark the benchmark, one page per pack, with quote checks (D27) | |
| 2026-12-29 | Version 16: the benchmark reads claims that cite several pages, with anchors, trap scores and repeats (D28) | |
| 2026-12-29 | Version 17: Okta-page answer key settled after blind marking, compare fixes (D29) | |
| 2026-12-29 | Version 18: claims pass a stricter reviewer, a word guard and a second check (D30) | A single reviewer verdict of supported |
| 2026-12-29 | Version 19: every benchmark run scored; the word guard checks the quote's clause; keys aligned with reviewer version 3 (D31) | |
| 2026-12-29 | Version 20: benchmark results recorded, P5 closed (D32) | |
| 2026-12-29 | Version 21: trusted sources per customer, `trust-source.sh`, excluded folders, AWS, Microsoft Learn and Google Cloud documentation trusted (D33) | A single global list edited by hand |
| 2026-12-30 | Version 22: `.gitignore` ignores zip files (D34) | |
