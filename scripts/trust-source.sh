#!/usr/bin/env bash
# Add, list or remove trusted sources, globally or for one customer. See --help.
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/trust_source.py" "$@"
