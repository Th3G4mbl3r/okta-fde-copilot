# Designing the Okta AI Solutions Engineering Copilot: Gemini Handover Brief

| | |
|---|---|
| **Suggested conversation title** | Designing the Okta AI Solutions Engineering Copilot |
| **This document** | `okta-copilot-handover-brief.md`, version 2 |
| **Date** | 2026-12-15 |
| **Sources** | The 18 workspace files supplied, and local tests of two scripts and the schema |
| **Not seen** | The Gemini conversation, `.gitignore`, `.copilot-root`, `.claude/settings.json`, `.claude/hooks/copilot_hooks.py` |

**What changed in version 2:** version 1 covered only `CLAUDE.md`, `README.md` and `ARCHITECTURE_PLAN.md`, because only those had arrived. This version adds 15 more files and test results. Version 1 findings are kept in section 4.3 with their current status.

Points marked **[Inference]** are deduced rather than stated in the documents. Points marked **[Outside the documents]** come from general knowledge, were not looked up, and need checking.

> **Historical record.** This describes the original Gemini files. Most findings have since been fixed, and `ARCHITECTURE_PLAN.md` version 2 is the current specification. The four files listed as "not seen" never existed and have now been written.

---

## 1. What each document is about

### 1.1 `CLAUDE.md`: standing rules for the AI

- Holds the instructions Claude should follow when working in the workspace root.
- Names `ARCHITECTURE_PLAN.md` as the master blueprint, to be read before any structural change.
- Requires a Git commit for every file created, updated or deleted, before the AI ends its response.
- Sends the AI to `templates/skills/git-committer.md` for the commit procedure.
- Requires staging of only the files changed in that turn, and bans `git add -A`.
- Sets the commit scope to `core` and requires `What changed:` and `Why:` sections in the body.
- Bans creating customer POC files in the workspace root.
- Requires new projects to be created with `scripts/new-project.sh`, then run under the project's own `CLAUDE.md`.

### 1.2 `README.md`: setup guide for a person

- Gives a five-step quick start for macOS.
- Step 1: extract `okta-copilot-workspace.zip` into a directory of your choice.
- Step 2: make two scripts and one hook executable.
- Step 3: initialise Git on `main` and make a baseline commit.
- Step 4: configure `okta-mcp-server` for both Claude Desktop and Claude Code CLI from example files.
- Step 5: scaffold a first customer project, using `customers/acme/agent-gateway` with Terraform as the example.
- Explains how to start, but not why the system exists or how to check that the setup worked.

### 1.3 `ARCHITECTURE_PLAN.md`: the master specification

- Declares itself the single source of truth for the workspace.
- Defines the purpose: a citation-enforced, Git-audited workflow for an engineer advising customers on Okta IAM for AI agents.
- Lists the technical scope: XAA, ID-JAG, CIMD, Okta Agent Gateway, SPIFFE JWT-SVID, MCP authorization, and Okta custom authorization servers.
- Records seven design decisions, most with a rationale. The first is to use Claude Code CLI and Claude Desktop instead of building a custom harness.
- Maps the full directory layout: hooks, templates, skills, scripts and customer projects.
- Sets the Git rules: what to commit, secret hygiene, explicit staging and the commit message format.
- Defines a seven-phase pipeline (0 to 6), from scaffolding to knowledge capture, with five gates.
- Requires explicit human approval after the architecture decision record and before any POC code.
- Requires customer documents to cite registered URLs that return HTTP 200, checked by a script.
- Reports everything as complete except one item: alignment with your existing Second Brain.

### 1.4 `templates/CLAUDE.md`: rules for each customer project

- Gets copied into every new project, so it is separate from the root `CLAUDE.md`.
- Gives the AI the role of Principal Okta Solutions Architect and AI Security Engineer.
- Forbids relying only on training memory for Okta AI features.
- Requires sources to be logged in `references.json` and cited inline.
- Requires uncertain items to be marked `[REQUIRES TENANT VERIFICATION]`.
- Maps each provisioning stack to its skill file.
- Defines five gates, with a stop for your approval after the ADR.
- Bans real secrets and requires a commit for every change.

### 1.5 `templates/discovery.md`: customer intake form

- Records project name, date, status and provisioning stack as YAML.
- Captures the Okta tenant type, domain and early-access features.
- Captures the agent framework and protocols in scope.
- Prompts for business goal, delegation model, compliance needs and constraints.
- Reserves a section for prior art from your Second Brain.
- Sets `terraform` as the default stack.

### 1.6 `templates/references.schema.json`: format for the source registry

- Requires an ID, title, URL, access date and key fact for every source.
- Requires HTTPS URLs and IDs that start with `ref-`.
- Uses `key_fact` to state what the source is meant to prove.
- Does not restrict domains or require unique IDs.

### 1.7 `scripts/new-project.sh`: project creator

- Creates a project folder at any depth under the workspace root.
- Copies in the project rules and discovery form, then fills in the name, date and stack.
- Creates an empty `references.json` and a draft `adr.md`.
- Initialises Git if needed and commits the new project.

### 1.8 `scripts/verify_citations.py`: citation checker

- Finds inline Markdown links in a document.
- Fails if there are no links, if a link is not in `references.json`, or if a URL cannot be loaded.
- Returns exit code 0 for a pass and 1 for a failure.
- Does not check the schema, the domain, or whether a page supports the claim.

### 1.9 `templates/skills/stack-router.md`: skill selector

- Reads `provisioning_stack` and loads only the matching skill.
- Stops and asks if no stack is set.
- Defines where each stack's output goes.
- Supports hybrid stacks, with automated and manual work kept separate.

### 1.10 `templates/skills/okta-terraform.md`: Terraform POCs

- Requires a check of the current Okta provider documentation first.
- Falls back to the REST API or a UI runbook for unsupported features.
- Defines a standard set of Terraform files.
- Requires format and validation checks, without applying to production.

### 1.11 `templates/skills/okta-sdk-api.md`: SDK and API POCs

- Matches the language to the customer's application.
- Separates Okta setup scripts from the sample agent app.
- Requires a documented `.env.example`.
- Requires source references beside non-obvious API parameters.

### 1.12 `templates/skills/okta-mcp-ops.md`: live work through Okta MCP

- Requires the AI to read existing configuration before changing it.
- Requires your confirmation of the payload and target tenant before every change.
- Requires every change to be logged so the customer can repeat it.

### 1.13 `templates/skills/okta-ui-runbook.md`: manual Admin Console steps

- Covers customers who prefer manual setup, and features without API or Terraform support.
- Requires exact navigation paths and a table of fields and values.
- Ends each section with a check that the step worked.

### 1.14 `templates/skills/cited-doc-writer.md`: customer handoff guide

- Builds the guide only from the ADR, references and actual POC files.
- Sets six sections, from executive summary to reference index.
- Requires every architectural claim to link to a registered source.

### 1.15 `templates/skills/git-committer.md`: commit procedure

- Requires a review of changes and a secret scan before each commit.
- Defines commit types, scopes and the What changed / Why body.
- Provides a ready-made commit command.

### 1.16 `templates/commands/capture-lesson.md`: Second Brain export

- Handles three inputs: POC lessons, research and reusable blueprints.
- Removes customer names, tenant URLs, client IDs and codenames.
- Provides a draft note format with YAML frontmatter.
- States that the format still needs aligning with your Second Brain.

### 1.17 `templates/mcp/claude_code_mcp.example.json`: Claude Code connection

- Starts `okta-mcp-server` through `uvx`.
- Uses placeholders for the Okta org and client ID.
- Requests read-only scopes.

### 1.18 `templates/mcp/claude_desktop_config.example.json`: Claude Desktop connection

- Uses the same Okta server and read-only scopes.
- Adds a filesystem server so Claude Desktop can reach the workspace.
- Needs the placeholder path replaced with your real workspace path.

---

## 2. What you were trying to achieve

You were designing a repeatable, AI-assisted way to run customer engagements on Okta identity for AI agents. It takes a customer from discovery, through a justified architecture and a runnable POC, to a cited handoff guide. Each step is recorded in Git, and reusable lessons go to your Second Brain with customer details removed.

The design tries to prevent five problems:

| Problem | Intended control |
|---|---|
| AI makes unsupported technical claims | Docs-first rule, `references.json`, citation checker |
| Nobody knows why something changed | Mandatory commits with What changed and Why |
| Instructions for one stack leak into another | Separate skill files, loaded through `stack-router.md` |
| AI builds before the design is agreed | Human approval after Phase 2 |
| Customer knowledge is lost or leaks | Sanitised export to the Second Brain |

**[Inference]** The conversation probably began with whether to build a custom agent harness, since that is the first decision recorded. It then moved to folder structure, skills, citations, Git and hooks, and stopped when Gemini needed details of your Second Brain.

### Can any AI "completely understand" the conversation from these files?

**Only partly.** The design and most of its reasoning come across well. These things do not:

- Your original request, your constraints in your own words, and which ideas were yours.
- Most rejected alternatives and any open disagreements.
- Evidence that Gemini ran or tested the work it marked complete.
- Dates, versions, or the sources behind the Okta and standards choices.

---

## 3. How the documents relate

Solid blue boxes were supplied. Dashed boxes were not supplied or do not exist yet.

```mermaid
flowchart TD
    README["README.md<br/>setup guide"]
    ROOT["CLAUDE.md<br/>root rules"]
    PLAN["ARCHITECTURE_PLAN.md<br/>master design"]
    MCP["MCP example configs<br/>Desktop and Code"]
    NEW["new-project.sh"]
    GIT["git-committer.md"]
    PC["Project CLAUDE.md<br/>project rules"]
    DISC["discovery.md<br/>customer intake"]
    ROUTER["stack-router.md"]
    STACKS["Stack skills<br/>terraform, sdk-api,<br/>mcp-ops, ui-runbook"]
    SCHEMA["references.schema.json"]
    WRITER["cited-doc-writer.md"]
    VERIFY["verify_citations.py"]
    LESSON["capture-lesson.md"]
    HOOKS[".claude/ hooks"]
    REFS["references.json<br/>and adr.md"]
    POC["poc/"]
    GUIDE["handoff-guide.md"]
    BRAIN[("Second Brain")]

    README --> MCP
    README --> NEW
    ROOT --> PLAN
    ROOT --> NEW
    ROOT --> GIT
    NEW -->|copies| PC
    NEW -->|copies| DISC
    PC --> GIT
    PC --> ROUTER
    DISC -->|stack choice| ROUTER
    ROUTER -->|loads one or more| STACKS
    SCHEMA -->|defines format| REFS
    DISC -->|Gate 1 to 2| REFS
    REFS -->|approval, Gate 3| POC
    STACKS -->|guide| POC
    POC -->|Gate 4| WRITER
    REFS --> WRITER
    WRITER --> GUIDE
    GUIDE -->|Gate 5| VERIFY
    HOOKS -.->|said to trigger| VERIFY
    POC --> LESSON
    LESSON -.->|sanitised notes| BRAIN
    BRAIN -.->|prior art| DISC

    classDef supplied fill:#dbeafe,stroke:#1d4ed8,color:#111827,stroke-width:2px
    classDef missing fill:#f9fafb,stroke:#6b7280,color:#111827,stroke-dasharray:5 5
    class README,ROOT,PLAN,MCP,NEW,GIT,PC,DISC,ROUTER,STACKS,SCHEMA,WRITER,VERIFY,LESSON supplied
    class HOOKS,REFS,POC,GUIDE,BRAIN missing
```

`ARCHITECTURE_PLAN.md` specifies every box, so those lines are left out for readability.

---

## 4. Audit findings

### 4.1 Test results

The scripts ran in a temporary Linux workspace. The macOS version of `sed` was simulated, so a run on your Mac is still needed. The citation checker was tested against a local web server.

| Test | Result |
|---|---|
| Create a project, with macOS-style `sed` | Pass |
| Create a project, with GNU `sed` (Linux, or a Mac set to use GNU `sed`) | **Fails**, leaves a partial folder, and blocks a rerun |
| Misspelled stack (`terrafrom`) | **Accepted** |
| No stack given | **Silently becomes Terraform** |
| Unrelated file already staged | **Included in the project commit** |
| Path of `../escaped` | **Files created outside the workspace**, then Git fails |
| Dead inline link, unregistered link, or no links | Correctly rejected |
| Uncited false claim beside one valid link | **Passes** |
| Dead bare URL, `<URL>` or reference-style link | **Passes unnoticed** |
| Registry entry that breaks the schema, on a non-Okta HTTP site | **Passes** |
| Page that redirects to an unrelated page | **Passes** |
| URL containing parentheses | **Wrongly rejected** |
| Registry entry with no URL | **Crashes** (exit code 1) |
| Schema given a non-Okta domain, an impossible date and duplicate IDs | **Accepted** |

### 4.2 Findings from the new files

**Fix before customer use**

1. **The citation gate does less than promised.** Project rules say Gate 5 confirms there are no "uncited claims". The script cannot detect them, and it enforces neither the schema nor the official-source list.
2. **The scaffolder can commit unrelated work.** This breaks the workspace's own staging rule, and could put one customer's staged files into another customer's commit.
3. **The secret check can miss new files.** The skill says to inspect `git diff` before committing, but new unstaged files do not appear there. Its supplied command then stages and commits in one step. The unseen hook may cover this.
4. **The stack safety stop is bypassed.** The router should halt if no stack is chosen, but both the script and the template default to Terraform.
5. **The MCP package is unverified and unpinned.** `uvx okta-mcp-server` runs a package by name, with no version or publisher check. Confirm that it is Okta's official distribution before giving it tenant access.

**Design gaps**

6. **The `okta-mcp` stack cannot make changes as configured.** The skill describes create, update and delete, but both configs request only read scopes. Read-only is a good default. Write access should be a separate, deliberate setup.
7. **`/capture-lesson` may not work as a command.** The file is in `templates/commands/`. **[Outside the documents]** Claude Code normally loads custom commands from `.claude/commands/`.
8. **Source rules conflict.** The Terraform skill requires the Terraform Registry, which is not an allowed citation source.
9. **POC testing is uneven.** Gate 4 expects a tested POC. Terraform has validation steps, but the SDK/API skill has none.
10. **Your approval is not recorded.** The Gate 2 stop exists, but nothing records who approved the design or when.
11. **Lessons are always marked `verified`.** The note template sets that status in advance, even for reading notes.

### 4.3 Status of version 1 findings

| # | Version 1 finding | Status now |
|---|---|---|
| 1 | Completion is unproven; no supporting files supplied | **Superseded.** 18 of the 22 expected files are here. The scripts run but have the defects above. The hooks remain unproven. |
| 2 | A working link is not a correct citation | **Confirmed by test** |
| 3 | The citation allowlist looks too narrow | **Confirmed as written policy**, but superseded in practice: the script enforces no allowlist |
| 4 | All customers share one Git repository | **Confirmed** in `new-project.sh` |
| 5 | Phase 1 depends on unfinished Second Brain work | **Confirmed.** Project rules require the lookup but give no location |
| 6 | The README's baseline commit breaks the plan's rules | **Still open** |
| 7 | Commit timing varies | **Partly superseded.** Project rules require a commit every turn and at each gate; the plan's wording still differs |
| 8 | Root `CLAUDE.md` has no Gate 1 lookup to customise | **Partly superseded.** The project `CLAUDE.md` has one; the root file does not |
| 9 | Schema validation has no clear owner | **Confirmed.** The checker does not do it; the hook is unseen |
| 10 | `README.md` is missing from the directory map | **Still open** |

---

## 5. Recommended next steps

| # | Step | Needed from you | Done when |
|---|---|---|---|
| 1 | Audit the hooks | The four missing dotfiles | Secret blocking, citation checks and the commit gate are tested |
| 2 | Decide the citation policy | Which extra sources to allow, and how to label drafts | Every in-scope standard has an allowed primary source |
| 3 | Fix both scripts and the schema | Approval to change them | Every failed test in section 4.1 gives the right result, including on your Mac |
| 4 | Verify the Okta MCP package | Approval to look beyond these documents | Publisher, version and settings are confirmed from Okta sources |
| 5 | Decide customer separation | One repository or one per customer, plus any employer policy | The decision is recorded in the plan |
| 6 | Finish Second Brain alignment | Folder path, one or two sanitised notes, frontmatter and linking style | Lookup and export both work on a sample note |
| 7 | Correct the documents | Approval of the changes | Open findings are resolved, with replaced decisions marked superseded |
| 8 | Run a fictional customer end to end | A scenario and a stack | All gates pass without real customer data |

**Version 1 advice superseded:** "audit the actual workspace first" is now done, apart from the hooks.

### Finding the missing files

All four sit behind names that start with a dot, which macOS Finder hides by default. Press **Command + Shift + .** in Finder to show them:

- `.gitignore`
- `.copilot-root`
- `.claude/settings.json`
- `.claude/hooks/copilot_hooks.py`
