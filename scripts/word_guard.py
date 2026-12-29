"""Restricting-word guard for the claim reviewer (stage D).

The rules live in templates/restricting-words.txt, which the user edits. The
guard compares a claim with the clause on the page that holds the reviewer's
quote (see sentence()). It can only hold a claim for a person; it never approves one.

  python3 scripts/review_claims.py --check-words    check the file and list its rules
"""
import re
from pathlib import Path

WORDS = Path(__file__).resolve().parents[1] / "templates" / "restricting-words.txt"
SECTIONS = {"[page words]": "page", "[claim words]": "claim"}


class WordListError(Exception):
    pass


def norm(text):
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    return re.sub(r"\s+", " ", text).strip().lower()


def parse(path=WORDS):
    """Return [(section, words, accepted)], where accepted includes words."""
    rules, section = [], None
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise WordListError("cannot read %s: %s" % (path, exc))
    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.lower() in SECTIONS:
            section = SECTIONS[line.lower()]
            continue
        where = "%s, line %d" % (Path(path).name, number)
        if section is None:
            raise WordListError("%s: a rule must come after [page words] or [claim words]" % where)
        if line.count("|") != 1:
            raise WordListError("%s: a rule needs exactly one '|': %s" % (where, line))
        left, right = line.split("|")
        words = [norm(w) for w in left.split(",") if w.strip()]
        accepted = [norm(w) for w in right.split(",") if w.strip()]
        if not words:
            raise WordListError("%s: nothing before the '|'" % where)
        rules.append((section, words, words + accepted))
    if not rules:
        raise WordListError("%s has no rules" % Path(path).name)
    return rules


def has(text, word):
    if word == "n't":
        return "n't" in text
    return re.search(r"(?<![\w-])" + re.escape(word) + r"(?![\w-])", text) is not None


# A comma ends the quote's clause unless the next clause starts with one of
# these, because they carry a restriction across the comma ("…, but only one").
CARRY = ("but", "unless", "except", "only", "if", "though", "although", "provided", "however", "yet",
         "as long as", "so long as", "when", "whenever", "otherwise")


def _sentences(page):
    parts = []
    for line in page.splitlines():
        if line.strip():
            parts += [p for p in re.split(r"(?<=[.!?;])\s+", norm(line)) if p]
    return parts


def _carries(segment):
    return any(segment == word or segment.startswith(word + " ") for word in CARRY)


def sentence(page, quote):
    """The part of the page that the guard compares with the claim.

    That is the clause holding the quote, plus any clause next to it that starts
    with a word such as "but", "unless" or "only if". Line breaks and . ! ? ;
    end a sentence; a comma ends a clause. If the quote is not on the page, the
    quote itself is used, so the guard still compares something."""
    wanted = norm(quote)
    if not wanted:
        return ""
    for text in _sentences(page):
        found = text.find(wanted)
        if found < 0:
            continue
        segments, offset = [], 0
        for piece in text.split(","):
            segments.append((offset, offset + len(piece), piece.strip()))
            offset += len(piece) + 1
        inside = [n for n, (a, b, _t) in enumerate(segments) if a < found + len(wanted) and b > found]
        first, last = inside[0], inside[-1]
        while last + 1 < len(segments) and _carries(segments[last + 1][2]):
            last += 1
        while first > 0 and _carries(segments[first - 1][2]):
            first -= 1
        return ", ".join(t for _a, _b, t in segments[first:last + 1])
    return wanted


def check(rules, claim, page_sentence):
    """Return the rules broken, as short descriptions. Empty means clear."""
    claim, page_sentence = norm(claim), norm(page_sentence)
    broken = []
    for section, words, accepted in rules:
        source, other = (page_sentence, claim) if section == "page" else (claim, page_sentence)
        hit = [w for w in words if has(source, w)]
        if hit and not any(has(other, w) for w in accepted):
            if section == "page":
                broken.append("the page says '%s' and the claim does not" % hit[0])
            else:
                broken.append("the claim says '%s' and the page sentence does not" % hit[0])
    return broken
