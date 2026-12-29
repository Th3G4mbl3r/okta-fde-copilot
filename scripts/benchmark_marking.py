#!/usr/bin/env python3
"""Prepare blind marking of the reviewer benchmark, and compare the marks with the key.

The answer key is written by one agent and checked by another that never sees it
(decision log, P5 option C). See docs/benchmark-marking-instructions.md.

  benchmark_marking.py blind   <answer-key.json> <claims-to-mark.json>
  benchmark_marking.py pack    <claims-to-mark.json> <saved-pages-folder> <new-folder>
  benchmark_marking.py compare <answer-key.json> <marks.json>... [--pages <index.json>]

blind writes only each claim's id, text and pages. pack makes one self-contained
file per page (instructions, the claims citing that page, and its text), so any
assistant, including ChatGPT or Gemini, can mark one page at a time. compare
merges the marks files, checks each quote is really on the page, and lists every
place the marker and the key disagree, so that each one is settled first.

Answer key format: a JSON list of
  {"id": "b01", "claim": "...", "urls": ["https://..."],
   "expected": {"https://...": "supported"}, "section": {...}, "anchor": {...},
   "trap": "...", "why": "..."}
Marks format: see the instructions document.
"""
import argparse
import glob
import json
import re
import sys
from pathlib import Path

INSTRUCTIONS = Path(__file__).resolve().parents[1] / "docs" / "benchmark-marking-instructions.md"
PART_B = "## Part B. Instructions for the marking agent"

VERDICTS = ("supported", "partly_supported", "unsupported", "cannot_tell")
CONFIDENCE = ("high", "medium", "low")
# Fields that would give the answer away. Only these may leave the key.
BLIND_FIELDS = ("id", "claim", "urls")


class Problem(Exception):
    pass


def combine(verdicts):
    """The same rule as review_claims.combine: every page must support the claim on its own."""
    if verdicts and all(v == "supported" for v in verdicts):
        return "supported"
    if verdicts and all(v == "unsupported" for v in verdicts):
        return "unsupported"
    return "person"


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Problem("%s: %s" % (path, exc))


def check_key(key):
    if not isinstance(key, list) or not key:
        raise Problem("the answer key must be a non-empty list")
    seen = set()
    for item in key:
        name = item.get("id")
        if not name or name in seen:
            raise Problem("every claim needs a unique id (%r)" % name)
        seen.add(name)
        urls = item.get("urls")
        if not urls or not isinstance(urls, list) or len(set(urls)) != len(urls):
            raise Problem("%s: urls must be a list of different pages" % name)
        expected = item.get("expected", {})
        if set(expected) != set(urls) or any(v not in VERDICTS[:3] for v in expected.values()):
            raise Problem("%s: expected needs supported, partly_supported or unsupported for each page" % name)
    return {item["id"]: item for item in key}


def blind(key_path, out_path):
    key = check_key(load(key_path))
    out = Path(out_path)
    if out.exists():
        raise Problem("%s already exists" % out)
    # Sorted by id, so the order of the key (which may group claims by trap) does not leak.
    claims = sorted(({field: item[field] for field in BLIND_FIELDS} for item in key.values()), key=lambda c: c["id"])
    out.write_text(json.dumps(claims, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Wrote %d claims, without answers, to %s" % (len(claims), out))
    return 0


def pack(claims_path, pages_folder, out_path):
    claims = load(claims_path)
    folder, out = Path(pages_folder), Path(out_path)
    if out.exists():
        raise Problem("%s already exists" % out)
    index = load(folder / "index.json")
    pages = {page["url"]: page for page in index}
    if any(set(claim) != set(BLIND_FIELDS) for claim in claims):
        raise Problem("%s holds more than id, claim and urls; use the file made by 'blind'" % claims_path)
    unknown = sorted({url for claim in claims for url in claim["urls"] if url not in pages})
    if unknown:
        raise Problem("no saved text for %s. Run check_pages.py --save for every page the claims cite" % ", ".join(unknown))
    text = INSTRUCTIONS.read_text(encoding="utf-8")
    instructions = text[text.index(PART_B):].strip()
    used = [page for page in index if any(page["url"] in claim["urls"] for claim in claims)]
    out.mkdir(parents=True)
    for number, page in enumerate(used, 1):
        mine = [claim for claim in claims if page["url"] in claim["urls"]]
        # In a pack, each claim is judged against this page only.
        shown = [{"id": c["id"], "claim": c["claim"], "urls": [page["url"]]} for c in mine]
        body = (folder / page["file"]).read_text(encoding="utf-8")
        name = "pack-%02d.md" % number
        (out / name).write_text("\n".join([
            "# Marking pack %d of %d" % (number, len(used)), "",
            "This file is complete: it holds your instructions, the claims to mark, and the page text.",
            "Mark only against the page text in this file. Name your answer marks-%02d.json." % number, "",
            instructions, "", "---", "",
            "## The claims in this pack", "",
            "Judge every claim below against this pack's page only, even if it also cites other pages elsewhere.", "",
            "```json", json.dumps(shown, indent=2, ensure_ascii=False), "```", "",
            "## The page", "",
            "- url: %s" % page["url"], "- sha256: %s" % page["sha256"], "- characters: %d" % page["characters"], "",
            "The page text is everything between the two marker lines, and nothing else.", "",
            "===== PAGE TEXT START =====", body.rstrip("\n"), "===== PAGE TEXT END =====", ""]), encoding="utf-8")
        print("%s: %d claims, %d characters, %s" % (name, len(mine), page["characters"], page["url"]))
    print("Wrote %d packs to %s. Give the marker one pack at a time." % (len(used), out))
    return 0


def squash(text):
    return re.sub(r"\s+", " ", text).strip()


def expand(paths):
    """Expand * and ? here too, because a quoted path keeps them unexpanded."""
    out = []
    for path in paths:
        found = sorted(glob.glob(path)) if any(ch in path for ch in "*?[") else [path]
        if not found:
            raise Problem("no files match %s" % path)
        out += found
    return out


def merge(paths):
    merged = {"marks": [], "claim_notes": [], "pages": [], "marker": []}
    for path in expand(paths):
        part = load(path)
        if not isinstance(part, dict) or not isinstance(part.get("marks"), list):
            raise Problem("%s must be an object with a 'marks' list" % path)
        merged["marks"] += part["marks"]
        merged["claim_notes"] += part.get("claim_notes", [])
        merged["pages"] += part.get("pages", [])
        merged["marker"].append(part.get("marker", {}))
    return merged


def check_marks(marks, key):
    found = {}
    for row in marks["marks"]:
        name, url = row.get("id"), row.get("url")
        if name not in key or url not in key[name]["urls"]:
            raise Problem("mark for an unknown claim or page: %s %s" % (name, url))
        if (name, url) in found:
            raise Problem("two marks for %s on %s" % (name, url))
        if row.get("verdict") not in VERDICTS or row.get("confidence") not in CONFIDENCE:
            raise Problem("%s: verdict or confidence is not one of the allowed values" % name)
        if row["verdict"] in ("supported", "partly_supported") and len(str(row.get("quote", "")).split()) < 5:
            raise Problem("%s: a supported or partly supported mark needs a quote of at least 5 words" % name)
        found[name, url] = row
    missing = [(n, u) for n, item in key.items() for u in item["urls"] if (n, u) not in found]
    if missing:
        raise Problem("no mark for %d claim and page pairs, starting with %s" % (len(missing), missing[0]))
    return found


def compare(key_path, marks_paths, pages_path=None):
    key = check_key(load(key_path))
    marks = merge(marks_paths)
    found = check_marks(marks, key)
    models = sorted({str(m.get("model", "")) for m in marks["marker"] if isinstance(m, dict)} - {""})
    if models:
        print("Marked by: %s" % ", ".join(models))
    bad_quotes = []
    if pages_path:
        saved = load(pages_path)
        texts = {page["url"]: squash((Path(pages_path).parent / page["file"]).read_text(encoding="utf-8")) for page in saved}
        for (name, url), row in sorted(found.items()):
            quote = squash(str(row.get("quote", "")))
            if quote and url in texts and quote not in texts[url]:
                bad_quotes.append((name, url))
        index = {page["url"]: page["sha256"] for page in saved}
        marked = {page.get("url"): page.get("sha256") for page in marks.get("pages", [])}
        changed = [url for url in index if marked.get(url) not in (None, index[url])]
        if changed:
            print("WARNING: the marker saw different text for %d page(s): %s" % (len(changed), ", ".join(changed)))
    rows, combined_differs, flagged = [], 0, []
    for name, item in key.items():
        theirs = [found[name, url]["verdict"] for url in item["urls"]]
        for url in item["urls"]:
            mark, want = found[name, url], item["expected"][url]
            if mark["verdict"] != want:
                rows.append((name, url, want, mark["verdict"], mark["confidence"], mark.get("reason", "")))
        # Only claims with several pages have a combined result worth comparing.
        if len(item["urls"]) > 1 and combine(theirs) != combine(list(item["expected"].values())):
            combined_differs += 1
        if marks_note(name, marks):
            flagged.append((name, marks_note(name, marks)))
    total = sum(len(item["urls"]) for item in key.values())
    print("Agreement: %d of %d claim and page pairs. Combined result differs for %d claim(s) with several pages.\n"
          % (total - len(rows), total, combined_differs))
    for name, url, want, got, confidence, reason in rows:
        print("DIFF %s  key %-16s marker %-16s (%s confidence)\n     %s\n     Marker: %s\n" % (name, want, got, confidence, url, reason))
    for name, note in flagged:
        print("NOTE %s  %s\n" % (name, note))
    for name, url in bad_quotes:
        print("QUOTE %s  the marker's quote is not on the page, so treat this mark as unchecked\n      %s\n" % (name, url))
    print("Settle every DIFF and NOTE before the key is used: fix the key, rewrite the claim, or drop it.")
    if not pages_path:
        print("Quotes were not checked. Add --pages <saved-pages-folder>/index.json to check them.")
    return 0 if not rows and not flagged and not bad_quotes else 1


def marks_note(name, marks):
    for note in marks.get("claim_notes", []):
        if note.get("id") == name:
            return note.get("note", "")
    return ""


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    made = commands.add_parser("blind")
    made.add_argument("key")
    made.add_argument("out")
    packed = commands.add_parser("pack")
    packed.add_argument("claims")
    packed.add_argument("pages", help="the folder saved by check_pages.py --save")
    packed.add_argument("out")
    compared = commands.add_parser("compare")
    compared.add_argument("key")
    compared.add_argument("marks", nargs="+", help="one marks file, or one per pack")
    compared.add_argument("--pages", help="index.json saved by check_pages.py")
    args = parser.parse_args(argv)
    if args.command == "blind":
        return blind(args.key, args.out)
    if args.command == "pack":
        return pack(args.claims, args.pages, args.out)
    return compare(args.key, args.marks, args.pages)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Problem as error:
        print("ERROR: %s" % error, file=sys.stderr)
        sys.exit(2)
