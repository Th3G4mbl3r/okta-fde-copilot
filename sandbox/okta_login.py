"""Sign in to Okta before Claude starts, so the sign-in link is visible.

Uses okta-mcp-server's own code, with its cached token, refresh token and
device sign-in, so the server finds a ready token. Run with that tool's Python.
"""

import asyncio
import json
import os
import sys

from loguru import logger

config = json.load(open(sys.argv[1], encoding="utf-8"))["mcpServers"]["okta-mcp-server"]["env"]
os.environ.update(config)
logger.remove()
# Show only the sign-in link and code, plus problems.
logger.add(sys.stderr, format="{message}", level="INFO",
           filter=lambda r: r["level"].no >= 30 or r["message"].startswith(("Authentication URL", "User code")))

from okta_mcp_server.utils.auth.auth_manager import OktaAuthManager  # noqa: E402

print("Okta: checking sign-in for %s" % config["OKTA_ORG_URL"], flush=True)
print("If a link appears, open it in your browser and confirm the code matches.", flush=True)
sys.exit(0 if asyncio.run(OktaAuthManager().is_valid_token()) else 1)
