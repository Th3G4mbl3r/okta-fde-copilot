# Skill: Okta Terraform POC Builder

## When to Use
Invoke when `discovery.md` specifies `terraform` as the primary or partial provisioning stack.

## Execution Rules
1. **Provider Check:** Verify the latest `okta/okta` Terraform Registry documentation (`https://registry.terraform.io/providers/okta/okta/latest/docs`) for resource availability before writing `.tf` files. If an Okta AI feature (e.g., a new Agent Gateway or XAA policy setting) is not yet supported by a native Terraform resource, use a REST API fallback or flag that specific step for `okta-ui-runbook.md`.
2. **Standard File Structure (`./poc/terraform/`):**
   - `versions.tf` (Terraform >= 1.6, `okta/okta` provider version constraint)
   - `variables.tf` (`org_name`, `base_url`, `api_token` marked `sensitive = true`)
   - `main.tf` (Authorization servers, scopes, claims, OAuth/OIDC apps, policies)
   - `outputs.tf` (Client IDs, issuer URIs, audience values needed by the AI agent)
   - `terraform.tfvars.example` (Placeholder values only)
3. **Validation:** Run `terraform init -backend=false`, `terraform fmt -check -recursive` and `terraform validate` before marking Gate 3 complete. These check syntax and provider schema, not behaviour in a tenant. Never run `terraform apply` without the user's explicit confirmation of the target org.
4. **Citations:** Pages under `registry.terraform.io/providers/okta/okta/` are trusted sources. Log the ones you use in `references.json`.
5. **Policy Rules Created by Hand:** if a runbook step adds an access policy rule that Terraform may manage later, say in `poc/README.md` that the rule must be imported or deleted before Terraform manages it, or Terraform creates a duplicate.
6. **Introspection Clients:** an `okta_app_oauth` of type `service` with `private_key_jwt` takes only public key values as variables. Never put a private key in a variable or `terraform.tfvars`.
7. **In the Container:** Okta provider 8.0.0 is built in, so pin `version = "8.0.0"`. Another version needs `sandbox/provider.tf` updated on the user's Mac.
