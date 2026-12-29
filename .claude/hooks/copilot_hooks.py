#!/usr/bin/env python3
"""Guardrails for the Okta AI SE Copilot. Standard library only, Python 3.9+.

Claude Code hooks (JSON on stdin, exit 2 blocks and stderr explains why):
  pre-tool   block secrets, unsafe Git commands and access to other customers
  post-tool  run the offline citation audit after adr.md / handoff-guide.md /
             references.json is edited
  stop       block once if this session left uncommitted changes
Git hooks (any non-zero exit blocks the commit):
  pre-commit scan staged content for secrets
  commit-msg enforce the commit message format

These are guardrails, not a sandbox: a Bash command can be written in ways that
text matching cannot see. The Git hooks are the backstop for commits.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CUSTOMERS = ROOT / "customers"

SECRET_PATTERNS = [
    ("private key", re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----(?:\\n|\s)+[A-Za-z0-9+/=]{20,}")),
    ("private JWK", re.compile(r'"d"\s*:\s*"[A-Za-z0-9_-]{40,}"')),
    ("Okta API token", re.compile(r"(?<![A-Za-z0-9_-])00[A-Za-z0-9_-]{40}(?![A-Za-z0-9_-])")),
    ("signed JWT", re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{20,}")),
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,})")),
]
ASSIGNED_SECRET = re.compile(
    r"(?i)(?:client_?secret|api_?token|access_?token|refresh_?token|password)[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9_\-+/=.~]{20,})"
)
PLACEHOLDER = re.compile(r"(?i)your|example|placeholder|change_?me|redacted|dummy|xxxx|^(?:var|local|data|module|os|process|self|config|settings|env)\.")
SECRET_FILES = re.compile(
    r"(?i)(?:^|/)(?:\.env(?:\..+)?|[^/]*\.tfvars(?:\.json)?|[^/]*\.tfstate(?:\..+)?|[^/]*\.(?:pem|key|p8|p12|pfx|jks))$"
)
CITED_FILES = {"adr.md", "handoff-guide.md", "references.json"}
COMMIT_SUBJECT = re.compile(r"^(?:feat|docs|fix|chore|refactor)\([a-z0-9][a-z0-9._-]*\): \S.*$")


def block(message, code=2):
    print("Blocked by copilot guardrails: " + message, file=sys.stderr)
    sys.exit(code)


def find_secret(text):
    for name, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            return name
    for match in ASSIGNED_SECRET.finditer(text):
        value = match.group(1)
        # Code such as client_secret=get_secret_from_vault has no digits.
        if not PLACEHOLDER.search(value) and re.search(r"\d", value):
            return "hard-coded credential"
    return None


def is_secret_file(path):
    path = str(path)
    return bool(SECRET_FILES.search(path)) and not path.endswith(".example")


def git(repo, *args, binary=False):
    result = subprocess.run(["git", "-C", str(repo)] + list(args), capture_output=True)
    if result.returncode:
        return None
    return result.stdout if binary else result.stdout.decode("utf-8", "replace")


def customer_of(path):
    """Return the customer folder name that owns a path, or None."""
    try:
        parts = Path(path).resolve().relative_to(CUSTOMERS.resolve()).parts
    except ValueError:
        return None
    return parts[0] if parts else None


# ---------------------------------------------------------------- session state
def session_repos(start):
    repos = []
    for folder in (start, ROOT):
        top = git(folder, "rev-parse", "--show-toplevel")
        if top and Path(top.strip()).resolve() not in repos:
            repos.append(Path(top.strip()).resolve())
    return repos


def dirty_files(repo):
    """Map each uncommitted path to a hash of its current content."""
    out = git(repo, "status", "--porcelain=v1", "-z", "-uall", "--no-renames", binary=True) or b""
    files = {}
    for entry in out.split(b"\0"):
        if len(entry) < 4:
            continue
        name = entry[3:].decode("utf-8", "surrogateescape")
        target = repo / name
        files[name] = hashlib.sha256(target.read_bytes()).hexdigest() if target.is_file() else "deleted"
    return files


def state_file(repo, session):
    git_dir = git(repo, "rev-parse", "--absolute-git-dir")
    safe = re.sub(r"[^A-Za-z0-9-]", "", session) or "unknown"
    return Path(git_dir.strip()) / "copilot" / (safe + ".json") if git_dir else None


def snapshot(start, session):
    """Before the first tool call, record what was already uncommitted."""
    for repo in session_repos(start):
        path = state_file(repo, session)
        if path and not path.exists():
            path.parent.mkdir(exist_ok=True)
            path.write_text(json.dumps(dirty_files(repo)), encoding="utf-8")


# ----------------------------------------------------------- Claude Code hooks
def check_bash(command, start, own):
    if re.search(r"\bgit\b[^|;&\n]*\badd\b[^|;&\n]*\s(?:-A|--all|-u|--update|\.|:/|\*)(?=\s|$|[;&|])", command):
        block("stage files by name. 'git add -A', 'git add .' and similar are not allowed.")
    if re.search(r"\bgit\b[^|;&\n]*\bcommit\b[^|;&\n]*\s(?:--no-verify|-[a-zA-Z]*n[a-zA-Z]*)(?=\s|$)", command):
        block("commit hooks cannot be skipped.")
    if re.search(r"\bgit\b[^|;&\n]*\bcommit\b[^|;&\n]*\s(?:--all|-[b-zB-Z]*a[a-zA-Z]*)(?=\s|$)", command):
        block("'git commit -a' stages every tracked change. Stage files by name.")
    if re.search(r"core\.hooksPath", command):
        block("the Git hook location cannot be changed by the AI.")
    if re.search(r"\bgit\b[^|;&\n]*\badd\b[^|;&\n]*\s(?:-f|--force)\b", command):
        block("forced staging bypasses .gitignore.")
    if re.search(r"review_claims\.py\b[^|;&\n]*\s--accept\b", command):
        block("only a person may accept a claim. Show the user the claim and its source, then ask them to run --accept in their own terminal.")
    record = writes_record(command)
    if record:
        block(RECORDS[record])
    secret = find_secret(command)
    if secret:
        block("the command contains a " + secret + ". Load it from an environment variable.")
    if own and CUSTOMERS.is_dir():
        for other in CUSTOMERS.iterdir():
            if other.name == own or not other.is_dir():
                continue
            name = re.escape(other.name)
            absolute = re.escape(str(other.resolve()))
            if re.search(r"(?:customers/|\.\./)" + name + r"(?=$|[/\s\"';|&)])|" + absolute + r"(?=$|[/\s\"';|&)])", command):
                block("this session belongs to customer '" + own + "' and may not access '" + other.name + "'.")


READERS = re.compile(r"\s*(?:git|cat|head|tail|less|jq|grep|ls|wc|diff|python3?\s+\S*review_claims\.py)\b")


RECORDS = {
    "claim-review.json": "claim-review.json is written only by review_claims.py.",
    "trusted-sources.project.json": "trusted-sources.project.json is a record kept by the user's trust-source.sh. "
                                    "If a source should be trusted, show the user the command to run in their own terminal.",
}


def writes_record(command):
    """The protected record a command could change, or None.

    Heredoc bodies are text, such as a commit message, so they are left out.
    Reading, diffing and staging the files stay allowed.
    """
    command = re.sub(r"(?s)<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?\n\s*\2[ \t]*(?=\n|$)", "<<HEREDOC", command)
    for name in RECORDS:
        if re.search(r">>?\s*['\"]?[^\s;&|'\"]*" + re.escape(name), command):
            return name
        for part in re.split(r"[;&|\n]+", command):
            if name in part and not READERS.match(part):
                return name
    return None


def writes_review_record(command):
    return writes_record(command) == "claim-review.json"


def pre_tool(event, start):
    session = event.get("session_id", "")
    snapshot(start, session)
    tool = event.get("tool_name", "")
    data = event.get("tool_input") or {}
    own = customer_of(start)
    if tool == "Bash":
        check_bash(data.get("command", ""), start, own)
        return
    writing = tool in {"Write", "Edit", "MultiEdit", "NotebookEdit"}
    raw = data.get("file_path") or data.get("notebook_path") or data.get("path")
    if raw:
        target = Path(raw)
        if not target.is_absolute():
            target = Path(event.get("cwd") or start) / target
        owner = customer_of(target)
        if own and owner and owner != own:
            block("this session belongs to customer '" + own + "' and may not access '" + owner + "'.")
        if own and not owner and tool in {"Grep", "Glob", "Read"}:
            resolved = target.resolve()
            if resolved == CUSTOMERS.resolve() or (tool != "Read" and resolved in CUSTOMERS.resolve().parents):
                block("searching this folder would include other customers. Search inside your own project or templates/.")
        if writing and not own and owner:
            block("start Claude Code inside the customer project to edit its files.")
        if writing and target.name in RECORDS:
            block(RECORDS[target.name])
        if writing and is_secret_file(target):
            block(target.name + " is a secret file. Write a .example version with placeholders.")
    if writing:
        secret = find_secret("\n".join(strings(data)))
        if secret:
            block("the content contains a " + secret + ". Use a placeholder.")


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def post_tool(event, start):
    raw = (event.get("tool_input") or {}).get("file_path")
    if not raw:
        return
    edited = Path(raw)
    if edited.name not in CITED_FILES or not customer_of(edited):
        return
    refs = edited.parent / "references.json"
    if edited.name == "references.json":
        command = ["--registry-only", str(refs)]
    else:
        command = ["--offline", str(edited), str(refs)]
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "verify_citations.py")] + command,
        capture_output=True, text=True,
    )
    if result.returncode:
        print("Citation audit found problems. Fix them before the next gate:\n" + result.stdout + result.stderr, file=sys.stderr)
        sys.exit(2)


def stop(event, start):
    # True means this hook already blocked once in this turn. Blocking again
    # could loop, so the user is warned through stdout instead.
    repeated = event.get("stop_hook_active")
    pending = []
    for repo in session_repos(start):
        path = state_file(repo, event.get("session_id", ""))
        if not path or not path.exists():
            continue
        before = json.loads(path.read_text(encoding="utf-8"))
        for name, digest in sorted(dirty_files(repo).items()):
            if before.get(name) != digest:
                pending.append(str(repo / name))
    if not pending:
        return
    listing = "\n".join("- " + item for item in pending[:20])
    if repeated:
        print(json.dumps({"systemMessage": "Uncommitted changes remain:\n" + listing}))
        return
    block("commit these changes using templates/skills/git-committer.md. If one is not yours, leave it and tell the user:\n" + listing)


# ------------------------------------------------------------------- Git hooks
def pre_commit(_args):
    repo = Path(git(".", "rev-parse", "--show-toplevel").strip())
    names = git(repo, "diff", "--cached", "--name-only", "--no-renames", "--diff-filter=ACMT", "-z", binary=True) or b""
    problems = []
    for raw in filter(None, names.split(b"\0")):
        name = raw.decode("utf-8", "surrogateescape")
        if repo.resolve() == ROOT and name.startswith("customers/"):
            problems.append(name + ": customer files belong in the customer's own repository")
            continue
        if is_secret_file(name):
            problems.append(name + ": secret file type")
            continue
        content = git(repo, "show", ":" + name, binary=True) or b""
        secret = find_secret(content.decode("utf-8", "replace"))
        if secret:
            problems.append(name + ": contains a " + secret)
    if problems:
        block("\n- " + "\n- ".join(problems), 1)


def commit_msg(args):
    text = Path(args[0]).read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if not line.startswith("#")]
    subject = lines[0] if lines else ""
    if subject.startswith(("Merge ", "Revert ")):
        return
    problems = []
    if not COMMIT_SUBJECT.match(subject):
        problems.append("subject must be <type>(<scope>): <title>, with type feat, docs, fix, chore or refactor")
    if len(subject) > 72:
        problems.append("subject is %d characters; the limit is 72" % len(subject))
    body = "\n".join(lines[1:])
    for heading in ("What changed:", "Why:"):
        if not re.search(r"^" + re.escape(heading) + r"\s*\n+\s*- \S", body, re.M):
            problems.append("body needs '" + heading + "' followed by at least one bullet")
    if problems:
        block("\n- " + "\n- ".join(problems), 1)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "pre-commit":
        return pre_commit(sys.argv[2:])
    if mode == "commit-msg":
        return commit_msg(sys.argv[2:])
    handler = {"pre-tool": pre_tool, "post-tool": post_tool, "stop": stop}.get(mode)
    if not handler:
        block("unknown hook mode '" + mode + "'.")
    try:
        event = json.load(sys.stdin)
        start = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".").resolve()
        handler(event, start)
    except SystemExit:
        raise
    except Exception as exc:  # A broken guardrail must not silently allow work.
        block("hook error: %s: %s" % (type(exc).__name__, exc))


if __name__ == "__main__":
    main()
