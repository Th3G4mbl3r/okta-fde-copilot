#!/usr/bin/env bash
# Set up a customer from its private repository. See --help.
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/sandbox.py" restore "$@"
