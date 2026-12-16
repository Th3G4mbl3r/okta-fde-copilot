#!/usr/bin/env bash
# Bring in a colleague's commits. See --help.
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/sandbox.py" sync "$@"
