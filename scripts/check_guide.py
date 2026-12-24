#!/usr/bin/env python3
"""Check that a handoff guide matches the files in poc/.

  python3 check_guide.py <handoff-guide.md> <poc folder>

The claim review checks the guide against web pages. This checks it against
the POC itself:
  - every poc/ path the guide names exists
  - every Terraform variable, output or resource the guide names exists
    (var.x, TF_VAR_x, a name on a line that says "variable" or "output",
    or a resource address such as okta_auth_server.claims)
  - a value the guide gives as `name = value` matches the variable's default
  - a name that is nearly, but not exactly, a POC name is reported
  - variables and outputs the guide never mentions are listed as warnings
Exit 1 on an error. Standard library only, Python 3.9+.
"""

import difflib
import re
import sys
from pathlib import Path


def declared(poc):
    names = {"variable": {}, "output": set(), "resource": set(), "env": set()}
    for path in poc.rglob("*"):
        if not path.is_file() or ".terraform" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if path.suffix == ".tf":
            for match in re.finditer(r'(?ms)^variable\s+"([^"]+)"\s*\{(.*?)^\}', text):
                default = re.search(r"(?m)^\s*default\s*=\s*(.+?)\s*$", match.group(2))
                names["variable"][match.group(1)] = default.group(1).strip('"') if default else None
            names["output"] |= set(re.findall(r'(?m)^output\s+"([^"]+)"', text))
            names["resource"] |= {"%s.%s" % m for m in re.findall(r'(?m)^(?:resource|data)\s+"([^"]+)"\s+"([^"]+)"', text)}
        if path.name.endswith((".env.example", ".env.sample")):
            names["env"] |= set(re.findall(r"(?m)^\s*([A-Z][A-Z0-9_]*)\s*=", text))
    return names


def main(argv):
    if len(argv) != 2 or not Path(argv[0]).is_file() or not Path(argv[1]).is_dir():
        print(__doc__)
        return 2
    guide, poc = Path(argv[0]), Path(argv[1])
    project = poc.parent
    names = declared(poc)
    known = set(names["variable"]) | names["output"] | names["resource"] | names["env"]
    errors, mentioned = [], set()
    text = re.sub(r"(?ms)^```.*?^```", lambda m: "\n" * m.group(0).count("\n"), guide.read_text(encoding="utf-8"))
    for number, line in enumerate(text.splitlines(), 1):
        for token in re.findall(r"`([^`\n]+)`", line):
            token = token.strip()
            path = re.match(r"(poc/[^\s:]+?)/?$", token)
            if path:
                if not (project / path.group(1)).exists():
                    errors.append("line %d: %s does not exist" % (number, path.group(1)))
                continue
            assign = re.fullmatch(r"([a-z][a-z0-9_]*)\s*=\s*(.+)", token)
            name = re.sub(r"^(?:var\.|TF_VAR_)", "", assign.group(1) if assign else token)
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(?:\.[a-z0-9_]+)?", name):
                continue
            mentioned.add(name)
            if name in known:
                if assign and name in names["variable"] and names["variable"][name] is not None:
                    if assign.group(2).strip().strip('"') != names["variable"][name]:
                        errors.append("line %d: the guide says %s = %s, but its default is %s" % (number, name, assign.group(2), names["variable"][name]))
                continue
            kind = ("variable" if token.startswith(("var.", "TF_VAR_")) or re.search(r"(?i)\bvariables?\b", line) else
                    "output" if re.search(r"(?i)\boutputs?\b", line) else
                    "resource" if re.fullmatch(r"okta_[a-z0-9_]+\.[a-z0-9_]+", name) else None)
            close = difflib.get_close_matches(name, known, n=1, cutoff=0.85)
            if kind and ("_" in name or token.startswith(("var.", "TF_VAR_"))):
                errors.append("line %d: %s `%s` is not in poc/%s" % (number, kind, name, " (did you mean %s?)" % close[0] if close else ""))
            elif close and "_" in name:
                errors.append("line %d: `%s` is not in poc/. Did you mean `%s`?" % (number, name, close[0]))
    for error in errors:
        print("ERROR: " + error)
    for name in sorted(set(names["variable"]) | names["output"]):
        if name not in mentioned and name not in ("api_token", "org_name", "base_url"):
            print("WARN:  %s is in poc/ but not in the guide" % name)
    print("%s: %d error(s)" % ("FAIL" if errors else "PASS", len(errors)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
