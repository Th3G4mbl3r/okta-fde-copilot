---
customer: "{{CUSTOMER}}"
project_slug: "{{PROJECT}}"
project_name: "{{PROJECT}}"
created_date: "{{DATE}}"
status: "discovery"
# Options: terraform | sdk-python | sdk-node | admin-api | okta-mcp | ui-runbook
provisioning_stack: {{STACKS}}
okta_tenant:
  org_type: "<Workforce | Customer Identity (OIE) | Demo>"
  base_domain: "<oktapreview.com | okta.com>"
  ea_features_enabled: []
ai_architecture:
  agent_framework: "<e.g., LangGraph, CrewAI, Claude Agent SDK, Custom MCP>"
  protocols_in_scope:
    - "<e.g., Cross App Access (XAA), ID-JAG, CIMD, Okta Agent Gateway, MCP Auth, SPIFFE JWT-SVID>"
---

# Discovery & Requirements: {{PROJECT}}

## 1. Customer Business Goal & Use Case
- **Problem Statement:** 
- **Target AI Workflow:** (e.g., Human-in-the-loop assistant, autonomous background agent, multi-agent orchestration)
- **Downstream Resources / APIs Accessed:** 

## 2. Identity & Security Requirements
- **Delegation Model:** (User-delegated / On-Behalf-Of vs. Autonomous Workload Identity)
- **Token Exchange & Scope Granularity:** 
- **Compliance / Audit Requirements:** (e.g., Okta System Log attribution for both user and agent)

## 3. Environment & Provisioning Constraints
- **Selected Provisioning Stack:** (Must match `provisioning_stack` in YAML header above)
- **Customer Runtime / Language:** 
- **Out-of-Scope / Constraints:** 

## 4. Prior Art from Second Brain
- *Pages read during Gate 1, and what each one changed (or "not available"):*
