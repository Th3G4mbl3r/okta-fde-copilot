#!/usr/bin/env bash
# Open a project in its customer's container. See --help.
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/sandbox.py" open "$@"
