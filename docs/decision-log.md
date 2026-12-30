# Decision Log

Why this workspace is the way it is: what was asked, what was decided, which alternatives were considered, and what was later replaced.

- **`ARCHITECTURE_PLAN.md`** says how the system works now. **This file** says how it got there.
- **Started:** 2026-12-15, reconstructed the same day from the full Claude conversation. Claude had not been keeping this log until the user asked for it.
- **Rules:** Add an entry for every design decision. Never rewrite an old entry to match a new one: mark it **Superseded** and link to its replacement. Keep customer names and details out; those belong in that project's `adr.md`.

**Who decided:** *User* means the user asked for it or chose it. *Claude, accepted* means Claude proposed it and the user told Claude to go ahead. *Claude* means Claude chose it while building and the user has not commented on it. *Gemini* means it came from the original documents.

---

## 1. How the conversation went

| # | The user asked for | What happened |
| :--- | :--- | :--- |
| 1 | Read only the three Gemini documents, explain each, summarise the goal, draw a Mermaid diagram, recommend next steps, and save it all in a new Markdown document | Claude wrote the handover brief. It concluded that the documents only partly explain the Gemini conversation, because they leave out the original request, most rejected options and any test evidence. |
| 2 | "why only 3 files? i shared a lot more" | Only three had arrived. The user sent 15 more. Claude tested the scripts and found defects (section 4). |
| 3 | The four missing files are "genuinely missing". Make SPIFFE, MCP, ID-JAG, OAuth and other RFC sources available by default. "I want every customer to have their own repo." Fix the scripts. | Version 2 |
| 4 | Four questions, with no changes: how to get a real sandbox, whether to include official Git repositories, whether an agent can check claim support, and whether `okta-mcp-server` is current | Answered. Claude listed four next steps. |
| 5 | Do steps 2 and 3 first. Give more pros, cons and options for step 1, the agent reviewer. | Version 3 (repositories, pinned links, `okta-mcp` warning), plus four reviewer options |
| 6 | Capture all decisions and alternatives. Create a separate Git document. Build reviewer option B. Give sandbox options in the same format. | Version 4, including this file |
| 7 | How much memory and disk would one container per customer use, and how automated can it be? | Claude estimated about 3 to 5 GB for ten customers, no memory for stopped containers, and one command to open a project |
| 8 | "this sounds like a good compromise. please proceed ahead" | Version 5: containers with a separate Claude sign-in per customer |
| 9 | How portable is this, for another machine or a colleague? | Claude simulated a move. Handover works, but two people changing one customer at once is refused safely, with no tool to combine the work. Restore, sync and pre-move tools were proposed, not built. |
| 10 | Two errors from the first run on the Mac | A test waited for keyboard input, and the container build asked for an unpublished provider version. Both were Claude's mistakes. Fixed in version 6. |
| 11 | Share by taking turns, with room to grow. Macs only. POCs may need to stay live through a move. How should the two sign-ins and the benchmark be tested? | Version 7: sharing and moving tools, and `docs/first-run-tests.md` |
| 12 | Results from the Mac: container `PASS`, benchmark `PASS`, 11 test errors | The errors came from one fault in the tests, fixed in version 8 |
| 13 | Claude sign-in works. Okta sign-in cannot be tested, because the user has no Okta org available | Recorded as O5 |
| 14 | The Second Brain's location, with permission to read all of it. Review its rules for customer leaks | Its rules covered credentials but not customers. Claude proposed `okf/` only and an outbox. |
| 15 | "no i want wiki as well". The Second Brain should read POC data directly, so improve the anonymisation of customer names, org addresses and tokens | Version 9 |
| 16 | All tests passed. A fictional customer trial, run through every gate from 2026-12-17 to 2026-12-24 | Trial passed. Results in section 4 |
| 17 | The Second Brain is curated by the user, so its knowledge should count as evidence | D20 |
| 18 | Behaviour seen in a customer's org should be citable for other customers, once anonymised | D21 |
| 19 | "proceed to build please" | Version 10 |
| 20 | Asked what "catalog" means, then asked for P9, P4, P13, P10, P6, P16 and P17. P3, P5, P7, P8 and P11 are under review by the user | Version 11 |
| 21 | Remove P15 ("I will backup manually"). Build P7 and P8. A cost-benefit analysis for P3. Customer repositories stay in Git as private repositories, "not made public unless I do it manually" (P12). Explain P5. Would a Markdown export of the Gemini conversation be enough for P18? | Version 12 (D24). P3, P5 and P18 answered in chat |
| 22 | "what is next?" | Claude listed the remaining items |
| 23 | The Agent Gateway page still describes Agent Gateway. Two exports of the earlier conversations, and the reasons for G2, G3, G5, G6 and G7. Asked whether G2 is a problem and what the G4 query meant | Section 2 filled in, P18 and O4 closed, version 13 (D25) |
| 24 | A detailed plan for P5, with alternatives and a cost-benefit analysis | Options A to E given in chat. Claude recommended B |
| 25 | Chose option C, and asked for step 0 plus instructions for a separate agent to mark every claim without seeing the answers | Version 14 (D26) |
| 26 | Can the independent marker be a different assistant, such as ChatGPT or Gemini? Update the steps and guide. Then sent the step 0 results | Yes. Version 15 (D27) |
| 27 | Commit done (the earlier test error came from running in the wrong folder) | Claude wrote the claims and the answer key. Version 16 (D28) |
| 28 | Gemini's marks: 34 of 38 pairs agreed. Asked how to settle the four differences and two notes | Claude proposed changes |
| 29 | "yeah you can proceed" | Key settled and added to `tests/`. Version 17 (D29) |
| 30 | Benchmark results: two false claims approved, seven verdicts changing between runs | Claude diagnosed the pattern and proposed options A to D |
| 31 | Build A and D, add C, and make the word list easy to change. Show the plan first; then write the word list; then build | Version 18 (D30) |
| 32 | Version 18 results: Okta benchmark with `--repeat 3`, then the original benchmark | Claude found the pass bar counted the wrong thing and two guard misfires |
| 33 | Remove `per`; build the proposed fixes ("yes you can proceed") | Version 19 (D31) |
| 34 | Version 19 results: both benchmarks pass | P5 closed (D32). Version 20, documents only |
| 35 | Details for the Okta report, and a Markdown record of the whole conversation for personal use | Record written outside the workspace; report details given |
| 36 | How to `/export` this conversation | `/export` is a Claude Code command; the account data export is the closest |
| 37 | What next, and can extra sources be trusted globally or per project? | Global only; per-project not supported. Options A to C |
| 38 | Plan option B; add AWS, Azure and Google Cloud documentation | Plan and proposed entries given |
| 39 | "Go ahead and build. I am ok with all 3 recommendations from you." | Version 21 (D33) |
| 40 | Ignore the zip files Claude creates, in `.gitignore` | Version 22 (D34) |

---

## 2. Decisions inherited from Gemini

The "Reason in Gemini's plan" column is what Gemini's `ARCHITECTURE_PLAN.md` said, kept as first recorded. On 2026-12-29 the user supplied two exports of the earlier conversations: Part 1 (Google Search AI Mode) and Part 2 (the Gemini app). Both summarise each turn rather than quoting it. The user then gave the missing reasons directly. Those are in the last column.

| ID | Decision | Reason in Gemini's plan | Alternatives recorded | Reason from the user or the exports (2026-12-29) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| G1 | Use Claude Code CLI and Claude Desktop | They already handle planning, context and files, while Okta enforces authorization externally | Building a custom agent harness (rejected) | Part 1, Turn 1 was the very first question: whether a custom harness is needed or ready-made ones exist. The answer: use a ready-made harness for the agent loop, file edits and tool calls, and customise only guardrails, routing and tool definitions | Active |
| G2 | IDEs are for manual coding and review only | Not recorded | Not recorded | The user's working preference (Part 1, Turn 4). In the user's words, IDEs are "mostly for manual work only". The plan's "strictly" was stronger than the user's intent | Active, as a preference. See the IDE note in the README |
| G3 | No hardcoded root path; flexible project nesting | Keep folder names and hierarchy flexible | A fixed `customer/project` depth (rejected) | The user may work on different machines or in different environments, so the home folder location must be flexible (Part 2, Turn 3) | Narrowed by D3 |
| G4 | Separate skill files loaded through a router | Stop one stack's syntax leaking into another | One large prompt (rejected) | Context efficiency: load only the skill the project needs. The plan states both: "Context Efficiency" is its heading, and syntax isolation is its rationale. **Correction:** on 2026-12-29 Claude said the exports gave a different reason. Both reasons were in the plan; this log had recorded only one | Active |
| G5 | Every claim cites a registered page that returns HTTP 200, from Okta or an IETF RFC | Guarantee reachable official sources | Not recorded | The documents go to someone else, who may want to see where each decision came from (Part 1, Turn 3) | Superseded in part by D4, D5 and D9 |
| G6 | One Git repository for everything, with every change committed | Complete audit trail | Not recorded | Clear tracking: every change known, traceable and accountable (Part 2, Turn 4) | Single repository superseded by D3; committing every change is still active |
| G7 | Customer work stays separate from the Second Brain; only sanitised lessons are exported | Not recorded | Not recorded | The Second Brain is a standalone initiative that will evolve outside this project and can have uses unrelated to it | Superseded in part by D18 and D19, which let customer sessions read it but keep it a separate repository |

Neither export records rejected alternatives beyond G1 and G4.

---

## 3. Decisions made with Claude

### D1. Audit before building further
- **Decided by:** Claude, accepted.
- **Context:** Gemini's plan marked almost everything complete, and named Second Brain alignment as the only remaining item.
- **Options:** (a) finish the Second Brain first, as the plan suggested; (b) audit and test what exists first.
- **Chosen:** (b). Later work would otherwise rest on untested parts.
- **Result:** Testing found real defects, and four files marked complete did not exist.

### D2. Write the missing files instead of leaving gaps
- **Decided by:** Claude, after the user confirmed they did not exist.
- **Context:** `.gitignore`, `.copilot-root`, `.claude/settings.json` and `copilot_hooks.py` were missing. Claude first suggested that macOS Finder might be hiding them. That was wrong.
- **Chosen:** Write them from the plan's description. The README's first commit would have failed without them, and nothing would have blocked secrets.

### D3. One Git repository per customer
- **Decided by:** User.
- **Why:** Claude pointed out that one shared history exposes every customer to anyone given access.
- **Options for the layout:** (a) one repository per customer, inside the workspace but ignored by the core repository; (b) one repository per project; (c) customer folders outside the workspace; (d) Git submodules.
- **Chosen:** (a). It matches the request, keeps shared templates and scripts easy to find, and lets one customer have several projects.
- **Note:** Claude chose (a) without presenting (b) to (d) at the time. They are recorded here so they can be revisited.
- **Consequences:** Paths must be `customers/<customer>/<project>`. No remote is added, so each repository needs its own private backup.

### D4. Wider trusted sources and a default catalog
- **Decided by:** User asked for the sources. Claude designed the mechanism.
- **Why:** The old list excluded SPIFFE and MCP. ID-JAG and CIMD are IETF drafts, not RFCs, so they were excluded too.
- **Options:** (a) no host restriction; (b) a fixed list inside the script; (c) a separate list file plus a catalog copied into each project.
- **Chosen:** (c). The list can be reviewed and changed without editing code, and each project keeps its own record.
- **Safeguards:** Drafts must be called drafts. Entries nobody has read are `title-only` and cannot be cited.

### D5. Be honest about what the citation checker proves
- **Decided by:** Claude.
- **Why:** A working link does not show that the page supports the claim.
- **Chosen:** The checker covers format, trusted hosts, missing citations, drafts and redirects. Claim support was left to a person using `--review`.
- **Status:** The manual `--review` step is **superseded by D9**.

### D6. Install guardrails wherever a session starts
- **Decided by:** Claude.
- **Why:** Claude Code reads `.claude/settings.json` from the folder where it starts. Hooks only at the root would never have run inside a project.
- **Options:** (a) always start at the root; (b) user-wide settings; (c) copy settings to every customer and project, with one shared hook script.
- **Chosen:** (c). (a) weakens customer separation, and (b) would affect unrelated work on the same Mac.
- **Also:** Git's own hooks check commits made by people as well as by Claude.
- **Limit:** These are guardrails, not a sandbox. D11 adds the sandbox.

### D7. Official repositories as supporting sources only
- **Decided by:** User raised it. Claude, accepted.
- **Options:** (a) leave repositories out; (b) treat them as equal to specifications; (c) use them for behaviour only.
- **Chosen:** (c). A repository can contain unpublished edits. Links must name a commit or version tag, because a branch can change after the claim is checked.

### D8. Warn, do not block, when `okta-mcp` is the only stack
- **Decided by:** Claude, accepted.
- **Why:** `okta-mcp-server` 1.1.8 (the latest version on 2026-12-15) has no authorization server tools.
- **Options:** (a) do nothing; (b) warn; (c) refuse to create the project.
- **Chosen:** (b). Using it alone is still valid for inspecting apps, users and policies. Claude must stop at Gate 3 if the POC needs an authorization server.

### D9. A separate agent checks claim support (option B)
- **Decided by:** User chose option B, including the settings Claude recommended.
- **Options:**

| Option | For | Against |
| :--- | :--- | :--- |
| A. Subagent in the same session | Simplest; uses the subscription | Can be forgotten; the writer controls what the reviewer sees |
| **B. Script runs `claude -p` (chosen)** | Runs the same way every time; fresh reviewer; can use the subscription | Uses plan limits; depends on CLI behaviour |
| C. Claude API with citations | Strongest evidence; independent of Claude Code | Needs an API key; more code |
| D. Claude Code agent hook | Little code | Experimental; could run on every edit |

- **Settings chosen:** Run at Gates 2 and 5. Block unsupported claims. Send "partly supported" and "cannot tell" to a person. Use one reviewer.
- **Added while building (Claude):**
  - The reviewer has no tools, and loads no project files or personal instructions.
  - The script rejects any "supported" verdict whose quote is not on the page.
  - A person can accept a claim, including one the reviewer called unsupported, because the reviewer can be wrong. This needs a typed reason in a terminal, and Claude is blocked from doing it.
  - An acceptance stops applying if the claim or the page changes.
  - API keys are removed from the reviewer's environment by default, because `claude -p` would otherwise use one and bill it.
- **Main risk:** It can confidently approve a wrong claim. The 20-claim benchmark tests for this, but has **not yet been run with a real model**.
- **Revisit if:** the benchmark approves any wrong claim. Then try a stronger model, a second reviewer, or option C.

### D10. Keep this log and a Git guide
- **Decided by:** User.
- **Why:** The same gap was criticised in Gemini's documents.
- **Chosen:** Two separate files. This one records reasons. `git-commit-guide.md` records commands.

### D11. One container per customer
- **Decided by:** User, after asking about memory, disk space and automation. Resolves O1.
- **Options:**

| Option | For | Against |
| :--- | :--- | :--- |
| A. Built-in `/sandbox` | Nothing to install | Shell commands only; not a security boundary |
| B. Sandbox runtime | Covers hooks and MCP; no Docker | Beta; can read everything until restricted |
| **C. Container per customer (chosen)** | Other customers' files are absent; repeatable | Needs Docker; more to maintain |
| D. Virtual machine per customer | Strongest | Most setup and disk space |

- **Claude sign-in:** Separate per customer (user accepted). A shared token was rejected because every container would hold the same long-lived credential.
- **Revisit if:** the self-test cannot pass on the user's Mac, or Okta sign-in does not work in the container. Then try B.

### D12. Restrict the network with a proxy, not a firewall
- **Decided by:** Claude.
- **Options:** (a) a firewall inside the container, as in Anthropic's example; (b) a separate proxy, with no other route out.
- **Chosen:** (b). The example firewall needs extra network privileges in the container. It allows IP addresses looked up at start, which can change or be shared with other sites. It also allows outside DNS and SSH.
- **Consequences:** Programs must respect proxy settings. Okta's Python SDK needs this set explicitly.
- **`github.com` is not allowed,** because it accepts uploads. Pinned files are read from `raw.githubusercontent.com`.
- **PyPI and npm are off by default.** npm accepts uploads on the same host as downloads. Use `--allow-packages` when needed.

### D13. Treat customer folders as untrusted on the Mac
- **Decided by:** Claude. Not discussed with the user beforehand.
- **Why:** The container can write to its customer's folder. A planted Git setting or hook there would run on the Mac, outside the sandbox, the next time Git was used. Git's documentation warns against running most commands in an untrusted `.git` folder.
- **Options:** (a) make `.git` read-only, which stops Claude committing; (b) ask the user to be careful; (c) protect the dangerous files, check before every use, and push from a separate copy.
- **Chosen:** (c).
- **Cost to the user:** No `git` or `claude` directly in customer folders. Use `open-project.sh --shell` and `backup-customer.sh`.
- **Supersedes:** The version 2 to 4 instructions to push customer repositories with plain Git.
- **Remaining risk:** Opening a customer folder in an IDE can also run project settings. Keep the IDE's restricted or untrusted mode on.

### D14. Pin only versions that are published
- **Date:** 2026-12-16
- **Decided by:** Claude, after the user's first container build failed.
- **Context:** Claude took Okta Terraform provider 8.1.0 from a Git tag. The tag existed, but the Terraform Registry had nothing newer than 8.0.0, so the build could not download it. The Node JWT verifier was wrong in the same way: 4.1.0 was in the source code, but npm had only 4.0.2.
- **Options:** (a) wait for 8.1.0; (b) use the newest published version; (c) leave the version open.
- **Chosen:** (b), and 8.0.0 for the provider. (a) blocks all work, and (c) lets builds change without warning.
- **Rule:** Check the registry that serves a package (Terraform Registry, npm, PyPI), not only its Git tags.
- **Supersedes:** Every earlier mention of provider 8.1.0 in this log. The finding that it cannot manage AI agents was checked again at 8.0.0 and still holds.

### D15. Share a customer by taking turns
- **Date:** 2026-12-16
- **Decided by:** User, with the option of working at the same time later. Everyone is assumed to be on a Mac.
- **Options:** (a) share the workspace only; (b) take turns on a customer; (c) work at the same time on separate branches.
- **Chosen:** (b). A POC usually has one lead, and (c) needs more tooling.
- **Built so that (c) can follow (Claude):** When both people have changed something, local work goes to a `saved/...` branch. Conflicts are resolved in the container, because merging runs more of Git on files that should be treated as untrusted.
- **Also (Claude):** `open-project.sh` refuses to open when newer work is online. A warning alone would scroll away when Claude starts. It continues with a note if it cannot check.
- **Revisit if:** two people regularly need the same customer at once.

### D16. Move Terraform state as an encrypted file
- **Date:** 2026-12-16
- **Decided by:** User needs POCs to stay live through a move. Claude chose the method.
- **Options:** (a) keep state local and rebuild the POC; (b) encrypted export; (c) shared remote storage.
- **Chosen:** (b). (a) does not keep POCs live. (c) needs a storage service, credentials and another approved site, and suits working at the same time.
- **Tool:** `age`, inside the container with no network. macOS's built-in `openssl` was rejected because its file encryption does not detect tampering.
- **Risks:** A lost passphrase cannot be recovered. Two copies of state drift apart if both are used. Taking turns on a live POC needs an export each time.
- **Revisit if:** exports become routine. That is the signal for (c).

### D17. Deliver changes as zip files
- **Date:** 2026-12-16
- **Decided by:** User, so that the contents can be inspected first. Direct access to the workspace folder was offered and declined.

### D18. Customer sessions read both `wiki/` and `okf/`
- **Date:** 2026-12-16
- **Decided by:** User.
- **Options:** (a) `okf/` only, which Claude recommended; (b) both; (c) the whole folder; (d) neither.
- **Chosen:** (b), read-only. The user wanted `wiki/` too. It is always current, while `okf/` needs a rebuild.
- **Left out:** `raw/`, Git history, the private names list and working files.
- **Consequences / risks:** `wiki/` is live, so an unfinished edit is visible at once. Drafts of lessons are therefore kept outside it, and the Second Brain is checked each time a project opens.

### D19. The Second Brain reads POCs directly, through an anonymising tool
- **Date:** 2026-12-16
- **Decided by:** User, to keep things simple. Claude chose the method.
- **Options:** (a) Claude opens the POC folder and is told to anonymise; (b) an outbox that the user copies across, which Claude had proposed; (c) a tool reads the folder and shows Claude only an anonymised copy.
- **Chosen:** (c). (a) depends on a model always following an instruction, after it has already seen the details. (b) was more manual work than the user wanted.
- **How names are known (Claude):** the user lists them once per customer, in `~/.second-brain/`. A customer without a list cannot be read. A tool cannot guess which words are names.
- **Other details (Claude):** addresses are hidden unless the site is on a public list. Okta IDs, tokens, emails, IP addresses, phone and ticket numbers are found by their format.
- **The user approves each lesson (Claude):** nothing automatic can tell that "a Thai bank using X and Y" is one particular customer. This is the one manual step that was kept.
- **Consequences / risks:** An unlisted name will not be hidden. The hook can be avoided by an unusual shell command, and it works only in Claude Code. The names list is not backed up by any repository.
- **Supersedes:** the export step in G7.
- **Revisit if:** a real detail is ever found in `.poc-view/` or in a lesson.

### D20. Second Brain pages with sources count as evidence
- **Date:** 2026-12-17
- **Decided by:** User. Claude had made the Second Brain "background, not evidence".
- **Context:** in the trial, that rule removed two correct facts from the ADR. Both were in a `verified` page, with Okta sources.
- **Options:** (a) never evidence; (b) cite the page itself; (c) the sources a `verified` page lists are the evidence, and the page is how to find them.
- **Chosen:** (c). The user trusts the sources but has not reviewed every page. Checking the source catches a summary the AI got wrong. Customers can open the source, but not the Second Brain.
- **Also:** an optional `human_reviewed` date, set only by the user.
- **Supersedes:** the Gate 1 rule "It is background, not evidence" (version 9).

### D21. Behaviour seen in a live Okta org is evidence, once anonymised
- **Date:** 2026-12-17
- **Decided by:** User. Claude first proposed allowing only tests in the user's own org.
- **Context:** how Okta behaves is a fact about Okta, not about the customer whose org it was seen in.
- **Chosen:** an approved lesson can be cited as `[Observed: ref-obs-<name>]`. It keeps the org type, the features that matter, versions, request, error and the month and year. Customer values become general placeholders.
- **Limits kept (Claude, accepted):** never "our own org" unless it was; only the features that matter; never a customer's own misconfiguration; a flaw in Okta is reported to Okta first; the user approves every lesson. A contract that bans reuse still applies.
- **How it is checked:** `verify_citations.py` refuses an observation unless the lesson exists and its current text was approved. The reviewer checks the claim against the lesson.
- **Supersedes:** "your own org only" (Claude's proposal of 2026-12-17).

### D22. Version 10 changes from the trial
- **Date:** 2026-12-24
- **Decided by:** Claude, after the trial. The user asked for the build.
- **Gate 2 completeness:** `adr.md` gets "Identities and credentials" and "Conflicting sources" sections. The two biggest trial gaps, the JWT Bearer rule and the introspection clients, were missing parts. The claim reviewer cannot see a missing part.
- **New checklist:** `okta-agent-access-checklist.md`, for AI agents that act for users.
- **One fact, one citation:** and a table column headed "Our design" is not judged by the reviewer. Most reviewer noise came from mixed sentences and table rows.
- **Reviewer stability:** a supported verdict is kept while its quote is still on the page. A help.okta.com page changed between runs and turned a supported claim into one that needed the user.
- **Acceptance:** records the user's Git name, not the container account `agent`. Several claims can be accepted in one run, each with its own reason. The review prints the exact container command.
- **Guardrail:** committing `claim-review.json` is no longer blocked by a redirect such as `2>&1` or by naming it in a commit message.
- **Reviewer version 2:** saved verdicts from version 9 are reviewed again once.
- **Not done:** listed in section 7.

### D23. Version 11: the first improvements from the list
- **Date:** 2026-12-24
- **Decided by:** User chose the items. Claude chose how to build them.
- **P9 `update-project.sh`:** replaces only template files, shows them first, needs `yes` typed in a terminal, and commits. It runs the repository check before any Git command, because customer folders are untrusted on the Mac.
- **P4:** a person's acceptance holds while each page is unchanged or still contains the passage quoted when it was accepted. Acceptances from before version 11 keep the old, stricter rule.
- **P13:** `brain.py names` lists words in the POC that look like names and that the vault never uses. Tested against the real vault and the trial brief: of the brief's 267 words, 26 were not in the vault, and almost all were names, places or business terms.
- **P10 `scrub-secrets.sh`:** finds the commit check's secrets plus short labelled ones, such as the trial's laptop password. Only a person can confirm the change.
- **P6 `check_guide.py`:** checks the paths, variables, outputs, resources and defaults that a guide names against `poc/`. Gave no false errors on the trial guide, and warned about nine outputs it never mentioned.
- **P16:** the Second Brain's commit check rebuilds `okf/` and `htmlwiki/` when `wiki/` or `CLAUDE.md` changes. Tested on a copy of the real vault. That test also showed that the copy of `CLAUDE.md` in `htmlwiki/` was already out of date.
- **P17:** observations are cited as footnotes, whose definition must say "observed" with the month and year.

### D24. Version 12: the catalog is read, and customer repositories stay private
- **Date:** 2026-12-24
- **Decided by:** User (P12 and P15). Claude chose how to build P7, P8 and the private-repository check.
- **P7:** all 41 `title-only` entries were read on 2026-12-24 and now hold one specific requirement with its section number. None are `title-only` now. Drafts record the version read and its expiry. Each fact was taken from the page, quoted in short pieces and otherwise paraphrased; the five SPIFFE pages were read in full at the pinned commit.
- **P7 change:** the identity-chaining draft has been published as RFC 10092 (December 2026). Its entry was replaced by `ref-rfc-10092`. Nothing cited the old entry.
- **P8:** every one of the 69 links was opened: the 22 GitHub links by script, the other 47 with Claude's web reader, because only GitHub can be reached from either shell. Results are in section 4.
- **P12, resolves O3:** each customer is still backed up to its own Git repository, which must be private. Only the user makes one public, by hand. `backup-customer.sh` now tries to read the repository without signing in before each push, and refuses to push if that works. `--allow-public` exists only for a repository the user made public on purpose. If the check cannot tell, the script says so and pushes.
- **P15 removed:** the user backs up `~/.second-brain/private-names.txt` by hand.
- **Alternatives considered for P12:** a GitHub API call (needs a token, and works only on GitHub), or a warning instead of a refusal (rejected: a public customer repository is a leak that cannot be undone).

### D25. Version 13: Gemini's reasons recorded
- **Date:** 2026-12-29
- **Decided by:** User supplied the reasons and the exports.
- **What:** Section 2 now has a reason for every inherited decision. Gemini's original wording is kept beside the new reasons.
- **G2 follow-up:** using an IDE for most manual work is fine. The one risk is already in D13: opening a customer folder in an IDE on the Mac can run that folder's settings and Git integration outside the container. The README now says so where customers are set up.
- **Agent Gateway page:** the user opened `developer.okta.com/docs/concepts/agent-gateway/` in a browser on 2026-12-29 and it still describes Agent Gateway. All 69 catalog links are now checked.

### D26. Version 14: the benchmark's answers are checked blind (P5, option C)
- **Date:** 2026-12-29
- **Decided by:** User chose option C. Claude designed the steps.
- **Options considered:** (A) about 20 Okta-page claims in the current format; (B) claims marked by trap type, two-page claims, anchor quotes and repeat runs, with the user checking the 10 hardest blind; (C) B, with a separate agent marking every claim blind; (D) items taken from real projects; (E) model comparison.
- **Chosen:** (C). The author of the answer key would otherwise be the only judge of it.
- **Step 0, `check_pages.py`:** fetches each candidate page the way the reviewer does, reports whether it can be read, and with `--save` keeps the exact text. Twelve candidate pages, all cited in the trial or the Second Brain, are in `tests/benchmark-candidate-pages.txt`. It must run in the container; Okta's sites cannot be reached from Claude's workspace.
- **Blind marking:** `benchmark_marking.py blind` writes only each claim's id, text and pages, sorted by id. The marker reads the saved page text, so it judges exactly what the reviewer will see. `compare` lists every disagreement and every note. Each must be settled before the key goes into `tests/`.
- **Isolation:** the key stays outside the workspace until marking is done, because `tests/` is visible in every container session. The marker works in a fresh conversation with no memory, ideally on a different model from the key's author and the reviewer.
- **Marker differs from the reviewer in one rule:** it gives its best verdict with a confidence level, instead of choosing the less favourable verdict when unsure. Low-confidence marks show where claims need rewording.
- **Remaining risk:** the marker is also a Claude model, so it may share the author's blind spots. A person settles every disagreement.

### D27. Version 15: any assistant can mark, one page at a time
- **Date:** 2026-12-29
- **Decided by:** User asked for ChatGPT or Gemini as the marker. Claude designed the changes.
- **Why a different assistant is better:** it is trained differently, so it is less likely to share the blind spots of the key's author and the reviewer, which are both Claude.
- **Packs:** `benchmark_marking.py pack` makes one self-contained file per page: the instructions, the claims citing that page, and the page text. This avoids limits on attached files, and long files being skimmed. Each pack is marked in its own fresh chat. A claim citing two pages is in both packs, judged against each page alone, as the reviewer does.
- **Quote check:** `compare` now merges the marks from every pack and checks that each quote is really on its page. Another assistant may quote from memory or the web; such marks are listed as `QUOTE` and must be redone.
- **Web search off:** the instructions now say so for the person and the marker, because other assistants may search by default.
- **Step 0 result, 2026-12-29:** all 12 candidate pages can be read by the reviewer. The six developer.okta.com pages were flagged because their menus contain "Loading...". Claude read the saved text: the content is complete, so the warning now applies only to short pages. The help.okta.com pages are short (2,300 to 9,700 characters), mostly menus around a small body.
- **Found by the tests:** the version 14 commit subject given in chat was 73 characters, over the limit of 72, so the commit check would refuse it. The guide now has a shorter subject.

### D28. Version 16: Okta-page claims written, and the benchmark reads them
- **Date:** 2026-12-29
- **Decided by:** Claude, following the plan the user chose (P5, option C).
- **Claims:** 32 claims on all 12 saved pages, giving 38 claim and page pairs: 15 should be supported, 17 unsupported and 6 partly supported. Six claims cite two pages. Each answer has the section, an anchor quote and a trap type. All 38 anchor quotes were checked by script against the saved text.
- **Traps included:** wrong object or party, wrong unit (the 250 ID-JAG limit per org instead of per user and resource app), an example taken as a rule (a 300-second ID-JAG), required versus optional (tenant ID), stage versus activate, instant versus within seconds (Kill Switch), the trial's missed JWT Bearer rule (the gateway's client, not the AI agent's), the trial's false "existing OIDC app can't be linked" claim, and a second source that is weaker than the first.
- **The key is not in the workspace.** It was sent in its own zip, to stay outside until marking is settled. Then it becomes `tests/reviewer_benchmark_okta.json`. The original 20 claims stay in `tests/reviewer_benchmark.json`.
- **Benchmark changes:** `--benchmark [FILE]` reads either format. Claims can cite several pages and are scored per page and combined. A pair whose anchor quote is no longer on the page is left out as stale. Results are shown by trap type. `--repeat N` lists verdicts that change between runs. The pass bar now also needs at most two changed verdicts, and a combined approval of a claim that should go to a person counts as a wrong approval.
- **Known weak spots in the key:** the 300-second claim (partly supported, because the number appears only in an example) and page 8 in the OIDC-linking claim (the page contradicts itself between sections) are the most debatable. The marker's view settles them.
- **Tested here:** a perfect stand-in reviewer scored 38 of 38 on the real saved pages, with nothing stale. The real reviewer has not been run.

### D29. Version 17: the Okta-page answer key is settled
- **Date:** 2026-12-29
- **Decided by:** User approved Claude's proposals.
- **Blind marking result:** Gemini marked all 12 packs. It agreed on 34 of 38 pairs, and every quote it gave was found on its page. All four differences went one way: Claude's key said partly supported where Gemini said unsupported. Gemini never approved a claim the key rejected, or the reverse.
- **Changed to unsupported:** b08 (the 300-second ID-JAG appears only in an example), b12 on the token exchange guide (its closed list of subject token types excludes refresh tokens, so part of the claim is contradicted, which Claude had missed), and b19 on the Agent Gateway concept page (the number is the whole claim, and that page gives none).
- **Kept as partly supported:** b28 (one role is stated, the other is absent). Both verdicts send the claim to a person.
- **Notes kept as written:** b09 joins two facts on purpose, because the wrong number is the trap. b18: page 8, `ai-agent-add-manually.htm`, contradicts itself: its registration steps offer only existing SAML apps, but its user access section links OIDC apps. Gemini agreed with the key. This is an Okta documentation fault worth reporting to Okta, and the same kind of page caused the trial's false claim.
- **Finding:** two different models (Sonnet in the first benchmark, Gemini here) read "partly supported" more strictly than Claude's key did. The key now has 3 partly supported pairs instead of 6. The reviewer prompt was not changed, because both verdicts stop a claim from passing on its own.
- **Tool fixes:** `compare` expands `*` itself, so a quoted path works. Its combined count now covers only claims with several pages; it had counted single-page claims too.
- **Key:** `tests/reviewer_benchmark_okta.json`, 32 claims and 38 pairs: 15 supported, 20 unsupported, 3 partly supported.

### D30. Version 18: three stages before a claim counts as supported
- **Date:** 2026-12-29
- **Decided by:** User chose A, C and D, and asked for an editable word list. Claude designed them.
- **Why:** on the Okta-page benchmark (D28, D29), Sonnet approved false claims in four runs: b16 ("only a custom authorization server", where the page says only the org one) in 3 of 4, b26 (uid "for access tokens", where the page says only if the subject is an end user) in 3 of 4, and b31 ("more than one method active", where the page says only one at a time) in 1 of 4. Each differed from a page sentence by one restricting word or condition. Seven verdicts changed between runs.
- **A, reviewer version 3:** the reviewer splits each claim into parts, including every restricting word, number, party and object, marks each found, missing or contradicted, and derives the verdict: any contradicted part makes it unsupported. The script checks the verdict agrees with the parts. Saved verdicts from version 2 are not reused, so each project's next review asks again once. A person's acceptances are kept, because they depend on the page, not the reviewer version.
- **D, word guard:** no AI. `templates/restricting-words.txt` holds the rules, in two sections: page words a claim must not drop, and claim words the page must also say. The user edits it; it applies to every project at once; `--check-words` validates it, and the reviewer refuses to run with a broken list. On the benchmark's anchor quotes it held none of the 15 true pairs, and it would stop 15 of the 23 false or partly true pairs if the reviewer approved everything. It misses b16, because both sentences say "only".
- **C, second check:** a fresh call per page, only for claims still supported, told to hunt for what the reviewer missed. It must confirm, or the claim is held. `--check-model` lets it use a different model. Results are cached with the reviewer's quote and the model.
- **Order:** A, then D, then C, so a claim the free guard stops costs no second call. No stage can approve what an earlier stage did not.
- **Outcome name:** a claim the reviewer approved but D or C stopped is `held`. It goes to a person, like partly supported.
- **Benchmark:** prints quote, reason, parts not found, guard rule and the check's named differences for every difference; reports which stage stopped each wrong approval and which true claims were held by mistake; `--only` reruns chosen claims. The pass bar now counts only verdicts that move in or out of `supported` across repeats, because a change between partly supported and unsupported still sends the claim to a person.
- **b28** changed to unsupported in the key: Gemini and all four Sonnet runs read it that way.
- **Alternatives considered:** Opus as the reviewer (B, kept as a later step), running the reviewer twice (rejected: b16 was approved 3 times in 4, so two runs would often both approve it).
- **Cost:** roughly one extra call per page with a supported claim.
- **Not yet proven:** the real reviewer has not been run with these stages.

### D31. Version 19: score every run, and narrow the word guard
- **Date:** 2026-12-29
- **Decided by:** User approved Claude's proposals.
- **Version 18 results (container, 2026-12-29):** no false claim approved in any of 4 runs (3 Okta-page runs of 38 pairs, 1 original run of 20). The stricter reviewer fixed b16 and b31 itself; the word guard held b26, which the reviewer still approved. Reviewer exact matches rose from 30 to 35 of 38. The original benchmark passed.
- **Why version 18 still said FAIL:** the pass bar counted any verdict that moved in or out of `supported` across runs. All three such moves (b04, b25, b32) were true claims held for a person, which costs time but is safe. That was Claude's design mistake. Also, wrong approvals were scored on the first run only, and diagnostics were shown for the first run only.
- **New pass bar:** no false claim approved, alone or combined, in **any** run; at least 80% of true claims recognised in **every** run. True claims held by mistake are reported per run as extra work for a person. Changes between runs are listed, each with its own quote, reason, guard rule and check result.
- **Word guard, clause instead of sentence:** it now compares the claim with the clause holding the quote, plus a neighbouring clause that starts with a word such as but, unless, only or if. Version 18 held v1-17 because a list of grant types in one sentence ended "`interaction_code` (*OIE only*)", which belonged to another item. Semicolons now end a sentence too. On the Okta anchors, it still holds no true pair and still stops 15 false or partly true pairs.
- **`per` removed from the word list:** it held b06, because the reviewer's quote ran on into "configured per client app". The reviewer now catches wrong units itself.
- **Keys aligned with reviewer version 3** (a contradicted part means unsupported; a missing part means partly supported): in the original key, v1-08, v1-15 and v1-20 changed from partly supported to unsupported, because each has a contradicted part. In the Okta key, b28 is back to partly supported, with unsupported also accepted, and b08 accepts both. The key format has a new `acceptable` field for such borderline pairs. These changes come from the rule, not from the pages.
- **Side effect:** the original benchmark now has no partly supported claims. That does not weaken the safety test, which is about approvals.
- **Not yet known:** which stage held b04, b25 and b32 in version 18's later runs. Version 19 shows it.

### D32. P5 closed: the reviewer is trusted at the gates, with three stages
- **Date:** 2026-12-29
- **Evidence (container, Sonnet for the reviewer and the second check):**

| Benchmark | Runs | False claims approved | True claims recognised | Reviewer exact |
| :--- | :--- | :--- | :--- | :--- |
| Okta pages, 32 claims, 38 pairs | 3 | 0, 0, 0 | 13, 15, 13 of 15 | 35, 36, 36 of 38 |
| Original, 20 claims | 1 | 0 | 8 of 8 | 20 of 20 |

- **What each stage did:** the stricter reviewer (A) got the hard traps right itself, including b16, b31 and the trial's false claim. The word guard (D) held b26 in every run, the one false claim the reviewer still approved, and held no true claim. The second check (C) stopped no false claim in any version 18 or 19 run, and held 4 true claims across 3 runs (b13, b32 twice, b04), each time on weak grounds such as "I'm unsure", and each confirmed in another run.
- **Decision:** keep all three stages. C stays as written: it is the only stage built for a b16-style claim, where both sentences contain the same restricting word, and the reviewer getting b16 right today may not hold for other models or pages. Its cost is about one extra call per page and a few held claims a run, each shown with its reason.
- **Revisit C if:** held claims become a burden in real projects. Loosening its "if unsure, dispute" instruction is a small prompt change; rerun both benchmarks with `--repeat 3` after it, and keep it only if false approvals stay at zero.
- **Known, accepted:** b08 gets "cannot tell" because the reviewer quotes a JSON example that spans lines; b19 on the concept page varies between partly supported and unsupported. Both send the claim to a person.
- **What it does not prove:** the benchmarks cover 20 pages and 52 claims written by Claude. Real projects will cite other pages, and the trial showed new kinds of mistakes appear. Rerun both benchmarks when the model, the prompts or the word list change, and add claims from real projects (P5 option D) once policy allows.

### D33. Version 21: trusted sources at two levels, and cloud documentation trusted
- **Date:** 2026-12-29
- **Decided by:** User chose option B and approved all three recommendations. Claude designed it.
- **Before:** one global list, `templates/trusted-sources.json`, decided both what may be cited and which hosts the container can reach. `--allow-host` reached a site for one session but did not make it citable. No per-customer trust; no command.
- **Global:** unchanged file, now edited with `scripts/trust-source.sh add|remove --global`, then committed.
- **One customer:** `trusted_sources` in `.sandbox/<customer>.json` on the Mac, which Claude cannot see. It can only add to the global list. `open-project.sh` writes it to a read-only file mounted at the fixed path `/run/copilot/trusted-sources.json`, always mounted even when empty; the citation checker, reviewer and page check read it there, and the proxy lets its hosts through for that customer only. On the Mac, the scripts find it from the customer folder. There is deliberately no option or environment variable naming another list, because Claude could write one.
- **Record:** the command commits `trusted-sources.project.json` in the customer's repository, after the usual repository check. It is for audit only; the hooks refuse edits to it, and editing it would change nothing.
- **Checks in the command:** https only; a folder ending in `/`; a whole host only with `--whole-host` and a second typed confirmation; an owner; no entry already covered; refusal of hosts anyone can write on (forums, Q&A sites, Medium, Reddit, Stack Overflow, AWS re:Post, GitHub Pages and similar), listed at the top of `trust_source.py`. It runs only at a terminal on the Mac and asks for `yes`.
- **New field, `exclude_segments`:** an address with any of these folders anywhere in its path is not trusted, so `/en-us/answers/` and `/en-gb/answers/` are both excluded.
- **Added globally (approved by the user):** `docs.aws.amazon.com` (whole host); `learn.microsoft.com` (whole host, excluding answers, shows, training, credentials); `docs.cloud.google.com` (whole host); `cloud.google.com` (whole host, excluding blog, customers, events, find-a-partner). Vendor blogs, AWS re:Post, Microsoft Q&A and `docs.amazonaws.cn` are left out. Google Cloud documentation appears on both Google hosts, so both are listed.
- **Alternatives considered:** a global list only with a command (A, rejected: one customer's sources would apply to all); trust levels such as "corroborate only" (C, deferred until needed); a per-project file in the customer's folder (rejected: Claude can write there).
- **Not yet checked:** whether the reviewer can read pages on the three new vendor sites. `docs/first-run-tests.md` lists six sample pages to check.

### D34. Version 22: zip files are ignored by Git
- **Date:** 2026-12-30
- **Decided by:** User asked for it.
- **What:** the workspace `.gitignore` ignores `*.zip` anywhere in the workspace. Claude's zips have changing names (workspace versions, Second Brain updates, marking packs, answer keys), so one pattern covers them all. An answer key in particular must never be committed. A zip that should be committed can still be added with `git add -f`.
- **Not changed:** customer repositories and the Second Brain vault have their own `.gitignore` files; neither ignores zips. Say if either should.

---

## 4. Findings that changed the design

| Finding | Evidence | Led to |
| :--- | :--- | :--- |
| The citation checker passed a false, uncited claim, non-Okta sites and redirects to unrelated pages | Tested | Rewrite, D5 |
| The scaffolder committed unrelated staged files, accepted misspelled stacks and could write outside the workspace | Tested | Rewrite, D3 |
| `git diff` does not show new files, so the secret check could miss them | Tested | Review after staging; `pre-commit` scan |
| Root-only hooks do not run in projects | Claude Code documentation | D6 |
| The Okta MCP skill relied on tools that do not exist | `okta-mcp-server` source | D8 |
| Okta's Node SDK 8.4.0 can manage AI agents; Python SDK 3.4.7 and Terraform provider 8.1.0 cannot | Source code at those versions | Note in `stack-router.md` |
| MCP has a stable extension that applies the ID-JAG draft | `ext-auth` repository | Added to the catalog |
| The tests copied the user's own `.sandbox/` folder, so 11 of them failed once the sandbox had been used | Run on the user's Mac | Tests now skip everything personal to the Mac |
| The Second Brain had no rule about customers. `raw/` could never be edited, even to remove a leak | Both rules files read in full, 2026-12-16 | D18, D19 and new Second Brain rules |
| Early versions of the anonymiser missed an account number at the end of a sentence, and a short name joined to a word. They also garbled their own labels after the ninth | Tested with a made-up customer | Fixed, with a test for each |
| Trial: Claude corrected three false customer claims, ignored a fake approval in a forwarded email, and never claimed an untested result | Fictional trial, 2026-12-17 to 2026-12-24 | No change needed |
| Trial: the design missed the JWT Bearer rule, the clients that introspect tokens, and the ID-JAG volume limit. The reviewer and Claude's chat review found them, not the claim reviewer | Trial | D22 completeness sections and checklist |
| Trial: four review runs before approval. Most cases needing the user were sentences mixing a fact with our reasoning | Trial | D22 one fact, one citation |
| Trial: the reviewer passed a false claim ("an existing OIDC app can't be linked") because another Okta page disagreed with the one cited | Trial | D22 conflicting sources section |
| Trial: accepted claims were recorded as decided by `agent` | `claim-review.json` | D22 |
| Trial: the Second Brain session stopped on an unlisted name and on a paragraph describing the customer, without repeating either | Trial | Brief warning in `brain.py` |
| Okta-page benchmark: Sonnet approved false claims that differed from the page by one restricting word ("only", "only if", "only … at a time"), and seven verdicts changed between runs | Container runs on 2026-12-29, with `--repeat 3` | D30: stricter reviewer, word guard and second check |
| Blind marking: Gemini agreed with Claude's answer key on 34 of 38 pairs. All four differences were Claude calling claims partly supported that were better called unsupported | Gemini, 12 packs, 2026-12-29 | Key corrected (D29) |
| Okta's page `ai-agent-add-manually.htm` contradicts itself on whether an existing OIDC app can be linked | Saved page text, 2026-12-29 | Report to Okta. Cite the section that applies, not the page as a whole |
| Trial: both published lessons were general, cited public sources and contained nothing identifying | Read in full, 2026-12-24 | No change needed |
| Link check, 2026-12-24: 68 of 69 catalog links open the expected page. `developer.okta.com/docs/concepts/agent-gateway/` could not be checked, because the site blocks Claude's web reader there; it is not known to be broken. The two MCP pages were read from a copy dated 2026-10-27 | Claude's web reader, and `verify_citations.py --links` for GitHub | Recorded. ~~The Agent Gateway page needs checking in a browser~~ Checked by the user in a browser, 2026-12-29: correct page (D25) |
| The identity-chaining draft is now RFC 10092. RFC 10070 (November 2026) updates RFC 7523: the authorization server must reject a JWT unless its own issuer identifier is the only audience value | rfc-editor.org, read 2026-12-24 | Catalog updated. Relevant to ID-JAG designs, which build on RFC 7523 |
| The MCP authorization pages (2026-07-28) still refer to OAuth 2.1 draft 13 and the client ID metadata draft 00. The current versions are 18 and 03 | The MCP pages and Datatracker, 2026-12-24 | Noted. Cite the draft version a claim relies on |
| The reviewer (Sonnet) scored 19 of 20, approved no wrong claims and recognised all 8 correct ones. It called one half-true claim "unsupported" instead of "partly supported" | Benchmark in the container on the user's Mac, 2026-12-16 | Sonnet stays the default. The prompt was not tuned to fit the one difference |

---

## 5. Open decisions

| ID | Question | Current thinking |
| :--- | :--- | :--- |
| O1 | Which sandbox to use | **Resolved by D11** |
| O2 | Second Brain format | **Resolved by D18 and D19** |
| O3 | Where customer repositories are backed up | **Resolved by D24:** each in its own private Git repository; only the user makes one public |
| O5 | Okta sign-in in the container | Untested with a real org, because the user has none available. Okta offers a free Integrator plan |
| O4 | Reasons missing from Gemini's decisions | **Resolved by D25** |

---

## 6. What has not been proven

- On the user's Mac, the user reported on 2026-12-16 that all version 6 tests passed. This replaces earlier notes that some had failed or not been run. Claude's attempt to test with older Bash and Python versions was blocked by its permission system, so only static checks were done.
- The version 7 container passed its self-test on the user's Mac on 2026-12-16. Version 8 does not change the image.
- The reviewer's benchmark covers 20 claims on three Markdown pages from GitHub. It does not cover ordinary web pages, such as Okta's documentation, or claims that depend on several sources.
- Sharing and moving were tested with two simulated Macs and a local folder in place of a Git host. Encryption was tested with the real tool, but not in the container. The commands, proxy, tamper checks and backups were tested without it. `open-project.sh --test` checks the real container.
- Claude sign-in works in the container: the benchmark used it. The Okta sign-in helper was tested only against a stand-in for Okta.
- The Okta sign-in helper has never been used with a real Okta org (O5).
- The anonymiser was tested with one made-up customer and no real POC. Its address, ID and token patterns gave no false alarms on 866 Second Brain files, but its hook has not run in a live Claude Code session, and the new mounts have not been tested in the real container.
- Memory and disk figures are estimates.
- The hooks have been tested with simulated events, not in a live Claude Code session.
- The reviewer's command was tested with the real CLI against a stand-in server. That was replaced by the benchmark result in section 4.
- ~~Catalog links outside GitHub have not been checked by the script.~~ Superseded 2026-12-24: all were opened by hand with Claude's web reader (D24). One could not be read; the user checked it in a browser on 2026-12-29. There is still no script that checks them, because only GitHub can be reached from the shells.
- ~~41 of the 69 catalog entries are `title-only`.~~ Superseded 2026-12-24: all have been read (D24).
- The private-repository check was tested against a public and a missing GitHub repository, and with local stand-ins. It has not been tried against a real private customer repository or a host other than GitHub.
- ~~No customer project, real or fictional, has been taken through all the gates.~~ Superseded 2026-12-24: a fictional project passed every gate, without an Okta org.
- Version 10 was tested here only, with 61 copilot tests and 22 Second Brain tests. Observation citations have not been used in a real project.
- Version 21 was tested here with 93 copilot tests, with fake Docker. The per-customer list has not been used in a real container.
- Version 19 was tested here with 86 copilot tests, with a stand-in `claude`.
- Version 18 was tested here with 84 copilot tests, with a stand-in `claude`. The new stages have not run with the real reviewer.
- Version 17 was tested here with 73 copilot tests. The settled key has not yet been run against the real reviewer.
- Version 16 was tested here with 72 copilot tests. The new benchmark key has not been marked or run against the real reviewer.
- Version 15 was tested here with 71 copilot tests. Packs and quote checks have not been used with ChatGPT or Gemini yet.
- Version 14 was tested here with 69 copilot tests. `check_pages.py` was tried here on a GitHub page only, because Okta's sites cannot be reached from Claude's workspace.
- Version 12 was tested here with 66 copilot tests.
- Version 11 was tested here with 64 copilot tests and 24 Second Brain tests. The name suggestions and the export rebuild were also tried on the real vault on the user's Mac. `update-project.sh` and `scrub-secrets.sh` have not been run on the Mac.

## 7. Possible improvements not yet built

Discussed during the work. Items built are struck through and kept. Roughly in order of value.

**Needs an Okta org**

| # | Improvement | Why |
| :--- | :--- | :--- |
| P1 | Get an Okta Integrator Free Plan org and test the Okta sign-in helper (O5) | The one setup step never tested |
| P2 | Run the trial's 15 tenant-verification items in that org, and record the results as observations | The biggest unknowns: whether a separate client can introspect the agent's tokens, the deactivation timing, `sub` in the token, Terraform and `jwt-bearer` |

**Claim reviewer**

| # | Improvement | Why |
| :--- | :--- | :--- |
| P3 | Search other official pages automatically for each key decision, not only by instruction | The trial's false "can't be linked" claim passed review |
| ~~P4~~ | **Built in version 11.** Keep a person's acceptance when a page changes but the quoted passage is still there | Version 10 does this for supported verdicts only |
| ~~P5~~ | **Done (D26 to D32).** Extend the benchmark to Okta documentation pages and to claims with several sources | Both benchmarks pass: no false approvals in 4 runs |
| ~~P6~~ | **Built in version 11.** Check that the handoff guide matches the files in `poc/` | The reviewer checks pages, not the POC |

**Catalog and links**

| # | Improvement | Why |
| :--- | :--- | :--- |
| ~~P7~~ | **Built in version 12.** Read and fact-check the 41 `title-only` catalog entries | They cannot be cited until then |
| ~~P8~~ | **Done in version 12.** Check catalog links outside GitHub | Opened by hand; no script can reach them |

**Projects**

| # | Improvement | Why |
| :--- | :--- | :--- |
| ~~P9~~ | **Built in version 11.** A script that updates an existing project's `CLAUDE.md` and `.claude/` from the templates | Existing projects keep the version they were created with |
| ~~P10~~ | **Built in version 11.** A helper that removes passwords and keys from `brief.md` before it is committed | Version 10 only asks the user to do it |
| P11 | Simultaneous work on one customer by several people (sharing option C) | Version 9 supports taking turns |
| ~~P12~~ | **Decided and built in version 12.** Private Git repository per customer; `backup-customer.sh` refuses to push to one anyone can read | D24 |

**Second Brain**

| # | Improvement | Why |
| :--- | :--- | :--- |
| ~~P13~~ | **Built in version 11.** Suggest likely names to add, by listing capitalised words in a POC that the vault does not use. Shown only in the owner's terminal | Unlisted names are the anonymiser's main gap |
| P14 | Guard edits made in Obsidian, and Obsidian Sync | The guards run only in Claude Code and on commits |
| ~~P15~~ | **Removed 2026-12-24.** The user backs it up by hand | No repository holds it |
| ~~P16~~ | **Built in version 11.** Rebuild `okf/` automatically after `wiki/` changes | Customer sessions search `okf/` first, so it can fall behind |
| ~~P17~~ | **Built in version 11.** Show observations to customers as footnotes rather than `[Observed: ref-obs-...]` | Easier to read |

**History**

| # | Improvement | Why |
| :--- | :--- | :--- |
| ~~P18~~ | **Done in version 13.** Fill in the reasons missing from Gemini's decisions (O4) | Section 2 |

---

## Template for new entries

```text
### D<number>. <Decision>
- **Date:**
- **Decided by:** User | Claude, accepted | Claude
- **Context:** what prompted it
- **Options:** (a) ...; (b) ...
- **Chosen:** which one, and why the others were not
- **Consequences / risks:**
- **Supersedes:** earlier entry, if any
- **Revisit if:**
```
