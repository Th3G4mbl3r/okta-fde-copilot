# Skill: Citation-Enforced Customer Handoff Documentation

## When to Use
Invoke in Gate 4 after `./poc/` is built and validated.

## Execution Rules
1. **Source of Truth:** Base `./handoff-guide.md` strictly on `./adr.md`, `./references.json`, and the actual files inside `./poc/`. Never describe a setting that differs from what is in `./poc/`.
2. **Required Document Structure (`./handoff-guide.md`):**
   - **1. Executive Summary & Architecture Overview** (What problem this solves and high-level sequence diagram of the Okta AI auth flow)
   - **2. Design Decisions & Rationale** (Table mapping Customer Requirement -> Okta Feature/Standard -> Architectural Logic -> Official Citation Link)
   - **3. Prerequisites & Environment Setup** (Okta tenant SKU/feature flags required, CLI/SDK versions)
   - **4. Step-by-Step Implementation Guide** (Tailored to the project's `provisioning_stack`)
   - **5. End-to-End Verification & Expected Token/Log Output** (How to test and what success looks like in Okta System Log)
   - **6. Reference Index** (Complete list of cited official URLs)
3. **Zero Orphan Claims:** Every architectural assertion and configuration step must link to an entry in `./references.json`, in the same paragraph, bullet or table row.
4. **Drafts Are Labelled:** Say "draft" wherever an Internet-Draft is cited, and give the version checked.
5. **Example URLs and Tokens:** Put tenant URLs in code formatting. Shorten example tokens (`eyJ...`), because complete ones are blocked as secrets.
6. **Finish with the Audit:** Run Gate 5, including `--review`, as described in the project `CLAUDE.md`.
