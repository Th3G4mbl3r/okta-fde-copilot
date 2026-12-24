# Workflow: Capture Lesson

Record what this POC taught, so that the Second Brain can turn it into a general lesson later.

You cannot write to the Second Brain from here. It is mounted read-only, and the owner reviews every lesson. The Second Brain reads this project through a tool that hides names, addresses, IDs and tokens.

## Steps

1. Find lessons in `./adr.md`, `./poc/`, test results and this session: unexpected behaviour, undocumented limits, approaches that failed, and patterns that worked.
2. Check `/second-brain/wiki` first. Leave out what it already says. If a lesson contradicts a page there, name the page.
3. Add each one to `./lessons.md`, using the format below. Do not delete earlier entries. Mark a replaced one as superseded.
4. Write in general terms where you can. This makes a leak less likely if the tool misses something. Never write secrets.
5. Commit `lessons.md` as usual.
6. Tell the user:
   - which names appear in this project and may not be on their private list yet, such as people, products and codenames
   - to start Claude Code in the Second Brain folder and ask it to "read the lessons from a customer POC"

## Format

```markdown
## <Short technical title>
- **Date:** YYYY-MM-DD
- **Situation:** <the technical conditions that matter>
- **What happened:** <observed behaviour, with the test that showed it>
- **Lesson:** <what to do next time>
- **Public source:** <URL on a host in trusted-sources.json, or "none found">
- **Status:** confirmed by test | observed once | unexplained
```

If the lesson records how Okta behaved in a live org, also add:

```markdown
- **Org:** preview or production, Identity Engine or Classic, and the Okta release if known
- **Features that matter:** only those that affect the behaviour
- **Versions:** SDKs, providers and tools, with exact versions
- **Request and response:** with values replaced by general placeholders, such as `<okta-domain>`, `<client-id>` and `<auth-server-id>`. Keep the grant type, parameters, error codes and messages exactly
- **Seen:** how many times, and whether it was reproduced
```

Never include a customer's own misconfiguration or security weakness. Okta's behaviour can go in. If the behaviour looks like a flaw in Okta itself, tell the user, so that it can be reported to Okta first.

Reading notes and research that are not about a customer belong in the Second Brain itself. Ask the user to add those there.
