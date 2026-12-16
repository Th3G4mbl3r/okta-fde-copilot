#!/usr/bin/env bash
# Back up a customer repository without running Git inside it. See --help.
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/sandbox.py" backup "$@"
