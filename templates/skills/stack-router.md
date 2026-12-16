# Skill: Provisioning Stack Router

## Purpose
Deterministically select and load only the provisioning skill file(s) required for the current project, preventing cross-stack syntax contamination (e.g., Terraform HCL bleeding into Python SDK or UI runbook projects).

## Routing Procedure
1. Read `./discovery.md` and extract the `provisioning_stack` value from its YAML frontmatter (or Configuration section).
2. If `provisioning_stack` is missing, `tbd`, `[]`, or not in the table below, **halt Gate 3** and ask the user which stack(s) to target.
3. Resolve `<COPILOT_ROOT>` via `$OKTA_COPILOT_ROOT` or by locating `.copilot-root` in ancestor directories.
4. Load **only** the matching skill file(s) from `<COPILOT_ROOT>/templates/skills/`:

| `provisioning_stack` Token | Skill File to Load | Primary Output Location |
| :--- | :--- | :--- |
| `terraform` | `okta-terraform.md` | `./poc/terraform/` |
| `sdk-python` | `okta-sdk-api.md` | `./poc/setup/` & `./poc/agent-app/` |
| `sdk-node` | `okta-sdk-api.md` | `./poc/setup/` & `./poc/agent-app/` |
| `admin-api` | `okta-sdk-api.md` | `./poc/setup/` & `./poc/agent-app/` |
| `okta-mcp` | `okta-mcp-ops.md` | `./poc/mcp-operations-log.md` |
| `ui-runbook` | `okta-ui-runbook.md` | `./poc/ui-runbook.md` |

5. **`okta-mcp` Alone:** If it is the only stack and the POC needs an authorization server, scopes, claims or token exchange, **halt Gate 3** and ask the user which second stack to add. `okta-mcp-server` has no tools for these.
6. **AI Agent Coverage (checked 2026-12-15, recheck before relying on it):** Okta Node SDK 8.4.0 can register AI agents and manage their connections. Python SDK 3.4.7 and Terraform provider 8.1.0 cannot. No Agent Gateway API was found in any of the three. Use `admin-api` or `ui-runbook` for anything missing.
7. **Hybrid Stacks:** When `provisioning_stack` contains multiple tokens (e.g., `["terraform", "ui-runbook"]`), load each corresponding skill and explicitly partition Gate 3 deliverables into automated IaC/code vs. manual Admin Console steps.
