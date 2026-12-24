#!/usr/bin/env python3
"""Remove passwords, keys and tokens from a customer brief or notes before committing.

  scripts/scrub-secrets.sh <file>          show what would be removed, then ask
  scripts/scrub-secrets.sh --check <file>  only report; exit 1 if anything is found

Each secret is replaced with <REMOVED>. Only a person in a terminal can
confirm the change, so Claude can report findings but not edit the file.
It finds the same secrets as the commit check, plus short labelled ones such
as "password: tulip-482". It cannot find a secret with no label. Read the file
yourself as well. Standard library only, Python 3.9+.
"""

import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("copilot_hooks", ROOT / ".claude" / "hooks" / "copilot_hooks.py")
hooks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hooks)

LABELLED = re.compile(
    r"(?i)\b(?:password|passwd|passcode|passphrase|pin|secret|client[ _-]?secret|api[ _-]?(?:key|token)|access[ _-]?token|"
    r"refresh[ _-]?token|bearer|ssws)\b[^\n:=]{0,25}?(?:[:=]|\bis\b)\s*[`'\"*]*([^\s`'\"*,;]{6,})")


def is_value(text):
    """A real secret has a digit or symbol. 'the token is rejected' does not."""
    text = text.rstrip(".,!?:;)")
    return len(text) >= 6 and bool(re.search(r"\d|[^A-Za-z0-9]", text)) and not hooks.PLACEHOLDER.search(text) and not text.startswith("<")


def findings(text):
    spans = []
    for _name, pattern in hooks.SECRET_PATTERNS:
        spans += [m.span() for m in pattern.finditer(text)]
    spans += [m.span(1) for m in hooks.ASSIGNED_SECRET.finditer(text) if is_value(m.group(1))]
    for match in LABELLED.finditer(text):
        value = match.group(1).rstrip(".,!?:;)")
        if is_value(value):
            spans.append((match.start(1), match.start(1) + len(value)))
    merged = []
    for start, end in sorted(set(spans)):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def main(argv):
    check = "--check" in argv
    args = [a for a in argv if a != "--check"]
    if len(args) != 1 or not Path(args[0]).is_file():
        print(__doc__)
        return 2
    path = Path(args[0])
    text = path.read_text(encoding="utf-8")
    spans = findings(text)
    if not spans:
        print("No labelled secrets found in %s. Read it yourself as well." % path)
        return 0
    for start, end in spans:
        value = text[start:end]
        print("line %d: %s…%s (%d characters)" % (text.count("\n", 0, start) + 1, value[:2], value[-1:], len(value)))
    if check:
        return 1
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("Only a person can confirm this. Run it in your own terminal.")
        return 1
    if input("Replace these with <REMOVED>? Type 'yes': ").strip() != "yes":
        print("Nothing changed.")
        return 1
    for start, end in reversed(spans):
        text = text[:start] + "<REMOVED>" + text[end:]
    path.write_text(text, encoding="utf-8")
    print("Done. Change any of these that were real, because they may already be in chats or email.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
