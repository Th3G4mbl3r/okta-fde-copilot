#!/usr/bin/env bash
# Remove passwords, keys and tokens from a brief or notes. See --help.
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/scrub_secrets.py" "$@"
