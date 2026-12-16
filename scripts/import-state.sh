#!/usr/bin/env bash
# Open an encrypted export on this Mac. See --help.
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/sandbox.py" import-state "$@"
