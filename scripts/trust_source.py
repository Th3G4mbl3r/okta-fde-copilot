#!/usr/bin/env python3
"""Add, list or remove trusted sources, for every project or for one customer.

  scripts/trust-source.sh list   customers/<customer>
  scripts/trust-source.sh list   --global
  scripts/trust-source.sh add    --global              <https-url-folder> "<owner>" [options]
  scripts/trust-source.sh add    customers/<customer>  <https-url-folder> "<owner>" [options]
  scripts/trust-source.sh remove --global              <https-url-folder>
  scripts/trust-source.sh remove customers/<customer>  <https-url-folder>

Options for add:
  --exclude NAME   never trust addresses with this folder anywhere in the path,
                   such as answers or blog. Repeat for several.
  --whole-host     trust every page on the host (the address is just https://host/).
                   You are asked to confirm this separately.

Global sources live in templates/trusted-sources.json and need a commit.
A customer's sources live in .sandbox/<customer>.json on this Mac, where Claude
cannot see or change them. A record is committed in the customer's repository.
Trusted sources may be cited as evidence, and the customer's container may reach
their hosts. Run this in your own terminal on your Mac, never in the container.
Standard library only, Python 3.9+.
"""

import getpass
import json
import re
import subprocess
import sys
import urllib.parse
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sandbox  # noqa: E402
import verify_citations as vc  # noqa: E402

ROOT = vc.ROOT
RECORD = "trusted-sources.project.json"
SLUG = r"[a-z0-9][a-z0-9_-]*"
SEGMENT = re.compile(r"^[a-z0-9][a-z0-9._-]*$")

# Pages anyone can write are leads, not evidence, so these hosts are refused.
# Edit these lists if you disagree; a test checks a few of them.
USER_CONTENT_HOSTS = {
    "gist.github.com", "raw.githubusercontent.com", "medium.com", "reddit.com", "www.reddit.com", "old.reddit.com",
    "stackoverflow.com", "superuser.com", "serverfault.com", "askubuntu.com", "quora.com", "www.quora.com",
    "repost.aws", "news.ycombinator.com", "x.com", "twitter.com", "linkedin.com", "www.linkedin.com",
    "youtube.com", "www.youtube.com", "dev.to", "hashnode.com", "pastebin.com", "discord.com", "t.me",
    "docs.google.com", "drive.google.com", "sites.google.com", "notion.so", "www.notion.so",
}
USER_CONTENT_ENDINGS = (".stackexchange.com", ".medium.com", ".substack.com", ".blogspot.com", ".wordpress.com",
                        ".github.io", ".notion.site", ".hashnode.dev", ".netlify.app", ".vercel.app", ".pages.dev",
                        ".herokuapp.com", ".s3.amazonaws.com", ".tumblr.com", ".ghost.io")
USER_CONTENT_STARTS = ("community.", "forum.", "forums.", "discuss.", "answers.", "devforum.", "groups.", "talk.")


class Problem(Exception):
    pass


# ------------------------------------------------------------------ checking
def parse_folder(address, whole_host):
    """Return (host, path_prefix) for an https address naming a folder."""
    parts = urllib.parse.urlsplit(address.strip())
    if parts.scheme != "https":
        raise Problem("use an https address")
    if parts.username or parts.password or parts.port or parts.query or parts.fragment:
        raise Problem("the address must not contain a user name, port, query or #fragment")
    host = parts.hostname or ""
    if not sandbox.HOSTNAME.match(host):
        raise Problem("not a valid host name: %s" % host)
    path = urllib.parse.unquote(parts.path) or "/"
    if not path.endswith("/"):
        raise Problem("name a folder, ending with '/': for example https://%s%s/" % (host, path.rsplit("/", 1)[0] or ""))
    segments = [s for s in path.split("/") if s]
    if ".." in segments or "." in segments:
        raise Problem("the address must not contain '.' or '..' folders")
    if not segments and not whole_host:
        raise Problem("that trusts every page on %s. Name a folder, or add --whole-host if you mean it" % host)
    if segments and whole_host:
        raise Problem("--whole-host takes just https://%s/" % host)
    return host, path


def user_content_problem(host, path):
    if host in USER_CONTENT_HOSTS or host.endswith(USER_CONTENT_ENDINGS) or host.startswith(USER_CONTENT_STARTS):
        return "%s hosts pages that anyone can write, so it cannot be trusted as evidence" % host
    if host == "github.com" and len([s for s in path.split("/") if s]) < 1:
        return "trust one GitHub owner at a time, such as https://github.com/okta/"
    return None


def check_excludes(names):
    clean = []
    for name in names:
        name = name.strip().strip("/").lower()
        if not SEGMENT.match(name):
            raise Problem("--exclude takes one folder name, such as answers: %r" % name)
        if name not in clean:
            clean.append(name)
    return clean


def covered_by(host, path, sources):
    probe = "https://%s%s" % (host, path)
    for source in sources:
        if vc.is_trusted(probe, [source]):
            return source
    return None


# ----------------------------------------------------------------- storage
def read_global():
    return json.loads(vc.TRUSTED.read_text(encoding="utf-8"))


def write_global(data):
    lines = ["{", '  "description": %s,' % json.dumps(data["description"], ensure_ascii=False), '  "sources": [']
    entries = []
    for source in data["sources"]:
        fields = ", ".join("%s: %s" % (json.dumps(k), json.dumps(v, ensure_ascii=False)) for k, v in source.items())
        entries.append("    { %s }" % fields)
    lines.append(",\n".join(entries))
    lines += ["  ]", "}"]
    vc.TRUSTED.write_text("\n".join(lines) + "\n", encoding="utf-8")


def customer_of(target):
    match = re.fullmatch(r"(?:\./)?customers/(%s)/?" % SLUG, target)
    if not match:
        raise Problem("expected --global or customers/<customer>")
    customer = match.group(1)
    repo = ROOT / "customers" / customer
    if not (repo / ".git").is_dir():
        raise Problem("customer repository not found: %s" % repo)
    return customer, repo


def read_project(customer):
    return sandbox.load_settings(customer) or {"okta_org": "", "okta_client_id": "", "okta_scopes": sandbox.DEFAULT_SCOPES}


def write_project(customer, settings):
    sandbox.save_private(sandbox.LOCAL / (customer + ".json"), json.dumps(settings, indent=2) + "\n")


def commit_record(customer, repo, sources, summary):
    """Commit a copy of the customer's list. It is a record only: the copy in
    .sandbox/ is the one the scripts use, so editing the record changes nothing."""
    # Customer folders are untrusted on the Mac: check the repository before Git runs there.
    if subprocess.run([sys.executable, str(HERE / "sandbox.py"), "check", "customers/" + customer]).returncode:
        raise Problem("the repository check failed, so the record was not committed. The setting itself was saved")
    record = repo / RECORD
    text = json.dumps({"description": "Record of the extra sources trusted for this customer. Kept for audit only: "
                       "the scripts use the copy in .sandbox/ on the owner's Mac, so editing this file changes nothing.",
                       "sources": sources}, indent=2, ensure_ascii=False) + "\n"
    if record.is_file() and record.read_text(encoding="utf-8") != text:
        tracked = subprocess.run(["git", "-C", str(repo), "show", "HEAD:" + RECORD], capture_output=True, text=True)
        if tracked.returncode == 0 and tracked.stdout != record.read_text(encoding="utf-8"):
            print("Note: %s had been changed by hand. It is replaced with the real list." % RECORD)
    record.write_text(text, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "--", RECORD], check=True, capture_output=True)
    if not subprocess.run(["git", "-C", str(repo), "diff", "--cached", "--quiet", "--", RECORD]).returncode:
        return
    message = ("chore(%s): %s\n\nWhat changed:\n- %s\n\nWhy:\n- Keep a record of the sources trusted for this customer\n"
               % (customer, summary[:60], summary))
    done = subprocess.run(["git", "-C", str(repo), "commit", "-q", "-F", "-", "--", RECORD], input=message, text=True, capture_output=True)
    if done.returncode:
        raise Problem("the setting was saved, but the record was not committed: " + (done.stderr or done.stdout).strip())


def who():
    name = subprocess.run(["git", "config", "user.name"], capture_output=True, text=True).stdout.strip()
    return name or getpass.getuser()


def ask(prompt, expected):
    if not sys.stdin.isatty():
        raise Problem("run this in your own terminal: it asks you to confirm")
    return input("%s Type '%s': " % (prompt, expected)).strip() == expected


# ------------------------------------------------------------------ commands
def show(title, sources):
    print("%s (%d)" % (title, len(sources)))
    for source in sources:
        extra = " (excluding %s)" % ", ".join(source["exclude_segments"]) if source.get("exclude_segments") else ""
        print("  https://%s%s  %s%s" % (source["host"], source["path_prefix"], source.get("owner", ""), extra))


def list_sources(target):
    show("Global, every project", read_global()["sources"])
    if target != "--global":
        customer, _repo = customer_of(target)
        show("Only for %s" % customer, read_project(customer).get("trusted_sources", []))
    return 0


def add(target, address, owner, excludes, whole_host):
    host, path = parse_folder(address, whole_host)
    problem = user_content_problem(host, path)
    if problem:
        raise Problem(problem)
    owner = owner.strip()
    if not owner or len(owner) > 80:
        raise Problem("name the body that owns the pages, in up to 80 characters")
    entry = {"host": host, "path_prefix": path, "owner": owner}
    if excludes:
        entry["exclude_segments"] = check_excludes(excludes)
    entry["added"] = date.today().isoformat()
    entry["added_by"] = who()
    problem = vc.source_problem(entry)
    if problem:
        raise Problem(problem)
    data = read_global()
    if target == "--global":
        existing, where = data["sources"], "the global list"
    else:
        customer, repo = customer_of(target)
        settings = read_project(customer)
        existing, where = data["sources"] + settings.get("trusted_sources", []), "the lists for " + customer
    found = covered_by(host, path, existing)
    if found:
        raise Problem("already trusted by %s: https://%s%s (%s)" % (where, found["host"], found["path_prefix"], found.get("owner", "")))
    label = "every page on %s" % host if whole_host else "https://%s%s" % (host, path)
    scope = "every project" if target == "--global" else "customer '%s' only" % customer
    print("Trust %s, owned by %s, for %s." % (label, owner, scope))
    if entry.get("exclude_segments"):
        print("Except addresses with these folders: %s" % ", ".join(entry["exclude_segments"]))
    print("Pages there can then be cited as evidence, and the container may reach %s." % host)
    if whole_host and not ask("This trusts every page on %s, including any added later." % host, "whole host"):
        print("Nothing changed.")
        return 1
    if not ask("Add it?", "yes"):
        print("Nothing changed.")
        return 1
    if target == "--global":
        data["sources"].append(entry)
        write_global(data)
        print("Added to templates/trusted-sources.json. Commit it:\n"
              "  git add -- templates/trusted-sources.json\n"
              "  git commit -m \"chore(core): trust %s\" -m \"What changed:\" -m \"- Added %s, owned by %s\" -m \"Why:\" -m \"- <your reason>\""
              % (host, label, owner))
        return 0
    settings.setdefault("trusted_sources", []).append(entry)
    write_project(customer, settings)
    commit_record(customer, repo, settings["trusted_sources"], "trust %s" % label)
    print("Added for %s. It applies the next time you open one of its projects." % customer)
    return 0


def remove(target, address):
    parts = urllib.parse.urlsplit(address.strip())
    host, path = (parts.hostname or "").lower(), urllib.parse.unquote(parts.path) or "/"
    match = lambda s: s["host"] == host and s["path_prefix"] == path
    if target == "--global":
        data = read_global()
        keep = [s for s in data["sources"] if not match(s)]
        if len(keep) == len(data["sources"]):
            raise Problem("not in the global list: https://%s%s" % (host, path))
        if not ask("Remove https://%s%s from every project?" % (host, path), "yes"):
            print("Nothing changed.")
            return 1
        data["sources"] = keep
        write_global(data)
        print("Removed from templates/trusted-sources.json. Commit the change. Citations to it will now fail.")
        return 0
    customer, repo = customer_of(target)
    settings = read_project(customer)
    sources = settings.get("trusted_sources", [])
    keep = [s for s in sources if not match(s)]
    if len(keep) == len(sources):
        raise Problem("not in the list for %s: https://%s%s" % (customer, host, path))
    if not ask("Remove https://%s%s for %s?" % (host, path, customer), "yes"):
        print("Nothing changed.")
        return 1
    settings["trusted_sources"] = keep
    write_project(customer, settings)
    commit_record(customer, repo, keep, "stop trusting https://%s%s" % (host, path))
    print("Removed for %s. Citations to it will now fail." % customer)
    return 0


def main(argv):
    if Path("/.dockerenv").exists() or Path("/opt/copilot").is_dir():
        raise Problem("run this on your Mac, not in the container")
    excludes, whole_host, args = [], False, []
    items = iter(argv)
    for item in items:
        if item == "--exclude":
            excludes.append(next(items, ""))
        elif item == "--whole-host":
            whole_host = True
        else:
            args.append(item)
    if len(args) == 2 and args[0] == "list":
        return list_sources(args[1])
    if len(args) == 4 and args[0] == "add":
        return add(args[1], args[2], args[3], excludes, whole_host)
    if len(args) == 3 and args[0] == "remove" and not excludes and not whole_host:
        return remove(args[1], args[2])
    print(__doc__)
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (Problem, sandbox.Problem) as error:
        print("Error: %s" % error, file=sys.stderr)
        sys.exit(1)
