# Skill: Checklist for AI Agents Acting for Users

## When to Use
Read in Gate 2 whenever an AI agent calls APIs on a user's behalf through Okta (Cross App Access, ID-JAG or token exchange). Each item below was missed at least once in a trial. Every item is a question to answer in `adr.md`, not a fact to cite. Read the pages named and cite them, never this file.

## Checks

1. **Which client does what.** Name the client that signs the user in, the client the ID token is issued to (its `aud`), and the client that performs each token exchange. A manually registered agent and its linked OIDC app can share one client ID, or not, depending on how the app was created. Read Okta's guide for the registration type you use, such as "Secure Databricks with AI agent token exchange" for manual registration.
2. **Linking an existing app.** Okta's pages describe this differently. Read both the manual registration page and "Requesting app settings for Cross App Access" before deciding, and record the difference under Conflicting Sources.
3. **The JWT Bearer rule.** Each custom authorization server that redeems ID-JAGs needs an access policy rule that enables the JWT Bearer grant and allows the agent as a client. Check whether your Terraform provider version documents `urn:ietf:params:oauth:grant-type:jwt-bearer` for `grant_type_whitelist`. If it does not, add the rule in the runbook and mark the Terraform option `[REQUIRES TENANT VERIFICATION]`.
4. **Revocation faster than the minimum token lifetime.** If access must end sooner than the shortest access token Okta allows, resource servers must introspect. Split the time between Okta and the server's cache, and test both parts and the total.
5. **Introspection needs a client.** `/introspect` requires client authentication. Give each resource server its own client, with a public/private key, outside the access policy client lists. Whether it may introspect tokens issued to the agent is `[REQUIRES TENANT VERIFICATION]` until tested.
6. **ID-JAG volume.** Read Okta's current limit for XAA as part of SSO, then calculate how many ID-JAGs one user generates per resource app per month at the chosen token lifetime. Ask the customer about their entitlement before approval.
7. **Token storage.** Say where the agent keeps refresh tokens and private keys, and how they are protected.
8. **Retiring old clients.** If an existing client is replaced, find out what else uses it before deactivating it, because deactivation revokes its tokens.
