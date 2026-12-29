#!/usr/bin/env python3
"""Check that pages can be read by the claim reviewer, and optionally save their text.

Run it in the container, where the reviewer runs, so that it sees the same text:

  python3 /workspace/scripts/check_pages.py
  python3 /workspace/scripts/check_pages.py --save benchmark-pages
  python3 /workspace/scripts/check_pages.py https://developer.okta.com/docs/concepts/xaa/

With no addresses it reads tests/benchmark-candidate-pages.txt. --save writes each
page's text, exactly as the reviewer would see it, plus index.json. The folder must
not exist yet. The saved text is for marking the benchmark; do not commit it.
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review_claims as rc  # noqa: E402

CANDIDATES = rc.vc.ROOT / "tests" / "benchmark-candidate-pages.txt"
# Words that suggest the text is a shell around content a browser would load.
WARNINGS = ("enable javascript", "javascript is required", "page not found", "404")
# developer.okta.com shows "Loading..." in its menus on every page, so it only
# matters when the page is also short (seen 2026-12-29).
SHORT = 3000


def read_candidates(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]


def snippet(text, end=False):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    chosen = lines[-2:] if end else lines[:2]
    return " | ".join(chosen)[:160]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("urls", nargs="*", help="pages to check (default: the candidate list)")
    parser.add_argument("--save", metavar="FOLDER", help="save each page's text into a new folder")
    args = parser.parse_args(argv)
    urls = args.urls or read_candidates(CANDIDATES)
    trusted = json.loads(rc.vc.TRUSTED.read_text(encoding="utf-8"))["sources"]
    folder = Path(args.save) if args.save else None
    if folder:
        if folder.exists():
            parser.error("%s already exists; choose a new folder" % folder)
        folder.mkdir(parents=True)
    index, readable = [], 0
    for number, url in enumerate(urls, 1):
        if not rc.vc.is_trusted(url, trusted):
            print("FAIL  %s\n      not a trusted site\n" % url)
            continue
        text, problem = rc.page_text(url, trusted)
        if problem:
            print("FAIL  %s\n      %s\n" % (url, problem))
            continue
        readable += 1
        found = [word for word in WARNINGS if word in text.lower()]
        if "loading..." in text.lower() and len(text) < SHORT:
            found.append("loading...")
        print("%s  %s\n      %d characters. Starts: %s\n      Ends: %s" % (
            "CHECK" if found else "OK   ", url, len(text), snippet(text), snippet(text, end=True)))
        if found:
            print("      Contains %s: open the saved text and check the real content is there." % ", ".join(repr(w) for w in found))
        print()
        if folder:
            name = "page-%02d.txt" % number
            (folder / name).write_text(text + "\n", encoding="utf-8")
            index.append({"file": name, "url": url, "characters": len(text),
                          "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                          "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    if folder:
        (folder / "index.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
        print("Saved %d pages in %s" % (len(index), folder))
    print("%d of %d pages can be read by the reviewer." % (readable, len(urls)))
    print("Even an OK page may be missing text that a browser would show, such as tabs. Compare the start and end with the page in a browser.")
    return 0 if readable == len(urls) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
