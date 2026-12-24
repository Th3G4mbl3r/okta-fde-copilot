#!/usr/bin/env python3
"""Bring existing customer projects up to the current rules and guardrails.

  scripts/update-project.sh customers/<customer>              every project
  scripts/update-project.sh customers/<customer>/<project>    one project
  add --dry-run to see what would change, without changing it

It replaces only files that come from templates/:
  repository:  .gitignore, .claude/, and the Git hooks in .git/hooks/
  project:     CLAUDE.md and .claude/
It never touches discovery.md, adr.md, references.json, poc/ or anything else.
Changes are shown first, then committed in the customer's repository.
Run it on your Mac, not in the container. Standard library only, Python 3.9+.
"""

import filecmp
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
SLUG = r"[a-z0-9][a-z0-9_-]*"


class Problem(Exception):
    pass


def git(repo, *args):
    done = subprocess.run(["git", "-C", str(repo)] + list(args), capture_output=True, text=True)
    if done.returncode:
        raise Problem("git %s failed: %s" % (args[0], done.stderr.strip()))
    return done.stdout


def files_under(folder):
    return sorted(p.relative_to(folder) for p in folder.rglob("*") if p.is_file())


def plan(repo, projects):
    """List (source, target, tracked) pairs whose content differs."""
    pairs = [(TEMPLATES / "customer.gitignore", repo / ".gitignore", True)]
    pairs += [(TEMPLATES / "claude-dir" / name, repo / ".claude" / name, True) for name in files_under(TEMPLATES / "claude-dir")]
    pairs += [(TEMPLATES / "githooks" / name, repo / ".git" / "hooks" / name, False) for name in ("pre-commit", "commit-msg")]
    for project in projects:
        pairs.append((TEMPLATES / "CLAUDE.md", project / "CLAUDE.md", True))
        pairs += [(TEMPLATES / "claude-dir" / name, project / ".claude" / name, True) for name in ("settings.json", "copilot-hook.sh")]
    return [(s, t, k) for s, t, k in pairs if not t.is_file() or not filecmp.cmp(str(s), str(t), shallow=False)]


def projects_in(repo, inside):
    found = sorted(p.parent for p in inside.rglob("discovery.md") if ".git" not in p.parts)
    if not found:
        raise Problem("no project found in %s" % inside)
    return found


def main(argv):
    dry = "--dry-run" in argv
    args = [a for a in argv if a != "--dry-run"]
    if len(args) != 1 or not re.fullmatch(r"customers/%s(?:/%s)*/?" % (SLUG, SLUG), args[0]):
        print(__doc__)
        return 1
    if Path("/.dockerenv").exists() or Path("/opt/copilot").is_dir():
        raise Problem("run this on your Mac, not in the container")
    inside = (ROOT / args[0]).resolve()
    customer = args[0].split("/")[1]
    repo = ROOT / "customers" / customer
    if not (repo / ".git").exists() or not inside.is_dir() or repo.resolve() not in [inside] + list(inside.parents):
        raise Problem("%s is not a customer project" % args[0])
    # Customer folders are untrusted on the Mac: check the repository before any Git command runs there.
    if subprocess.run([sys.executable, str(ROOT / "scripts" / "sandbox.py"), "check", "customers/" + customer]).returncode:
        raise Problem("the repository check failed, so nothing was changed")
    projects = projects_in(repo, inside)
    changes = plan(repo, projects)
    if not changes:
        print("Already up to date: %d project(s)." % len(projects))
        return 0
    tracked = [t for _s, t, k in changes if k]
    dirty = git(repo, "status", "--porcelain", "--", *[str(t.relative_to(repo)) for t in tracked if t.exists()])
    if dirty.strip():
        raise Problem("these files have uncommitted changes. Commit or discard them first:\n" + dirty)
    print("Files that will be replaced from templates/:")
    for source, target, _k in changes:
        print("  %s %s" % ("new    " if not target.exists() else "changed", target.relative_to(ROOT)))
    if dry:
        print("Dry run: nothing changed.")
        return 0
    if not (sys.stdin.isatty() and input("Replace them? Type 'yes': ").strip() == "yes"):
        print("Nothing changed.")
        return 1
    for source, target, _k in changes:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(source), str(target))
        if target.parent.name == "hooks" or target.suffix == ".sh":
            target.chmod(0o755)
    names = [str(t.relative_to(repo)) for t in tracked]
    if names:
        git(repo, "add", "--", *names)
        message = ("chore(%s): update project rules and guardrails\n\nWhat changed:\n- Replaced %d file(s) with the current "
                   "versions from templates/\n- Projects: %s\n\nWhy:\n- Apply the current copilot rules to existing work\n"
                   % (customer, len(names), ", ".join(p.name for p in projects)))
        done = subprocess.run(["git", "-C", str(repo), "commit", "-q", "-F", "-", "--"] + names, input=message, text=True, capture_output=True)
        if done.returncode:
            raise Problem("the files were replaced but not committed: " + done.stderr.strip())
    print("Updated and committed. Back up with scripts/backup-customer.sh when ready.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Problem as error:
        print("Error: %s" % error, file=sys.stderr)
        sys.exit(1)
