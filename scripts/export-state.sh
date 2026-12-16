#!/usr/bin/env bash
# Encrypt Terraform state and secrets so a live POC can move. See --help.
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/sandbox.py" export-state "$@"
