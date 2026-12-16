# Skill: Okta MCP Server Prototyping & Inspection

## When to Use
Invoke when `discovery.md` specifies `okta-mcp` for inspecting an existing demo org or executing live configuration steps through the Okta MCP Server.

## Execution Rules
1. **Read-Before-Write:** Always query existing applications, groups and policies via Okta MCP read tools before creating or modifying objects.
2. **Human-in-the-Loop Confirmation:** Before invoking any mutating Okta MCP tool (create, update, delete, assign), print the exact payload and target tenant org URL and ask the user for explicit confirmation.
3. **Reproducibility Log:** Every change executed via Okta MCP must also be recorded in `./poc/mcp-operations-log.md` with exact parameters so the customer can replicate it in their own environment.
4. **Authorization Servers Are Not Covered:** `okta-mcp-server` 1.1.8 has no tools for authorization servers. Use the Admin API, Terraform or a UI runbook for them, and add that stack to `discovery.md`.
5. **Read-Only by Default:** The example configs request only `.read` scopes, so write tools are not loaded. If the user wants live changes, ask them to add the specific `.manage` scope for a demo org, and remove it afterwards.
6. **One Tenant Per Customer:** Keep the MCP config in the project's `.mcp.json`, which Git ignores. Confirm the org URL belongs to this customer before the first call.
7. **Pinned Version:** Keep the server version pinned. Read Okta's changelog before raising it.
