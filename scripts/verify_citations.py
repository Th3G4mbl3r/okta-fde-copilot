#!/usr/bin/env python3
"""Citation audit for the Okta AI SE Copilot. Standard library only, Python 3.9+.

  verify_citations.py <document.md> <references.json>     full audit (Gate 5)
  verify_citations.py --offline <document.md> <refs>      same, without fetching
  verify_citations.py --registry-only <refs>              registry format only
  verify_citations.py --links <refs>                      fetch every registry URL
  verify_citations.py --review <document.md> <refs>       list claims beside facts

Add --strict to treat uncited technical statements as errors, not warnings.

Observations: an approved lesson in the Second Brain can be cited as a
footnote, [^ref-obs-<name>], with a definition line such as
"[^ref-obs-<name>]: Observed in a live Okta org, December 2026." The older
inline form [Observed: ref-obs-<name>] also works. Its entry in references.json has source_type
"observation" and names the lesson file. The audit checks that the lesson
exists and that the owner approved its current text.

What this cannot do: decide whether a page really supports a claim.
review_claims.py does that. It runs this audit first.
"""

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "templates" / "references.schema.json"
TRUSTED = ROOT / "templates" / "trusted-sources.json"
# A customer's own extra sources. In the container this is a read-only file at a
# fixed place, written by open-project.sh. There is deliberately no option or
# environment variable to point elsewhere: Claude could write such a file itself.
PROJECT_TRUST = Path("/run/copilot/trusted-sources.json")
SOURCE_KEYS = {"host", "path_prefix", "owner", "exclude_segments", "added", "added_by"}
MARKER = "[REQUIRES TENANT VERIFICATION]"
OBSERVED = re.compile(r"\[Observed:\s*(ref-obs-[a-z0-9-]+)\]|\[\^(ref-obs-[a-z0-9-]+)\](?!:)")
FOOTNOTE = re.compile(r"(?m)^\[\^(ref-obs-[a-z0-9-]+)\]:\s*(.*)$")
OBSERVATION = "observation:"
TECHNICAL = re.compile(
    r"\b(?:okta|oauth|oidc|openid|saml|rfc ?\d+|id-jag|xaa|cimd|spiffe|svid|mcp|jwt|jwks|pkce|dpop|mtls|"
    r"tokens?|scopes?|claims?|issuer|audience|authorization server|client[_ ]id)\b", re.I)
EXEMPT_SECTIONS = re.compile(r"(?i)^(?:[\d.]+\s*)?(?:approval|status|table of contents|reference index|references|sources|change ?log)\b")


class Report:
    def __init__(self):
        self.errors = 0
        self.warnings = 0

    def error(self, message):
        self.errors += 1
        print("ERROR: " + message)

    def warn(self, message):
        self.warnings += 1
        print("WARN:  " + message)


# -------------------------------------------------------------------- registry
def check_schema(value, schema, where, report):
    """Validate the JSON Schema keywords used by references.schema.json."""
    types = {"array": list, "object": dict, "string": str}
    if "type" in schema and not isinstance(value, types[schema["type"]]):
        report.error("%s must be a %s" % (where, schema["type"]))
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            name = item.get("id", index) if isinstance(item, dict) else index
            check_schema(item, schema.get("items", {}), "%s[%s]" % (where, name), report)
    elif isinstance(value, dict):
        fields = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                report.error("%s is missing '%s'" % (where, key))
        for key, item in value.items():
            if key in fields:
                check_schema(item, fields[key], where + "." + key, report)
            elif schema.get("additionalProperties") is False:
                report.error("%s has unknown field '%s'" % (where, key))
    elif isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            report.error("%s is too short" % where)
        if "pattern" in schema and not re.search(schema["pattern"], value):
            report.error("%s has an invalid value: %s" % (where, value))
        if "enum" in schema and value not in schema["enum"]:
            report.error("%s must be one of %s" % (where, ", ".join(schema["enum"])))


def is_trusted(url, trusted):
    parts = urllib.parse.urlsplit(url)
    path = urllib.parse.unquote(parts.path) or "/"
    if parts.scheme != "https" or parts.username or ".." in path.split("/"):
        return False
    segments = {segment.lower() for segment in path.split("/") if segment}
    for source in trusted:
        prefix = source["path_prefix"]
        if parts.netloc.lower() == source["host"] and (
            path == prefix.rstrip("/") or path.startswith(prefix if prefix.endswith("/") else prefix + "/")
        ):
            # An excluded folder anywhere in the path, such as /en-us/answers/, is not trusted.
            if segments & {name.lower() for name in source.get("exclude_segments", [])}:
                continue
            return True
    return False


def source_problem(source):
    """None if a trusted-source entry is well formed."""
    if not isinstance(source, dict) or set(source) - SOURCE_KEYS:
        return "unexpected fields in a trusted source: %s" % source
    host, prefix = source.get("host", ""), source.get("path_prefix", "")
    if not isinstance(host, str) or not re.match(r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$", host):
        return "not a valid host in a trusted source: %r" % host
    if not isinstance(prefix, str) or not prefix.startswith("/") or ".." in prefix.split("/"):
        return "the path_prefix must start with '/': %r" % prefix
    if not str(source.get("owner", "")).strip():
        return "a trusted source must name its owner: %s%s" % (host, prefix)
    excludes = source.get("exclude_segments", [])
    if not isinstance(excludes, list) or not all(isinstance(e, str) and re.match(r"^[a-z0-9][a-z0-9._-]*$", e) for e in excludes):
        return "exclude_segments must be a list of folder names: %s%s" % (host, prefix)
    return None


def customer_folder(near):
    """The customer whose folder holds this path, on the Mac, or None."""
    try:
        relative = Path(near).resolve().relative_to((ROOT / "customers").resolve())
    except (ValueError, OSError):
        return None
    name = relative.parts[0] if relative.parts else ""
    return name if re.match(r"^[a-z0-9][a-z0-9_-]*$", name) else None


def load_trusted(near=None):
    """The global sources plus the customer's own, if any. Raises ValueError if broken.

    In the container, the customer's list is the fixed read-only file. On the Mac,
    it is found from the customer folder that holds `near`."""
    sources = json.loads(TRUSTED.read_text(encoding="utf-8"))["sources"]
    extra = []
    if PROJECT_TRUST.is_file():
        extra = json.loads(PROJECT_TRUST.read_text(encoding="utf-8")).get("sources", [])
    elif near is not None:
        customer = customer_folder(near)
        settings = ROOT / ".sandbox" / ("%s.json" % customer) if customer else None
        if settings and settings.is_file():
            extra = json.loads(settings.read_text(encoding="utf-8")).get("trusted_sources", [])
    for source in sources + extra:
        problem = source_problem(source)
        if problem:
            raise ValueError(problem)
    return sources + extra


def second_brain():
    return Path(os.environ.get("COPILOT_SECOND_BRAIN") or "/second-brain")


def lesson_problem(item):
    """None if the lesson exists and its current text was approved by the owner."""
    page = item.get("second_brain_page", "")
    if not re.fullmatch(r"wiki/lab/[^/]+\.md", page):
        return "second_brain_page must name a lesson in wiki/lab/"
    path = second_brain() / page
    if not path.is_file():
        return "the lesson %s was not found. Open the project with the Second Brain connected" % page
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not match or not re.search(r"(?mi)^type:\s*[\"']?lesson\b", match.group(1)):
        return "%s is not a lesson" % page
    # The same fingerprint as the Second Brain's tools/brain.py approve.
    front = "\n".join(line for line in match.group(1).splitlines() if not line.startswith(("confidentiality_reviewed:", "review_hash:")))
    wanted = hashlib.sha256((front + "\n---\n" + match.group(2)).encode()).hexdigest()[:16]
    if not re.search(r"(?m)^confidentiality_reviewed: \d{4}-\d\d-\d\d$", match.group(1)) or "review_hash: " + wanted not in match.group(1).splitlines():
        return "%s has not been approved by the owner, or changed after approval" % page
    return None


def lesson_text(item):
    return (second_brain() / item["second_brain_page"]).read_text(encoding="utf-8")


def is_pinned(url):
    """A GitHub link must name a full commit or a version tag, not a branch."""
    parts = urllib.parse.urlsplit(url)
    if parts.netloc.lower() != "github.com":
        return True
    return bool(re.match(
        r"^/[^/]+/[^/]+/(?:(?:blob|tree)/(?:[0-9a-f]{40}|v?\d+(?:[.-]\d+)+)(?:/|$)|releases/tag/[^/]+/?$)", parts.path))


def normalise(url):
    """Ignore the fragment and a trailing slash when matching the registry."""
    return url.split("#")[0].rstrip("/")


def load_registry(path, trusted, report):
    try:
        refs = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        report.error("cannot read registry %s: %s" % (path, exc))
        return {}
    check_schema(refs, json.loads(SCHEMA.read_text(encoding="utf-8")), "references", report)
    registry, ids = {}, set()
    for item in refs if isinstance(refs, list) else []:
        if not isinstance(item, dict) or not isinstance(item.get("url"), str):
            continue
        name, url = item.get("id"), item["url"]
        observation = item.get("source_type") == "observation"
        if observation != url.startswith(OBSERVATION) or (observation and url != OBSERVATION + str(name)):
            report.error("%s: an observation has url 'observation:<its id>', and only an observation does" % name)
        if observation:
            for field in ("second_brain_page", "observed"):
                if field not in item:
                    report.error("%s: an observation needs '%s'" % (name, field))
            problem = lesson_problem(item)
            if problem:
                report.error("%s: %s" % (name, problem))
            if not str(name).startswith("ref-obs-"):
                report.error("%s: observation ids start with ref-obs-" % name)
        if name in ids:
            report.error("duplicate id: %s" % name)
        ids.add(name)
        if normalise(url) in registry:
            report.error("duplicate URL: " + url)
        if not observation and not is_trusted(url, trusted):
            report.error("%s is not a trusted source: %s" % (name, url))
        if not is_pinned(url):
            report.error("%s must link to a commit or version tag, not a branch: %s" % (name, url))
        try:
            if date.fromisoformat(str(item.get("date_accessed"))) > date.today():
                report.error("%s has a future date_accessed" % name)
        except ValueError:
            report.error("%s has an impossible date_accessed" % name)
        registry[normalise(url)] = item
    return registry


# -------------------------------------------------------------------- document
def strip_code(text):
    """Blank out code and comments but keep the line count."""
    def blank(match):
        return "\n" * match.group(0).count("\n")
    text = re.sub(r"(?ms)^[ \t]*(```+|~~~+)[^\n]*\n.*?^[ \t]*\1[`~]*[ \t]*$", blank, text)
    text = re.sub(r"(?s)<!--.*?-->", blank, text)
    return re.sub(r"`[^`\n]+`", "CODE", text)


def urls_in(text, definitions):
    """Find inline, reference-style, <autolink> and bare URLs, and observations."""
    found = [OBSERVATION + (match.group(1) or match.group(2)) for match in OBSERVED.finditer(text)]
    for match in re.finditer(r"https?://[^\s<>\"]+", text):
        url, depth, end = match.group(0), 0, None
        for index, char in enumerate(url):
            if char == "(":
                depth += 1
            elif char == ")":
                if depth == 0:
                    end = index
                    break
                depth -= 1
        url = url[:end].rstrip(".,;:!?*_|]'")
        found.append(url)
    for match in re.finditer(r"\[([^\]]+)\](?:\[([^\]]*)\])?(?![(:])", text):
        key = (match.group(2) or match.group(1)).lower()
        if key in definitions:
            found.append(definitions[key])
    return found


def split_definitions(text):
    """Separate [label]: url lines from the body, keeping line numbers."""
    pattern = r"(?m)^[ \t]*\[([^\]\n]+)\]:[ \t]*<?(https?://[^\s>]+)>?.*$"
    definitions = {match.group(1).lower(): match.group(2) for match in re.finditer(pattern, text)}
    return definitions, re.sub(pattern, "", text)


def blocks_of(text):
    """Yield (first line, section, block, last line) for paragraphs, bullets and rows."""
    section, start, last, lines = "", 0, 0, []
    for number, line in enumerate(text.splitlines() + [""], 1):
        stripped = line.strip()
        heading = re.match(r"^#{1,6}\s+(.*)", stripped)
        starts_item = re.match(r"^(?:[-*+]|\d+[.)])\s|^\|", stripped)
        if (not stripped or heading or starts_item) and lines:
            yield start, section, " ".join(lines), last
            lines = []
        if heading:
            section = heading.group(1)
            yield number, section, "", number
        elif stripped and not re.match(r"^\|?[\s:|-]+\|?$", stripped):
            if not lines:
                start = number
            last = number
            lines.append(stripped)


def audit_document(path, registry, trusted, strict, report):
    text = strip_code(Path(path).read_text(encoding="utf-8"))
    definitions, body = split_definitions(text)

    cited, uses, sections = [], [], {}
    notes = dict(FOOTNOTE.findall(body))
    for name in sorted({m.group(2) for m in OBSERVED.finditer(body) if m.group(2)}):
        if name not in notes:
            report.error("the footnote [^%s] has no definition line" % name)
        elif not re.search(r"(?i)\bobserved\b.*\b20\d\d\b", notes[name]):
            report.error("the footnote [^%s] must say it was observed, with the month and year" % name)
    previous_row = False
    for line, section, block, _last in blocks_of(body):
        state = sections.setdefault(section, {"line": line, "technical": False, "cited": False})
        if not block or block.startswith("[^"):
            previous_row = False
            continue
        urls = urls_in(block, definitions)
        header_row = block.startswith("|") and not previous_row
        previous_row = block.startswith("|")
        supported = bool(urls) or MARKER in block
        state["cited"] = state["cited"] or supported
        for url in urls:
            cited.append(url)
            uses.append((line, block, url))
            item = registry.get(normalise(url))
            is_draft = item and (item.get("source_type") == "internet-draft" or "//github.com/oauth-wg/" in url)
            if is_draft and not re.search(r"(?i)\bdraft\b", re.sub(r"https?://\S+", "", block)):
                report.error("line %d: %s is an Internet-Draft. Say 'draft' in the text." % (line, item["id"]))
        kinds = [registry.get(normalise(url), {}).get("source_type") for url in urls]
        if kinds and all(kind == "source-repo" for kind in kinds) and re.search(r"\b(?:MUST|SHALL|REQUIRED|SHOULD)\b", block):
            report.error("line %d: a requirement cites only a source repository. Cite the published specification." % line)
        if EXEMPT_SECTIONS.match(section) or header_row or not TECHNICAL.search(re.sub(r"https?://\S+", "", block)):
            continue
        state["technical"] = True
        if not supported:
            message = "line %d: technical statement has no citation: %.90s" % (line, block)
            report.error(message) if strict else report.warn(message)
    for section, state in sections.items():
        if state["technical"] and not state["cited"]:
            report.error("line %d: section '%s' has technical content but no citation" % (state["line"], section or "(top)"))
    for url in definitions.values():
        cited.append(url)
    if not cited:
        report.error("no citations found in %s" % path)

    for url in sorted(set(cited)):
        item = registry.get(normalise(url))
        if url.startswith(OBSERVATION):
            if item is None:
                report.error("not in references.json: " + url[len(OBSERVATION):])
            continue
        if not is_trusted(url, trusted):
            report.error("not a trusted source: " + url)
        if item is None:
            report.error("not in references.json: " + url)
        elif item.get("verification") == "title-only":
            report.error("%s is title-only. Read the source, write a specific key_fact, then set verification to fact-checked." % item["id"])
    return sorted(set(cited)), uses


# --------------------------------------------------------------------- network
def readable_url(url):
    """Use the raw file for a pinned GitHub link. None means not reviewable."""
    parts = urllib.parse.urlsplit(url)
    if parts.netloc.lower() != "github.com":
        return url.split("#")[0]
    match = re.match(r"^/([^/]+/[^/]+)/(blob|tree)/([^/]+)/?(.*)$", parts.path)
    if not match:
        return None
    repo, kind, ref, path = match.groups()
    if kind == "tree":
        path = (path.rstrip("/") + "/README.md").lstrip("/")
    return "https://raw.githubusercontent.com/%s/%s/%s" % (repo, ref, path)


def fetch(url, attempts=3, timeout=20):
    """Return (error, warning). Only a final HTTP 200 on the same site passes."""
    request = urllib.request.Request(url.split("#")[0], headers={
        "User-Agent": "Mozilla/5.0 (compatible; Okta-Copilot-Verifier/2.0)", "Accept": "text/html,*/*"})
    problem = ""
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                status, final = response.status, response.geturl()
            if status != 200:
                return "HTTP %d" % status, None
            old, new = urllib.parse.urlsplit(url), urllib.parse.urlsplit(final)
            if normalise(final) == normalise(url):
                return None, None
            if old.netloc.lower() != new.netloc.lower():
                return "redirects to another site: " + final, None
            if len(new.path.strip("/")) == 0 or (
                old.path.startswith(new.path.rstrip("/") + "/")
                or re.search(r"(?i)/(?:home|index|404|not-?found|login|signin)(?:\.\w+)?/?$", new.path)
            ):
                return "redirects to a general page: " + final, None
            return None, "moved to " + final
        except urllib.error.HTTPError as exc:
            problem = "HTTP %d" % exc.code
            exc.close()
            if exc.code in (401, 403):
                return problem + " (the site may block scripts; open it in a browser)", None
            if exc.code not in (429, 500, 502, 503, 504):
                return problem, None
        except Exception as exc:
            problem = str(exc)
            if "CERTIFICATE_VERIFY_FAILED" in problem:
                return "this Python has no CA certificates. With python.org Python on macOS, run 'Install Certificates.command'.", None
        if attempt + 1 < attempts:
            time.sleep(2 ** attempt)
    return problem, None


def check_links(urls, report):
    for url in sorted(set(normalise(item) for item in urls if not item.startswith(OBSERVATION))):
        error, warning = fetch(readable_url(url) or url)
        if error:
            report.error("%s -> %s" % (url, error))
        elif warning:
            report.warn("%s -> %s" % (url, warning))
        else:
            print("OK:    " + url)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--registry-only", action="store_true")
    parser.add_argument("--links", action="store_true")
    parser.add_argument("--review", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    registry_mode = args.registry_only or args.links
    if len(args.paths) != (1 if registry_mode else 2):
        parser.error("expected " + ("<references.json>" if registry_mode else "<document.md> <references.json>"))

    report = Report()
    try:
        trusted = load_trusted(Path(args.paths[-1]))
    except ValueError as exc:
        print("FAIL: the trusted-source list is broken: %s" % exc)
        return 1
    registry = load_registry(args.paths[-1], trusted, report)
    if registry_mode:
        if args.links:
            check_links([item["url"] for item in registry.values()], report)
    elif not Path(args.paths[0]).is_file():
        report.error("document not found: " + args.paths[0])
    else:
        urls, uses = audit_document(args.paths[0], registry, trusted, args.strict, report)
        if args.review:
            for line, block, url in uses:
                item = registry.get(normalise(url), {})
                print("\nLine %d claim: %s\n  Source: %s\n  Recorded fact: %s" % (line, block, url, item.get("key_fact", "(unregistered)")))
        elif not args.offline:
            check_links(urls, report)
    print("%s: %d error(s), %d warning(s)" % ("FAIL" if report.errors else "PASS", report.errors, report.warnings))
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
