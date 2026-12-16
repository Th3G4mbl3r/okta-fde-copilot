#!/usr/bin/env bash
# List what would be left behind on this Mac. Changes nothing. See --help.
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/sandbox.py" move-check "$@"
