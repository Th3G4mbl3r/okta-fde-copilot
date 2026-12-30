# Git Commit Guide

Every step and Git command for this workspace, in order. Claude has not made any commits for you.

Run everything from the workspace folder (the one containing `.copilot-root`) unless a step says otherwise.

## 1. Find your starting point

```bash
git log --oneline
```

| What you see | Start at |
| :--- | :--- |
| An error, or no commit listed in section 3 | Step 2, then 3A |
| `feat(core): isolate customer repos and enforce citation rules` | 3B |
| Also `feat(core): add official repositories and okta-mcp warning` | 3C |
| Also `feat(core): add agent claim reviewer and decision log` | 3D |
| Also `feat(core): run each customer in its own container` | 3E |
| Also `fix(core): use published Okta versions and fix a waiting test` | 3F |
| Also `feat(core): share and move customers between Macs` | 3G |
| Also `fix(core): keep personal sandbox files out of the tests` | 3H |
| Also `feat(core): connect the Second Brain to customer sessions` | 3I |
| Also `feat(core): apply lessons from the fictional customer trial` | 3J |
| Also `feat(core): add project updates, guide checks and brief scrubbing` | 3K |
| Also `feat(core): fact-check the catalog and keep customer backups private` | 3L |
| Also `docs(core): record the reasons behind Gemini's decisions` | 3M |
| Also `feat(core): add page check and blind marking for the reviewer benchmark` | 3N |
| Also `feat(core): let any assistant mark the benchmark, one page per pack` | 3O |
| Also `feat(core): score the reviewer on claims citing several pages` | 3P |
| Also `feat(core): add the Okta-page benchmark key, settled by blind marking` | 3Q |
| Also `feat(core): check supported claims with a word guard and second review` | 3R |
| Also `fix(core): score every benchmark run and narrow the word guard` | 3S |
| Also `docs(core): record benchmark results and close P5` | 3T |
| Also `feat(core): trust sources per customer and add cloud vendor docs` | 3U |

Each zip holds the full workspace, so later versions include earlier ones. Extracting them in order gives you one commit per version. **To skip the history,** extract only version 22, run step 2, then use the commands in 3V.

The Second Brain is a separate repository with its own commit. See section 8.

## 2. Set up once

1. Check your Git identity. Set it if either line is empty:

   ```bash
   git config user.name
   git config user.email
   ```

2. Extract the zip over your workspace folder. It replaces files with the same names. If you have your own uncommitted edits, commit or copy them first.

3. Install the commit hooks:

   ```bash
   bash scripts/setup.sh
   ```

## 3. Commit each version

Before every commit, run the tests, and stop if any fail:

```bash
python3 -m unittest discover -s tests
```

### 3A. Version 2 (`okta-copilot-workspace-v2.zip`)

```bash
git add -- .copilot-root .gitignore .claude ARCHITECTURE_PLAN.md CLAUDE.md README.md docs scripts templates tests
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): isolate customer repos and enforce citation rules

What changed:
- Rewrote new-project.sh to create one Git repository per customer
- Rewrote verify_citations.py to check sources, drafts and uncited text
- Added the missing .gitignore, .copilot-root, settings and hooks
- Added setup.sh, Git hooks, an ADR template and automated tests
- Added trusted sources and a default standards catalog
- Pinned okta-mcp-server 1.1.8 and removed an unused scope
- Updated the plan, rules, README, templates and skills to match

Why:
- Keep each customer's files and history separate
- Allow primary sources for every standard in scope
- Fix defects found by testing the original scripts
- Load guardrails in the folders where Claude Code starts
EOF
```

### 3B. Version 3 (`okta-copilot-workspace-v3.zip`)

```bash
git add -- ARCHITECTURE_PLAN.md scripts/new-project.sh scripts/verify_citations.py templates/CLAUDE.md templates/references.schema.json templates/skills/stack-router.md templates/standards-catalog.json templates/trusted-sources.json tests/test_workspace.py
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): add official repositories and okta-mcp warning

What changed:
- Added 15 Okta, MCP and IETF OAuth repository entries to the catalog
- Pinned all GitHub links and made the checker reject branch links
- Rejected requirements that cite only a source-code repository
- Warned when okta-mcp is a project's only stack
- Recorded which Okta tools support AI agents in stack-router.md
- Updated the plan, project rules, schema and tests to match

Why:
- Use official code as evidence of behaviour, not of requirements
- Stop cited pages changing after they were checked
- okta-mcp-server has no tools for authorization servers
EOF
```

### 3C. Version 4 (`okta-copilot-workspace-v4.zip`)

```bash
git add -- .claude/hooks/copilot_hooks.py ARCHITECTURE_PLAN.md CLAUDE.md README.md docs/decision-log.md docs/git-commit-guide.md scripts/review_claims.py scripts/verify_citations.py templates/CLAUDE.md templates/skills/cited-doc-writer.md tests/reviewer_benchmark.json tests/test_workspace.py
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): add agent claim reviewer and decision log

What changed:
- Added review_claims.py, which has a separate agent check each claim
- Added a 20-claim benchmark for testing the reviewer
- Blocked Claude from accepting claims or editing review results
- Made Gates 2 and 5 run the reviewer
- Added docs/decision-log.md and docs/git-commit-guide.md
- Fixed line numbers in verify_citations.py after blank lines

Why:
- A working link does not prove that the page supports the claim
- Record why decisions were made and what else was considered
- Keep every setup and commit command in one place
EOF
```

### 3D. Version 5 (`okta-copilot-workspace-v5.zip`)

```bash
git add -- .gitignore ARCHITECTURE_PLAN.md CLAUDE.md README.md docs/decision-log.md docs/git-commit-guide.md sandbox scripts/backup-customer.sh scripts/new-project.sh scripts/open-project.sh scripts/review_claims.py scripts/sandbox.py scripts/setup.sh scripts/verify_citations.py templates/CLAUDE.md templates/skills/okta-mcp-ops.md templates/skills/okta-sdk-api.md templates/skills/okta-terraform.md templates/standards-catalog.json tests/test_sandbox.py tests/test_workspace.py
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): run each customer in its own container

What changed:
- Added open-project.sh to run Claude Code in a per-customer container
- Added a proxy that allows only approved sites
- Added a self-test for the real container
- Added backup-customer.sh to check, scan and push customer work
- Made new-project.sh check existing repositories before using Git
- Checked pinned GitHub sources through their raw file addresses
- Updated the plan, rules, skills, decision log and guides to match

Why:
- Keep one customer's session from reading another customer's files
- Limit where customer data can be sent
- Stop planted Git settings from running on the Mac
EOF
```

### 3E. Version 6 (`okta-copilot-workspace-v6.zip`)

```bash
git add -- ARCHITECTURE_PLAN.md docs/decision-log.md docs/git-commit-guide.md sandbox/provider.tf templates/skills/okta-terraform.md templates/skills/stack-router.md templates/standards-catalog.json tests/reviewer_benchmark.json tests/test_sandbox.py tests/test_workspace.py
git diff --cached --stat
git commit -F - <<'EOF'
fix(core): use published Okta versions and fix a waiting test

What changed:
- Pinned the Okta Terraform provider to 8.0.0 instead of 8.1.0
- Corrected the Node JWT verifier reference from 4.1.0 to 4.0.2
- Stopped tests reading from the terminal of the person running them
- Added a test that the provider version matches everywhere
- Recorded the cause and the new rule in the decision log

Why:
- 8.1.0 was tagged in Git but not published, so the image build failed
- One test asked for Okta settings and waited for someone to answer
EOF
```

### 3F. Version 7 (`okta-copilot-workspace-v7.zip`)

**Known test errors:** 11 tests fail with `FileExistsError` if you have already used the sandbox. The fault is in the tests, and version 8 fixes it. It is safe to commit version 7 if those are the only errors.

```bash
git add -- ARCHITECTURE_PLAN.md README.md docs/decision-log.md docs/first-run-tests.md docs/git-commit-guide.md sandbox/Dockerfile sandbox/self_test.sh sandbox/state.sh scripts/export-state.sh scripts/import-state.sh scripts/move-check.sh scripts/restore-customer.sh scripts/sandbox.py scripts/sync-customer.sh templates/CLAUDE.md tests/test_sharing.py
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): share and move customers between Macs

What changed:
- Added sync-customer.sh so colleagues can take turns on a customer
- Added restore-customer.sh to set up a customer on another Mac
- Added move-check.sh to list what a move would leave behind
- Added encrypted export and import of Terraform state and secrets
- Made open-project.sh stop if newer work is online
- Included the Okta Terraform provider for both Mac types
- Added a first-run test guide for sign-ins and the claim reviewer

Why:
- Let a colleague continue a customer without overwriting work
- Keep live POCs working through a move
- Check sign-ins and the reviewer before real customer work
EOF
```

### 3G. Version 8 (`okta-copilot-workspace-v8.zip`)

```bash
git add -- docs/decision-log.md docs/git-commit-guide.md scripts/review_claims.py scripts/verify_citations.py tests/test_sharing.py tests/test_workspace.py
git diff --cached --stat
git commit -F - <<'EOF'
fix(core): keep personal sandbox files out of the tests

What changed:
- Stopped tests copying .sandbox/, .mcp.json and .env from this Mac
- Added a test for that
- Closed failed web responses, which caused warnings in Python 3.14
- Recorded the container and claim reviewer results

Why:
- 11 tests failed once the sandbox had been used
- Tests should never read real customer settings or backups
EOF
```

### 3H. Version 9 (`okta-copilot-workspace-v9.zip`)

```bash
git add -- .claude ARCHITECTURE_PLAN.md CLAUDE.md README.md docs sandbox scripts templates tests
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): connect the Second Brain to customer sessions

What changed:
- Added connect-second-brain.sh and read-only access to wiki/ and okf/
- Checked the Second Brain for customer details when a project opens
- Changed /capture-lesson to record lessons in the project
- Defined how Gate 1 searches and uses the Second Brain
- Corrected the Okta menu path and recorded the untested Okta sign-in

Why:
- Reuse earlier lessons without showing one customer to another
- Let the Second Brain read POCs through its anonymising tool
EOF
```

### 3I. Version 10 (`okta-copilot-workspace-v10.zip`)

```bash
python3 -m unittest discover -s tests
git add -- .claude ARCHITECTURE_PLAN.md README.md docs scripts templates tests
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): apply lessons from the fictional customer trial

What changed:
- Added identity, credential and conflicting-source sections to the ADR
- Added a checklist for AI agents that act for users
- Allowed approved Second Brain observations to be cited as evidence
- Made the reviewer skip design columns and keep stable verdicts
- Recorded the person's name and allowed several acceptances per run
- Fixed the guardrail that blocked committing claim-review.json

Why:
- The trial's design gaps were missing parts, not wrong claims
- Fewer claims should need a person, and the record should name them
EOF
```

### 3J. Version 11 (`okta-copilot-workspace-v11.zip`)

```bash
python3 -m unittest discover -s tests
git add -- ARCHITECTURE_PLAN.md README.md docs scripts templates tests
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): add project updates, guide checks and brief scrubbing

What changed:
- Added update-project.sh to apply current rules to existing projects
- Added scrub-secrets.sh to remove passwords from a brief
- Added check_guide.py to check a handoff guide against poc/
- Kept a person's acceptance while the quoted passage stays on the page
- Allowed observations to be cited as footnotes

Why:
- First items from the improvement list in docs/decision-log.md
EOF
```

Then bring existing projects up to date, one customer at a time:

```bash
./scripts/update-project.sh customers/<customer> --dry-run
./scripts/update-project.sh customers/<customer>
```

### 3K. Version 12 (`okta-copilot-workspace-v12.zip`)

```bash
python3 -m unittest discover -s tests
python3 scripts/verify_citations.py --registry-only templates/standards-catalog.json
git add -- ARCHITECTURE_PLAN.md README.md docs scripts templates tests
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): fact-check the catalog and keep customer backups private

What changed:
- Read all 41 title-only catalog entries and recorded one requirement each
- Replaced the identity-chaining draft with RFC 10092
- Checked every catalog link and recorded the results
- Refused backups to customer repositories that anyone can read

Why:
- Unread entries could not be cited
- Customer repositories must stay private unless the user makes one public
EOF
```

### 3L. Version 13 (`okta-copilot-workspace-v13.zip`)

```bash
git add -- ARCHITECTURE_PLAN.md README.md docs
git diff --cached --stat
git commit -F - <<'EOF'
docs(core): record the reasons behind Gemini's decisions

What changed:
- Added the user's reasons for G2, G3, G5, G6 and G7, and the exports' reason for G1
- Corrected G4: Gemini's plan gave both context efficiency and syntax isolation
- Recorded the browser check of the Agent Gateway page
- Added a README note on opening customer folders in an IDE

Why:
- Every inherited decision now has a recorded reason (closes O4 and P18)
EOF
```

### 3M. Version 14 (`okta-copilot-workspace-v14.zip`)

```bash
python3 -m unittest discover -s tests
git add -- ARCHITECTURE_PLAN.md README.md docs scripts tests
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): add page check and blind marking for the reviewer benchmark

What changed:
- Added check_pages.py to test which pages the reviewer can read, and save their text
- Added twelve candidate Okta pages for the benchmark
- Added benchmark_marking.py to hide the answers and compare a second agent's marks
- Added instructions for the independent marking agent

Why:
- P5 option C: the benchmark's answers must be checked by an agent that never sees them
EOF
```

### 3N. Version 15 (`okta-copilot-workspace-v15.zip`)

```bash
python3 -m unittest discover -s tests
git add -- ARCHITECTURE_PLAN.md README.md docs scripts tests
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): let any assistant mark the benchmark, one page per pack

What changed:
- Added benchmark_marking.py pack: one self-contained file per page
- compare now merges marks from every pack and checks each quote is on its page
- Rewrote the marking instructions for ChatGPT, Gemini or Claude
- check_pages.py no longer flags the menus of developer.okta.com pages

Why:
- A marker from a different vendor is more independent of the key's author
EOF
```

### 3O. Version 16 (`okta-copilot-workspace-v16.zip`)

```bash
python3 -m unittest discover -s tests
git add -- ARCHITECTURE_PLAN.md README.md docs scripts tests
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): score the reviewer on claims citing several pages

What changed:
- review_claims.py --benchmark takes a file and reads the new claim format
- Claims can cite several pages; each page and the combined result are scored
- A pair whose anchor quote has left the page is reported as stale, not failed
- Results are shown by trap type; --repeat lists verdicts that change

Why:
- P5: test the reviewer on Okta's own pages and on two-page claims
EOF
```

The answer key is not in this zip. Keep it outside the workspace until marking is settled.

### 3P. Version 17 (`okta-copilot-workspace-v17.zip`)

```bash
python3 -m unittest discover -s tests
git add -- ARCHITECTURE_PLAN.md docs scripts tests
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): add the Okta-page benchmark key, settled by blind marking

What changed:
- Added tests/reviewer_benchmark_okta.json: 32 claims, 38 claim and page pairs
- Changed three answers to unsupported after Gemini marked them blind
- compare now expands * itself and counts combined results for multi-page claims only

Why:
- P5: an answer key checked by a second, independent model
EOF
```

Then run the benchmark in the container, as in section 2 of `docs/first-run-tests.md`.

### 3Q. Version 18 (`okta-copilot-workspace-v18.zip`)

```bash
python3 -m unittest discover -s tests
python3 scripts/review_claims.py --check-words
git add -- ARCHITECTURE_PLAN.md README.md docs scripts templates tests
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): check supported claims with a word guard and second review

What changed:
- Reviewer version 3 splits each claim into parts and derives the verdict
- Added word_guard.py and the editable templates/restricting-words.txt
- Added a second, adversarial check of every claim still supported
- Benchmark shows quotes, reasons and which stage stopped each wrong approval
- Changed b28 to unsupported in the Okta-page key

Why:
- The reviewer approved false claims that differed from the page by one word
EOF
```

Then bring existing projects up to date, so their `CLAUDE.md` explains held claims:

```bash
./scripts/update-project.sh customers/<customer>
```

### 3R. Version 19 (`okta-copilot-workspace-v19.zip`)

```bash
python3 -m unittest discover -s tests
python3 scripts/review_claims.py --check-words
git add -- ARCHITECTURE_PLAN.md README.md docs scripts templates tests
git diff --cached --stat
git commit -F - <<'EOF'
fix(core): score every benchmark run and narrow the word guard

What changed:
- The benchmark fails only on a false approval in any run, or low recognition
- Diagnostics are shown for every run where a verdict changed
- The word guard compares the claim with the quote's clause, not its sentence
- Removed "per" from the restricting-word list
- Aligned both benchmark keys with reviewer version 3; added "acceptable"

Why:
- Version 18 failed on true claims held for a person, which is safe
- The guard held true claims because of words in neighbouring list items
EOF
```

### 3S. Version 20 (`okta-copilot-workspace-v20.zip`)

```bash
git add -- ARCHITECTURE_PLAN.md docs
git diff --cached --stat
git commit -F - <<'EOF'
docs(core): record benchmark results and close P5

What changed:
- Recorded both benchmark results for version 19 in the decision log (D32)
- Closed P5 and noted when to revisit the second check
- Added the passing result to the first-run tests

Why:
- The reviewer approved no false claim in four runs across both benchmarks
EOF
```

### 3T. Version 21 (`okta-copilot-workspace-v21.zip`)

```bash
python3 -m unittest discover -s tests
git add -- ARCHITECTURE_PLAN.md CLAUDE.md README.md .claude docs scripts templates tests
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): trust sources per customer and add cloud vendor docs

What changed:
- Added trust-source.sh to add, list and remove trusted sources
- A customer's own sources stay in .sandbox and reach the container read-only
- Added exclude_segments, so forums and blogs inside a trusted site stay out
- Trusted AWS, Microsoft Learn and Google Cloud documentation globally
- Claude's hooks refuse edits to the per-customer trust record

Why:
- Some sources suit one customer only, and must not be added by Claude
EOF
```

Then bring existing projects up to date, so their `CLAUDE.md` has the new rule:

```bash
./scripts/update-project.sh customers/<customer>
```

### 3U. Version 22 (`okta-copilot-workspace-v22.zip`)

```bash
python3 -m unittest discover -s tests
git status --short --ignored | grep '\.zip$'
git add -- .gitignore ARCHITECTURE_PLAN.md docs tests
git diff --cached --stat
git commit -F - <<'EOF'
chore(core): ignore delivered zip files

What changed:
- .gitignore now ignores *.zip anywhere in the workspace
- Added a test that the delivered zip names are ignored

Why:
- Zips are copies of committed work, and an answer key must never be committed
EOF
```

The `git status` line lists zips that are now ignored. If a zip was committed earlier, Git keeps tracking it; remove it from the repository, keeping your copy, with `git rm --cached <file>`.

### 3V. Everything in one commit (only if you skipped 3A to 3U)

```bash
git add -- .copilot-root .gitignore .claude ARCHITECTURE_PLAN.md CLAUDE.md README.md docs sandbox scripts templates tests
git diff --cached --stat
git commit -F - <<'EOF'
feat(core): set up Okta AI SE Copilot workspace version 22

What changed:
- Added the core workspace: rules, templates, skills, scripts and hooks
- Added per-customer repositories and containers
- Added citation checks, claim review, tests and guides

Why:
- Start from the latest version of the workspace
- docs/decision-log.md explains the history behind it
EOF
```

## 4. Check the result

```bash
git status
git log --stat -1
```

`git status` should say there is nothing to commit. Then run the checks that need your own network and Claude sign-in:

```bash
python3 scripts/verify_citations.py --links templates/standards-catalog.json
python3 scripts/review_claims.py --benchmark
```

## 5. Back up the core repository

Create an empty **private** repository with your Git host, then:

```bash
git remote add origin <private-core-repository-url>
git push -u origin main
```

This does not include `customers/`.

## 6. Customer repositories

`new-project.sh` makes the first commits itself:

```bash
./scripts/new-project.sh customers/<customer>/<project> <stack>
```

**Do not run Git directly in a customer folder on your Mac.** The container can write there, so a planted setting could run with your access.

Back up each customer to its **own** private repository. Give the address the first time only:

```bash
./scripts/backup-customer.sh customers/<customer> <private-customer-repository-address>
./scripts/backup-customer.sh customers/<customer>
```

The script refuses to push if anyone can read the repository without signing in. Keep customer repositories private; make one public only by hand, and then add `--allow-public`.

To bring in a colleague's work before you start:

```bash
./scripts/sync-customer.sh customers/<customer>
```

Claude commits each gate as it works. To commit by hand, open a shell in the container:

```bash
./scripts/open-project.sh --shell customers/<customer>/<project>
```

Then, inside it:

```bash
git status
git add -- <file1> <file2>
git diff --cached
git commit -F - -- <file1> <file2> <<'EOF'
docs(<project>): <short title>

What changed:
- <file and what changed>

Why:
- <reason>
EOF
```

Commit `claim-review.json` with the document it covers.

## 7. If a commit is blocked

| Message | What to do |
| :--- | :--- |
| `contains a ...` or `secret file type` | Remove the secret and stage again. If it was ever pushed, revoke it. |
| `subject must be` or `body needs` | Fix the message to match the format above |
| `customer files belong in the customer's own repository` | Run `git restore --staged <file>`, then commit in the customer's container (section 6) |
| `It may have been tampered with` | Do not use Git in that folder. Keep the message, and compare with the copy in `.sandbox/backups/` |
| `newer work online` | Run `./scripts/sync-customer.sh customers/<customer>` |
| `copilot guardrails not found` | Keep customer repositories under `customers/`, or set `OKTA_COPILOT_ROOT` |

Do not use `--no-verify` to get past a block.

To undo your last commit but keep the changes, **only if you have not pushed it**:

```bash
git reset --soft HEAD~1
```

## 8. The Second Brain repository

Run these in the **Second Brain folder**, not here.

**Do not drag the extracted folders over it in Finder.** Finder can replace `wiki/` instead of merging it, which would delete your notes. `second-brain-update.zip` holds changed files only. Use `unzip`:

```bash
git status --short
unzip -l ~/Downloads/second-brain-update.zip
unzip -o ~/Downloads/second-brain-update.zip
git diff
```

The first command should show no changes of your own. Commit or copy them first if it does. Then:

```bash
python3 -m unittest discover -s tests
python3 tools/brain.py setup "<this workspace folder>"
python3 okf/build.py && python3 htmlwiki/build.py
python3 tools/brain.py check
git add -- .claude .gitignore CLAUDE.md README.md htmlwiki okf tests tools wiki
git diff --cached --stat
git commit -F - <<'EOF'
feat(vault): keep customer details out of the Second Brain

What changed:
- Added customer confidentiality rules and the lesson page type
- Added tools/brain.py to read POCs with customer details hidden
- Added a Claude Code hook, commit checks and tests
- Rebuilt okf/ and htmlwiki/

Why:
- Customer sessions can now read wiki/ and okf/
- A lesson from one customer must not identify them to another
EOF
```

`setup` turns on the commit checks. The two build commands stop on an error.

### 8B. Second Brain update for version 10

`second-brain-update-v10.zip` holds changed files only. In the Second Brain folder:

```bash
git status --short
unzip -o ~/Downloads/second-brain-update-v10.zip
git diff
python3 -m unittest discover -s tests
git add -- CLAUDE.md tools/brain.py tests/test_brain.py wiki/templates/lesson.md
git commit -F - <<'EOF'
feat(vault): accept anonymised observations as evidence

What changed:
- Allowed behaviour seen in any live Okta org, once anonymised
- Listed what an observation keeps and what it replaces
- Added an Observation section to the lesson template
- Added an optional human_reviewed date, set only by the owner
- Warned when an anonymised POC includes a brief or notes

Why:
- How Okta behaves is a fact about Okta, not about the customer
- A company description cannot be hidden by any tool
EOF
```

No rebuild is needed: only the rules, the template and the tool change.

### 8C. Second Brain update for version 11

`second-brain-update-v11.zip` holds changed files only, and includes everything from 8B. If you have not installed 8B yet, skip it and use this instead. In the Second Brain folder:

```bash
git status --short
unzip -o ~/Downloads/second-brain-update-v11.zip
git diff
python3 -m unittest discover -s tests
git add -- CLAUDE.md README.md tools tests wiki/templates/lesson.md
git commit -F - <<'EOF'
feat(vault): suggest names and rebuild exports on commit

What changed:
- Listed likely names from a POC when the owner adds names
- Rebuilt okf/ and htmlwiki/ automatically when wiki/ is committed
- Accepted anonymised observations from any live Okta org as evidence
- Added an Observation section and an optional human_reviewed date
- Warned when an anonymised POC includes a brief or notes

Why:
- Unlisted names are the anonymiser's main gap
- Customer sessions search okf/ first, so it must not fall behind
EOF
```

This first commit rebuilds the exports itself, because it changes `CLAUDE.md`. That also brings the out-of-date copy of `CLAUDE.md` in `htmlwiki/` up to date.
