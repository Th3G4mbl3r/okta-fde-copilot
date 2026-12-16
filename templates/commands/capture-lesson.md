# Workflow: Capture Lesson / Reading to Second Brain

## Purpose
Extract reusable Okta AI IAM knowledge from the current customer POC, debugging session, or external reading/research article, and format it cleanly for integration into the user's existing Second Brain system.

## Step 1: Identify Input Source
Determine what is being captured from the current context (or ask the user if unclear):
- **Type A — Post-POC Lesson / Edge Case:** Extracted from `./adr.md`, `./poc/`, or troubleshooting logs in a customer workspace.
- **Type B — Reading / Research Synthesis:** Extracted from an article, Okta release note, blog post, or IETF RFC shared by the user.
- **Type C — Reusable Blueprint:** A generalized Terraform, SDK, or policy pattern proven in a POC.

## Step 2: Strip Customer-Specific Data
- Draft the note without customer details, then show the full text to the user. Save it only after they confirm that nothing identifies the customer.
- Remove all customer names, tenant URLs, client IDs, internal project codenames, and proprietary business details. Generalize the scenario (e.g., *"Enterprise customer with multi-agent LangGraph workflow"*).

## Step 3: Verify Citations
- Ensure every technical claim in the note retains its verified official URL on a host listed in `<COPILOT_ROOT>/templates/trusted-sources.json`. Label Internet-Drafts as drafts.

## Step 4: Generate Standardized Second Brain Note
Output a self-contained Markdown file using the schema below (to be aligned with your Second Brain's exact YAML frontmatter & folder taxonomy). Ask the user where in their Second Brain directory to write the file (or write to their designated Second Brain inbox folder if configured):

```markdown
---
title: "<Concise, Searchable Title>"
date: YYYY-MM-DD
category: "<okta-ai-standards | implementation-pattern | troubleshooting-gotcha | reading-note>"
okta_features:
  - "<e.g., cross-app-access, id-jag, okta-agent-gateway, cimd, oauth-2.1>"
provisioning_stacks:
  - "<e.g., terraform, sdk-python, admin-api, ui-runbook>"
source_urls:
  - "<https://developer.okta.com/...>"
status: draft # Change to verified only after the user has checked the note
---

# <Concise, Searchable Title>

## Context / Problem
<1-3 sentences describing the architectural problem, requirement, or research topic.>

## Core Takeaway / Pattern
<Clear, actionable explanation of how Okta handles this and the exact logic or configuration required.>

## Gotchas & Edge Cases
- <Specific pitfall, tenant feature-flag dependency, or API quirk discovered.>

## Minimal Reference Snippet (If Applicable)
```<hcl|python|json|bash>
# Clean, generalized snippet
```

## Verified References
- [<Source Title>](<URL>) — <One-line note on what this source proves>
```

## Step 5: Confirm Integration
- After saving the note, summarize in 2 bullet points: (1) where the note was saved, and (2) which tags/topics link it to existing notes in the Second Brain.
