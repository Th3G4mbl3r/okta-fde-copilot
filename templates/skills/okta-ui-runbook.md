# Skill: Okta Admin Console UI Runbook Builder

## When to Use
Invoke when the customer prefers manual Admin Console configuration or when an Early Access / beta Okta AI feature lacks Terraform/API coverage.

## Execution Rules
1. **Exact Navigation Paths:** Write every step using explicit Okta Admin Console navigation paths per `https://help.okta.com` (e.g., **Applications > Applications > Create App Integration > OIDC - OpenID Connect**).
2. **Field-by-Field Tables:** For every screen, provide a Markdown table listing `UI Field Label`, `Exact Value to Enter`, and `Why / Reference Citation`.
3. **Verification Checkpoints:** End each section with a concrete verification step (e.g., inspecting the decoded JWT payload at `/v1/introspect` or checking System Log event types) so the customer knows the UI step succeeded.
