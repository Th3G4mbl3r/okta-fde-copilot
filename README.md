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
2. The second builds the container and checks that its limits work. **Do not use it for customer work unless it says PASS.** On a new Mac, also follow `docs/first-run-tests.md`. Run it again after Docker or workspace updates.
3. The third opens Claude Code in that customer's container. The first time, it asks for the Okta org and client ID, then you sign in to Claude and Okta using links.

Files, sign-ins and history are kept when you exit. The container itself is removed.

| To do this | Add |
| :--- | :--- |
| Continue the last conversation | `-- --continue` at the end |
| Open a shell in the container | `--shell` |
| Install Python or Node packages this session | `--allow-packages` |
| Reach one more site this session | `--allow-host api.example.com` |
| Change the Okta org or client ID | `--configure` |
| Open without the Second Brain | `--no-second-brain` |
| See the Docker command without running it | `--dry-run` |

### Keep projects current

```bash
./scripts/update-project.sh customers/acme --dry-run
./scripts/update-project.sh customers/acme
```

Existing projects keep the rules they were created with. This replaces only the files that come from `templates/`, shows them first, and commits the change. It checks the repository before running Git.

### Remove passwords from a brief

```bash
./scripts/scrub-secrets.sh customers/acme/agent-gateway/brief.md
```

It shows each labelled password, key or token, and replaces them with `<REMOVED>` once you type `yes`. Read the file yourself as well.

### Rules that keep the sandbox useful

- **Do not start `claude` directly in a customer folder.** That bypasses the container.
- **Do not run Git or project scripts in a customer folder from your Mac.** The container can write there, so a planted setting or script would run with your access. Use `--shell` for Git, and `backup-customer.sh` to push.
- **IDEs are fine for reading and editing, with care.** Opening a customer folder in VS Code or JetBrains can run that folder's settings, tasks and Git integration on your Mac. Keep the IDE's restricted or untrusted mode on for customer folders, and commit from the container with `--shell`.
- **Approved sites are not risk-free.** Claude can still send what it reads to any approved site, including in web searches.

### Back up a customer

```bash
./scripts/backup-customer.sh customers/acme <private-repository-address>
```

Give the address once. Later, leave it out. The script checks the folder for tampering, copies the commits to `.sandbox/backups/`, scans them for secrets, and pushes from there.

Customer repositories must be private. Before each push, the script tries to read the repository without signing in. If that works, anyone can read it, so nothing is pushed. Only you make a repository public, by hand on GitHub; if you did that on purpose, add `--allow-public`. If the check cannot tell (for example, the site is down), the script says so and pushes, so check the repository's settings yourself.

The core repository ignores `customers/`, so pushing it does not back up customer work.

### Share a customer: take turns

1. **When you stop:** commit, then run `./scripts/backup-customer.sh customers/acme`.
2. **When you start:** run `./scripts/sync-customer.sh customers/acme`.

`open-project.sh` refuses to open if it finds newer work online. If both of you changed something, nothing is overwritten. Run `sync-customer.sh --combine` to take theirs as `main` and keep yours on a `saved/...` branch. Then open the project and ask Claude to merge it.

A colleague starts with:

```bash
./scripts/restore-customer.sh customers/acme <private-repository-address>
```

Each person uses their own Claude and Okta sign-ins.

### Move to another Mac

1. On the old Mac, run `./scripts/move-check.sh`. It lists what would be left behind and changes nothing.
2. If a POC must stay live, run `./scripts/export-state.sh customers/acme`. It encrypts Terraform state, `.env`, `.tfvars` and key files into one file in `.sandbox/exports/`. Move that file yourself.
3. On the new Mac, clone the core repository and run `bash scripts/setup.sh`.
4. Run `restore-customer.sh` for each customer, then `./scripts/import-state.sh customers/acme <file.age>`.
5. Follow `docs/first-run-tests.md`.
6. Run `terraform plan` in the container before changing anything. Then stop using Terraform on the old Mac, and delete every copy of the `.age` file.

**Terraform state does not travel with `backup-customer.sh`.** If you take turns on a POC that is live, the state needs an export each time. Two people changing a live POC often is the point to set up shared state storage.

### Remove a customer's sign-ins and Claude history

```bash
docker volume rm okta-copilot-acme-state
```

### Free disk space after updates

Each update builds a new shared image. List them with `docker image ls okta-copilot`, then remove old ones with `docker image rm okta-copilot:<tag>`.

## Connect the Second Brain

The Second Brain is a separate folder and repository. Add its own update first, then run this once here:

```bash
./scripts/connect-second-brain.sh "<Second Brain folder>"
```

- **Customer sessions can read `wiki/` and `okf/`,** and cannot change them. Claude uses them at Gate 1.
- **Each time you open a project,** the Second Brain is searched for listed customer names, org addresses, IDs and tokens. If any are found, the project does not open until you fix them or add `--no-second-brain`.
- **After a POC,** run `/capture-lesson` in the project. Then start Claude Code in the Second Brain folder and ask it to read the POC. It sees an anonymised copy only, and you approve each lesson.
- **Evidence:** sources listed on `verified` pages can be cited after checking them, and approved lessons can be cited as observations of how Okta behaved in a live org.
- **The limit:** a customer can be identified without being named. Read every lesson with that in mind.

## Connect Okta MCP

- **In the container:** enter the client ID when asked. Claude gets read-only scopes. To change them, edit `okta_scopes` in `.sandbox/<customer>.json` on your Mac. Claude cannot see or change that file.
- **In Claude Desktop:** this runs outside the container. Use `templates/mcp/claude_desktop_config.example.json` and give it one customer's folder.

## Trusted sources

Only pages from trusted sources can be cited, and a customer's container can reach only their hosts (plus Claude's and the customer's Okta org). There are two levels:

| Level | Stored in | Applies to |
| :--- | :--- | :--- |
| Global | `templates/trusted-sources.json`, committed | Every project |
| One customer | `.sandbox/<customer>.json` on your Mac, which Claude cannot see | That customer's projects |

Use `scripts/trust-source.sh` in your own terminal. It asks you to type `yes`:

```bash
./scripts/trust-source.sh list customers/acme
./scripts/trust-source.sh add customers/acme https://docs.vendor.example/api/ "Vendor Inc"
./scripts/trust-source.sh add --global https://docs.example.org/spec/ "Example Standards Body"
./scripts/trust-source.sh add --global https://learn.example.com/ "Example" --whole-host --exclude answers --exclude blog
./scripts/trust-source.sh remove customers/acme https://docs.vendor.example/api/
```

- **Name a folder,** ending with `/`. Trusting a whole site needs `--whole-host` and a second confirmation.
- **`--exclude`** names folders that are never trusted, wherever they appear in an address, such as `answers` or `blog`. On `learn.microsoft.com` this excludes Q&A in every language (`/en-us/answers/`, `/en-gb/answers/`).
- **Refused:** sites anyone can write on, such as forums, Q&A sites, Medium, Reddit and AWS re:Post. The list is at the top of `scripts/trust_source.py`.
- **For one customer,** the command also commits `trusted-sources.project.json` in the customer's repository, as a record for audit. The copy in `.sandbox/` is the one that counts, so editing the record changes nothing, and Claude's hooks refuse to edit it. Changes apply the next time you open a project.
- **Global changes** need a commit; the command prints the Git commands. Run the tests afterwards.
- **Before relying on a new site,** check the reviewer can read its pages: `python3 /workspace/scripts/check_pages.py <address>` in a container shell.

## Check citations and claims

```bash
python3 <COPILOT_ROOT>/scripts/review_claims.py handoff-guide.md references.json
```

This checks links, sources and missing citations. Then each claim passes three stages, using `claude -p` and your Claude plan:

1. **Reviewer:** a separate agent splits the claim into parts and judges each against the cited page.
2. **Word guard:** no AI. It compares the claim with the clause on the page that holds the quote, using the list in `templates/restricting-words.txt`. If the page says "only", "at a time", "must" and so on, and the claim drops it, the claim is held. It also holds a claim that says "always", "instantly" and so on when the page does not.
3. **Second check:** a fresh agent looks again at every claim still supported, hunting for anything the first one missed.

A claim stopped at stage 2 or 3 is marked `held` and goes to a person, like a partly supported one. Results, including which stage decided, are saved in `claim-review.json`. Use `--check-model opus` for a stronger second check.

### Edit the restricting-word list

`templates/restricting-words.txt` explains its own format at the top: one rule per line, `words to look for | words that satisfy the rule`, in a `[page words]` or a `[claim words]` section. A change applies to every project the next time the reviewer runs; nothing needs copying. After editing:

```bash
python3 scripts/review_claims.py --check-words
```

It reports a broken line, and the reviewer refuses to run until the list is fixed. If a rule holds too many true claims, add the claim's wording after the `|`. If false claims get through, add a rule. Commit the file like any other core change.

- **Before relying on it,** run `python3 scripts/review_claims.py --benchmark`. It scores the reviewer on 20 claims with known answers. Once settled, `--benchmark tests/reviewer_benchmark_okta.json` adds 32 claims on Okta's own pages; add `--repeat 3` to see whether verdicts change between runs.
- **Extending the benchmark:** `scripts/check_pages.py` checks which pages the reviewer can read. New answers are checked blind by a second agent, which can be ChatGPT, Gemini or Claude, following `docs/benchmark-marking-instructions.md`.
- **To accept a claim the reviewer could not confirm,** run the command with `--accept <claim-id>` in your own terminal.
- **It can be wrong.** The Okta-page benchmark showed the reviewer alone approving false claims that differed from the page by one word, such as "only". The word guard and second check were added for that. Skim the results before a guide goes to a customer.

You need Claude Code 2.1.259 or later. For the citation checks alone, use `verify_citations.py`.

## More documents

- `docs/decision-log.md`: why decisions were made, and what else was considered
- `docs/git-commit-guide.md`: every setup and Git command, in order
- `docs/first-run-tests.md`: sign-in and reviewer tests with a made-up customer
