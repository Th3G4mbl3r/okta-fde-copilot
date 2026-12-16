# One shared image for every customer. It contains no customer data.
# scripts/open-project.sh builds it, and rebuilds it when this folder changes.
#
# The Python and uv digests are the ones pinned in okta-mcp-server 1.1.8.
FROM ghcr.io/astral-sh/uv:0.11.31@sha256:ecd4de2f060c64bea0ff8ecb182ddf46ba3fcccdc8a60cfdbaf20d1a047d7437 AS uv
FROM hashicorp/terraform:1.17.3 AS terraform

# Keep the Okta provider in the image, so containers need no Terraform downloads.
FROM terraform AS provider
WORKDIR /mirror
COPY provider.tf .
# Both Mac types, so a colleague's Terraform lock file works on either.
RUN terraform providers mirror -platform=linux_arm64 -platform=linux_amd64 /opt/terraform-providers

FROM node:24.24.0-bookworm-slim AS node
RUN npm install -g @anthropic-ai/claude-code@2.1.345 && claude --version

FROM python:3.13-slim@sha256:6771159cd4fa5d9bba1258caf0b82e6b73458c694d178ad97c5e925c2d0e1a91
RUN apt-get update \
 && apt-get install -y --no-install-recommends age bash ca-certificates curl git jq less libstdc++6 procps ripgrep \
 && rm -rf /var/lib/apt/lists/*
COPY --from=uv /uv /uvx /usr/local/bin/
COPY --from=terraform /bin/terraform /usr/local/bin/terraform
COPY --from=provider /opt/terraform-providers /opt/terraform-providers
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx
# Use the CLI's own declared entry point rather than guessing its file name.
RUN node -e 'const p="/usr/local/lib/node_modules/@anthropic-ai/claude-code/";const b=require(p+"package.json").bin;require("fs").symlinkSync(p+(b.claude||b),"/usr/local/bin/claude")' \
 && claude --version && terraform version && npm --version

ENV UV_TOOL_DIR=/opt/uv-tools UV_TOOL_BIN_DIR=/usr/local/bin UV_PYTHON_DOWNLOADS=never
RUN uv tool install --python 3.13 okta-mcp-server==1.1.8

COPY egress_proxy.py okta_login.py start.sh self_test.sh state.sh provider.tf terraformrc /opt/copilot/
RUN useradd --uid 1000 --create-home --shell /bin/bash agent \
 && mkdir -p /state /workspace/customers \
 && chown agent:agent /state \
 && chmod -R a+rX /opt && chmod a+rx /opt/copilot/*.sh
USER agent
WORKDIR /workspace
CMD ["/opt/copilot/start.sh"]
