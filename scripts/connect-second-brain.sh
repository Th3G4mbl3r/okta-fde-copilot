#!/usr/bin/env bash
# Connect the Second Brain folder to customer sessions. See --help.
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/sandbox.py" connect-second-brain "$@"
