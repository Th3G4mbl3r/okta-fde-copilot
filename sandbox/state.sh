#!/usr/bin/env bash
# Encrypts or decrypts files that Git ignores. Runs with no network access.
# 'age' asks for the passphrase itself, so it never reaches a script or log.
set -euo pipefail
umask 077
case "${1:-}" in
  export)
    tar -C /in --null --verbatim-files-from --no-recursion -T /run/copilot/files -cf - | age --encrypt --passphrase -o /out/export.part
    mv /out/export.part /out/export.age
    ;;
  import)
    age --decrypt -o /tmp/files.tar /run/copilot/export.age
    tar -C /out --no-same-owner --no-same-permissions -xf /tmp/files.tar
    ;;
  *) echo "usage: state.sh export|import" >&2; exit 1 ;;
esac
