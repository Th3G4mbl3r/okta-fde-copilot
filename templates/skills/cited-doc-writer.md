# Skill: Citation-Enforced Customer Handoff Documentation

## When to Use
Invoke in Gate 4 after `./poc/` is built and validated.

## Execution Rules
1. **Source of Truth:** Base `./handoff-guide.md` strictly on `./adr.md`, `./references.json`, and the actual files inside `./poc/`. Never describe a setting that differs from what is in `./poc/`.
2. **Required Document Structure (`./handoff-guide.md`):**
   - **1. Executive Summary & Architecture Overview** (What problem this solves and high-level sequence diagram of the Okta AI auth flow)
   - **2. Design Decisions & Rationale** (Table: Customer Requirement | Okta Feature or Standard | Our design | Citation)
   - **3. Prerequisites & Environment Setup** (Okta tenant SKU/feature flags required, CLI/SDK versions)
   - **4. Step-by-Step Implementation Guide** (Tailored to the project's `provisioning_stack`)
   - **5. End-to-End Verification & Expected Token/Log Output** (How to test and what success looks like in Okta System Log)
   - **6. Reference Index** (Complete list of cited official URLs)
3. **Always Cover:** where each component stores its tokens and refresh tokens, and how they are protected; which Okta System Log events show each step, or say plainly that this was not checked; and every `[REQUIRES TENANT VERIFICATION]` item, listed near the top.
4. **Facts and Design Apart:** one cited fact per sentence or bullet. In section 2, put the Okta feature and its citation in their own columns, and head the design column "Our design".
5. **Zero Orphan Claims:** Every architectural assertion and configuration step must link to an entry in `./references.json`, in the same paragraph, bullet or table row.
6. **Drafts Are Labelled:** Say "draft" wherever an Internet-Draft is cited, and give the version checked.
7. **Example URLs and Tokens:** Put tenant URLs in code formatting. Shorten example tokens (`eyJ...`), because complete ones are blocked as secrets.
8. **Observations:** cite them as `[Observed: ref-obs-<name>]` and say in words that the behaviour was seen in a live Okta org, with the month and year. List them in the reference index under "Observations". Never say where or for whom.
9. **Finish with the Audit:** Run the Gate 5 claim review as described in the project `CLAUDE.md`.
