# Skill: Okta SDK & Admin API POC Builder

## When to Use
Invoke when `discovery.md` specifies `sdk-python`, `sdk-node`, or `admin-api`.

## Execution Rules
1. **Language Alignment:** Match the customer's AI application runtime (e.g., Python for LangGraph/CrewAI/FastAPI agents, TypeScript/Node for Vercel AI SDK/MCP servers).
2. **Separation of Concerns (`./poc/`):**
   - `./poc/setup/` — Idempotent scripts using Okta Admin APIs (`https://developer.okta.com/docs/api/`) or Management SDKs to provision the OAuth client, custom authorization server, scopes, and token-exchange/XAA policies.
   - `./poc/agent-app/` — Minimal, runnable reference implementation demonstrating the runtime token flow (e.g., OIDC + PKCE, ID-JAG token exchange, CIMD registration, or MCP server token validation).
   - `./poc/.env.example` — All required environment variables documented with comments.
3. **Inline Code Citations:** Add comments directly above non-obvious API payloads or OAuth parameters referencing the exact `references.json` ID and URL.
4. **Validation:** Before marking Gate 3 complete:
   - Check syntax (`python3 -m compileall -q poc` or `node --check <file>`; `npx tsc --noEmit` for TypeScript).
   - Include automated tests that need no tenant. Cover token validation failures: wrong audience, wrong issuer, expired token and missing scope.
   - Run setup scripts against a tenant only after the user confirms the org URL. Run them twice to prove they are idempotent.
   - Mark anything not tested against a tenant `[REQUIRES TENANT VERIFICATION]`.
5. **In the Container:** Installing packages needs `--allow-packages`. All traffic goes through the proxy in `HTTPS_PROXY`. Okta's Node SDK reads that variable. The Python SDK does not, so set its `proxy` configuration from the variable when it is present.
