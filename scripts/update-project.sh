#!/usr/bin/env bash
# Bring existing customer projects up to the current rules. See --help.
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/update_project.py" "$@"
