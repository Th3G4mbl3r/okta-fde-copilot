#!/usr/bin/env python3
"""Run, back up, share and move customer projects safely.

Use the wrappers: open-project.sh, backup-customer.sh, sync-customer.sh,
restore-customer.sh, move-check.sh, export-state.sh, import-state.sh and
connect-second-brain.sh.
Runs on your Mac, outside the container. Standard library only, Python 3.9+.

Trust rule: a container can write to its customer's folder, so treat everything
there as untrusted. Never run ordinary Git commands or project scripts in it
from your Mac. A planted Git setting or hook would run with your access.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_citations as vc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".sandbox"  # Ignored by Git and never mounted.
SLUG = r"[a-z0-9][a-z0-9_-]*"
CORE_MOUNTS = [".copilot-root", ".gitignore", ".claude", "CLAUDE.md", "ARCHITECTURE_PLAN.md", "docs", "scripts", "templates", "tests"]
CLAUDE_HOSTS = ["api.anthropic.com", "claude.ai", "platform.claude.com"]
PACKAGE_HOSTS = ["pypi.org", "files.pythonhosted.org", "registry.npmjs.org"]
DEFAULT_SCOPES = "okta.users.read okta.groups.read okta.apps.read okta.policies.read okta.logs.read"
HOSTNAME = re.compile(r"^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
PROXY = "http://egress:3128"
SAFE_CONFIG = re.compile(
    r"^(?:core\.(?:repositoryformatversion|filemode|bare|logallrefupdates|ignorecase|precomposeunicode|symlinks)"
    r"|user\.(?:name|email)|branch\..+\.(?:remote|merge)|remote\..+\.fetch)$")
SAFE_REMOTE = re.compile(r"^(?:https://[A-Za-z0-9.-]+(?::\d+)?/|ssh://[A-Za-z0-9._@:-]+/|[A-Za-z0-9._-]+@[A-Za-z0-9.-]+:)[A-Za-z0-9._/~-]+$")


class Problem(Exception):
    pass


def run(*command, **options):
    return subprocess.run([str(part) for part in command], **dict({"capture_output": True, "text": True}, **options))


def must(*command, **options):
    done = run(*command, **options)
    if done.returncode:
        raise Problem("%s failed: %s" % (" ".join(str(c) for c in command[:3]), (done.stderr or done.stdout or "").strip()[-800:]))
    return done.stdout or ""


# ------------------------------------------------------------- untrusted repos
def check_repo(repo):
    """Raise if this repository could run something when Git is used on it."""
    git_dir = repo / ".git"
    problems = []
    if repo.is_symlink() or git_dir.is_symlink() or not git_dir.is_dir():
        raise Problem("%s is not an ordinary Git repository" % repo)
    for name in ("commondir", "gitdir", "config.worktree", "objects/info/alternates", "objects/info/http-alternates"):
        if os.path.lexists(str(git_dir / name)):
            problems.append(".git/%s redirects Git to other settings or files" % name)
    for name in ("config", "HEAD", "index", "hooks", "objects", "refs"):
        if (git_dir / name).is_symlink():
            problems.append(".git/%s is a symbolic link" % name)
    config = run("git", "config", "--file", git_dir / "config", "--no-includes", "--list", "-z", cwd="/")
    if config.returncode:
        problems.append(".git/config cannot be read")
    for entry in filter(None, config.stdout.split("\0")):
        key, _, value = entry.partition("\n")
        remote = re.match(r"^remote\..+\.(?:url|pushurl)$", key)
        if not (SAFE_CONFIG.match(key) or (key == "core.hookspath" and value == ".git/hooks") or (remote and SAFE_REMOTE.match(value))):
            problems.append("unexpected Git setting: %s" % key)
    expected = ROOT / "templates" / "githooks"
    if (git_dir / "hooks").is_dir():
        for hook in (git_dir / "hooks").iterdir():
            if hook.name.endswith(".sample"):
                continue
            source = expected / hook.name
            if hook.is_symlink() or not source.is_file() or hook.read_bytes() != source.read_bytes():
                problems.append("unexpected Git hook: %s" % hook.name)
    if not problems:
        index = run("git", "-C", repo, "ls-files", "-s", "-z")
        if index.returncode or any(line.startswith("160000 ") for line in index.stdout.split("\0")):
            problems.append("the index is unreadable or contains a nested repository")
    if problems:
        raise Problem("Do not use Git in %s from your Mac. It may have been tampered with:\n- %s" % (repo, "\n- ".join(problems)))


def customer_repo(path):
    match = re.match(r"^(?:\./)?customers/(%s)(?:/.*)?$" % SLUG, path.rstrip("/"))
    if not match:
        raise Problem("expected customers/<customer>, with lowercase letters, digits, '-' or '_'")
    repo = ROOT / "customers" / match.group(1)
    if (ROOT / "customers").is_symlink() or not repo.is_dir():
        raise Problem("customer folder not found: %s" % repo)
    return match.group(1), repo


def is_running(customer):
    if not shutil.which("docker"):
        return False
    return bool(run("docker", "ps", "-q", "--filter", "name=^okta-copilot-%s$" % customer).stdout.strip())


# -------------------------------------------------------------------- settings
def load_settings(customer):
    path = LOCAL / (customer + ".json")
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def save_private(path, text):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(text)


def clean_host(text):
    host = re.sub(r"^https://", "", text.strip().lower()).rstrip("/.")
    if not HOSTNAME.match(host):
        raise Problem("not a valid host name: %s" % text)
    return host


def configure(customer):
    if not sys.stdin.isatty():
        raise Problem("no settings for this customer yet. Run this command in your own terminal.")
    old = load_settings(customer) or {}
    print("Settings for '%s'. They stay on this Mac, outside Git." % customer)
    org = input("Okta org address, e.g. acme-demo.oktapreview.com [%s] (blank to skip): " % old.get("okta_org", "none")).strip() or old.get("okta_org", "")
    client = ""
    if org:
        org = clean_host(org)
        client = input("Client ID for Okta MCP [%s] (blank to skip): " % (old.get("okta_client_id") or "none")).strip() or old.get("okta_client_id", "")
        if client and not re.match(r"^[A-Za-z0-9_-]{5,100}$", client):
            raise Problem("that does not look like a client ID")
    settings = {"okta_org": org, "okta_client_id": client, "okta_scopes": old.get("okta_scopes", DEFAULT_SCOPES)}
    save_private(LOCAL / (customer + ".json"), json.dumps(settings, indent=2) + "\n")
    return settings


def mcp_config(settings):
    if not (settings.get("okta_org") and settings.get("okta_client_id")):
        return {"mcpServers": {}}
    org = settings["okta_org"]
    return {"mcpServers": {"okta-mcp-server": {"type": "stdio", "command": "okta-mcp-server", "args": [], "env": {
        "OKTA_ORG_URL": "https://" + org, "OKTA_CLIENT_ID": settings["okta_client_id"], "OKTA_SCOPES": settings.get("okta_scopes", DEFAULT_SCOPES),
        "PYTHON_KEYRING_BACKEND": "keyrings.alt.file.PlaintextKeyring", "XDG_DATA_HOME": "/state/okta/" + org, "HTTPS_PROXY": PROXY}}}}


def project_sources(settings):
    """This customer's own trusted sources, checked. They stay in .sandbox/."""
    sources = settings.get("trusted_sources", [])
    for source in sources:
        problem = vc.source_problem(source)
        if problem:
            raise Problem("in .sandbox settings: %s" % problem)
    return sources


def allowed_hosts(settings, packages, extra):
    sources = json.loads((ROOT / "templates" / "trusted-sources.json").read_text(encoding="utf-8"))["sources"]
    sources = sources + project_sources(settings)
    # github.com would allow uploads. Pinned files are read from the raw host.
    hosts = {"raw.githubusercontent.com" if s["host"] == "github.com" else s["host"] for s in sources}
    hosts.update(CLAUDE_HOSTS)
    if settings.get("okta_org"):
        hosts.add(clean_host(settings["okta_org"]))
    if packages:
        hosts.update(PACKAGE_HOSTS)
    hosts.update(clean_host(host) for host in extra)
    return sorted(hosts)


# ------------------------------------------------------------------- container
def image_tag():
    digest = hashlib.sha256()
    for path in sorted((ROOT / "sandbox").iterdir()):
        if path.is_file() and not path.name.startswith("."):
            digest.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return "okta-copilot:" + digest.hexdigest()[:12]


def mount(source, target, readonly):
    if "," in str(source) or '"' in str(source):
        raise Problem("the workspace path cannot contain a comma or quotation mark")
    return ["--mount", "type=bind,source=%s,target=%s%s" % (source, target, ",readonly" if readonly else "")]


def hardening(memory):
    return ["--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--read-only", "--init", "--pids-limit", "1024", "--memory", memory]


def git_identity():
    values = [run("git", "config", "--global", key, cwd="/").stdout.strip() for key in ("user.name", "user.email")]
    if not all(values):
        raise Problem("set your identity first: git config --global user.name ... and user.email ...")
    return values


def second_brain(check_first=True):
    """The Second Brain folders to mount, or none if it is not connected."""
    path = LOCAL / "second-brain.json"
    if not path.is_file():
        return []
    vault = Path(json.loads(path.read_text(encoding="utf-8"))["path"])
    folders = [vault / "wiki", vault / "okf"]
    tool = vault / "tools" / "brain.py"
    if any(f.is_symlink() or not f.is_dir() for f in folders) or not tool.is_file():
        raise Problem("the Second Brain at %s is missing wiki/, okf/ or tools/brain.py. Reconnect it with scripts/connect-second-brain.sh, or add --no-second-brain." % vault)
    if check_first:
        # These files are live, so an unfinished edit would be visible to this customer.
        done = run(sys.executable, tool, "check", "--quiet", cwd=str(vault))
        if done.returncode:
            raise Problem("the Second Brain was not opened, because its own check failed. Fix it, or add --no-second-brain.\n" + (done.stderr or done.stdout).strip()[-1500:])
    return folders


def connect_second_brain(args):
    vault = Path(args.path).expanduser().resolve()
    if vault == ROOT or ROOT in vault.parents or vault in ROOT.parents:
        raise Problem("keep the Second Brain outside this workspace")
    mount(vault, "/second-brain", True)
    if not (vault / "tools" / "brain.py").is_file():
        raise Problem("that folder has no tools/brain.py. Add the Second Brain update first.")
    save_private(LOCAL / "second-brain.json", json.dumps({"path": str(vault)}) + "\n")
    second_brain()
    print("Connected. Every customer session can now read wiki/ and okf/ at /second-brain, and cannot change them.")
    return 0


def session_command(customer, repo, project, image, names, interactive, memory, mode, claude_args, brain=()):
    inside = "/workspace/customers/" + customer
    workdir = inside + "/" + project.relative_to(repo).as_posix()
    command = ["docker", "run", "--rm", "-i"] + (["-t"] if interactive else []) + ["--name", names["main"], "--label", "okta-copilot=" + customer]
    # 127.0.0.1 is a dead end: only names on the private network resolve.
    command += ["--network", names["inner"], "--dns", "127.0.0.1"] + hardening(memory)
    command += ["--tmpfs", "/tmp:rw,exec,nosuid,nodev,size=1g", "--mount", "type=volume,source=okta-copilot-%s-state,target=/state" % customer]
    for name in CORE_MOUNTS:
        command += mount(ROOT / name, "/workspace/" + name, True)
    command += mount(repo, inside, False)
    # .git is its own mount so that it cannot be renamed and replaced.
    command += mount(repo / ".git", inside + "/.git", False)
    command += mount(repo / ".git" / "config", inside + "/.git/config", True) + mount(repo / ".git" / "hooks", inside + "/.git/hooks", True)
    guarded = {repo / ".claude", project / ".claude"}
    for discovery in repo.rglob("discovery.md"):
        if ".git" not in discovery.parts:
            guarded.add(discovery.parent / ".claude")
    for folder in sorted(guarded):
        if folder.is_symlink():
            raise Problem("%s is a symbolic link" % folder)
        if folder.is_dir():
            command += mount(folder, inside + "/" + folder.relative_to(repo).as_posix(), True)
    command += mount(names["mcp"], "/run/copilot/mcp.json", True)
    # Always mounted, even when empty, so the scripts inside never look elsewhere.
    command += mount(names["trust"], "/run/copilot/trusted-sources.json", True)
    for folder in brain:
        command += mount(folder, "/second-brain/" + folder.name, True)
    name, email = git_identity()
    env = {
        "HOME": "/state/home", "CLAUDE_CONFIG_DIR": "/state/claude", "COPILOT_CUSTOMER": customer, "OKTA_COPILOT_ROOT": "/workspace",
        "HTTPS_PROXY": PROXY, "https_proxy": PROXY, "HTTP_PROXY": PROXY, "http_proxy": PROXY, "NO_PROXY": "localhost,127.0.0.1", "no_proxy": "localhost,127.0.0.1",
        "NODE_USE_ENV_PROXY": "1", "TF_CLI_CONFIG_FILE": "/opt/copilot/terraformrc", "PYTHONDONTWRITEBYTECODE": "1",
        "DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "ENABLE_CLAUDEAI_MCP_SERVERS": "false",
        "GIT_AUTHOR_NAME": name, "GIT_COMMITTER_NAME": name, "GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_EMAIL": email,
        "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "safe.directory", "GIT_CONFIG_VALUE_0": inside,
        "TERM": os.environ.get("TERM", "xterm-256color"),
    }
    if mode == "shell":
        env["COPILOT_SHELL"] = "1"
    for key in sorted(env):
        command += ["--env", "%s=%s" % (key, env[key])]
    command += ["--workdir", workdir, image]
    return command + (["/opt/copilot/self_test.sh"] if mode == "test" else ["/opt/copilot/start.sh"] + claude_args)


def remove_leftovers(names):
    run("docker", "rm", "-f", names["proxy"])
    for network in (names["inner"], names["outer"]):
        run("docker", "network", "rm", network)


def start_proxy(names, image, hosts):
    must("docker", "network", "create", "--internal", "-o", "com.docker.network.bridge.gateway_mode_ipv4=isolated", names["inner"])
    must("docker", "network", "create", names["outer"])
    must("docker", "create", "--name", names["proxy"], "--network", names["outer"], *hardening("256m"), image,
         "python3", "/opt/copilot/egress_proxy.py", *hosts)
    must("docker", "network", "connect", "--alias", "egress", names["inner"], names["proxy"])
    must("docker", "start", names["proxy"])
    for _ in range(40):
        logs = run("docker", "logs", names["proxy"])
        if "READY" in logs.stdout:
            return
        time.sleep(0.25)
    raise Problem("the network proxy did not start: " + (logs.stdout + logs.stderr)[-400:])


def require_docker():
    if not shutil.which("docker"):
        raise Problem("Docker was not found. Install or start Docker Desktop.")
    version = run("docker", "version", "--format", "{{.Server.Version}}")
    if version.returncode:
        raise Problem("Docker is not running. Start Docker Desktop and try again.")
    if int(re.match(r"\d*", version.stdout.strip()).group(0) or 0) < 28:
        raise Problem("Docker Engine 28 or later is needed for the isolated network. Update Docker Desktop.")


def ensure_image(image):
    if run("docker", "image", "inspect", image).returncode:
        print("Building the shared image. This happens once, and again after updates.")
        must("docker", "build", "--tag", image, ROOT / "sandbox", capture_output=False)


def open_project(args, claude_args):
    customer, repo = customer_repo(args.project)
    relative = args.project.rstrip("/")
    relative = relative[2:] if relative.startswith("./") else relative
    if not re.match(r"^customers/%s(?:/%s)+$" % (SLUG, SLUG), relative):
        raise Problem("expected customers/<customer>/<project>")
    project = ROOT / relative
    if project.resolve() != project or not (project / "discovery.md").is_file() or not (project / ".claude" / "settings.json").is_file():
        raise Problem("%s is not a project. Create it with scripts/new-project.sh." % relative)
    check_repo(repo)
    if not (args.skip_sync_check or args.test or args.dry_run):
        warn_if_behind(customer)
    settings = configure(customer) if args.configure else load_settings(customer)
    if settings is None:
        settings = {} if args.test or args.dry_run else configure(customer)
    hosts = allowed_hosts(settings, args.allow_packages, args.allow_host)
    base = "okta-copilot-" + customer
    names = {"main": base, "proxy": base + "-egress", "inner": base + "-net", "outer": base + "-out", "mcp": LOCAL / "run" / (customer + ".mcp.json"),
             "trust": LOCAL / "run" / (customer + ".trust.json")}
    image = image_tag()
    mode = "test" if args.test else "shell" if args.shell else "claude"
    brain = [] if args.no_second_brain else second_brain(not args.dry_run)
    command = session_command(customer, repo, project, image, names, sys.stdin.isatty() and sys.stdout.isatty(), args.memory, mode, claude_args, brain)
    print("Second Brain: " + ("wiki and okf, read-only" if brain else "not available in this session"))
    print("Approved sites: " + ", ".join(hosts))
    if args.dry_run:
        print(" \\\n  ".join(command))
        return 0

    require_docker()
    if is_running(customer):
        raise Problem("a session for '%s' is already open. Close it first." % customer)
    ensure_image(image)
    save_private(names["mcp"], json.dumps(mcp_config(settings)))
    save_private(names["trust"], json.dumps({"sources": project_sources(settings)}))
    remove_leftovers(names)
    try:
        start_proxy(names, image, hosts)
        code = subprocess.run([str(part) for part in command]).returncode
        logs = run("docker", "logs", names["proxy"]).stdout.splitlines()
        blocked = sorted({line for line in logs if line.startswith(("BLOCKED ", "FAILED "))})
        if blocked and mode != "test":
            print("\nNetwork requests that did not get through:\n  " + "\n  ".join(blocked[:30]))
    finally:
        remove_leftovers(names)
        names["mcp"].unlink()
        names["trust"].unlink()
    check_repo(repo)
    return code


# ----------------------------------------------------- backup, sync and restore
# Each customer has a private "store": a bare repository in .sandbox/backups that
# no container can reach. Everything going online or coming back passes through it.
def store_git(customer):
    return ["git", "--git-dir", str(LOCAL / "backups" / (customer + ".git"))]


def create_store(customer):
    store = LOCAL / "backups" / (customer + ".git")
    if not store.exists():
        store.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        must("git", "init", "--quiet", "--bare", "--template=", store)
        must(*store_git(customer), "symbolic-ref", "HEAD", "refs/heads/main")
    return store


def set_remote(customer, address):
    git = store_git(customer)
    if not SAFE_REMOTE.match(address):
        raise Problem("use an https:// or SSH repository address without a user name, password or token")
    has = run(*git, "remote", "get-url", "origin")
    if has.returncode == 0 and has.stdout.strip() != address:
        raise Problem("this customer already backs up to %s. To change it, run:\n  git --git-dir '%s' remote set-url origin <address>" % (has.stdout.strip(), git[2]))
    if has.returncode:
        must(*git, "remote", "add", "origin", address)


def anonymous_address(address):
    """The https address anyone could use to read this repository, or None for local paths."""
    ssh = re.match(r"^(?:ssh://)?(?:[A-Za-z0-9._-]+@)?([A-Za-z0-9.-]+)(?::\d+)?[:/](?!/)(.+?)/?$", address)
    if address.startswith("https://"):
        return address
    if ssh and not address.startswith(("/", ".", "file:")):
        return "https://%s/%s" % (ssh.group(1), ssh.group(2))
    return None


def publicly_readable(address):
    """True if the repository can be read with no sign-in, False if not, None if unknown.

    Customer repositories must stay private. Only the user makes one public, by hand."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="true", SSH_ASKPASS="true", GIT_CONFIG_NOSYSTEM="1")
    env.pop("GIT_SSH_COMMAND", None)
    try:
        # An empty credential.helper clears every helper, including the macOS keychain.
        found = run("git", "-c", "credential.helper=", "-c", "credential.interactive=never", "-c", "http.extraHeader=",
                    "ls-remote", "--heads", "--", address, env=env, timeout=20, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None
    if found.returncode == 0:
        return True
    text = found.stderr.lower()
    if any(word in text for word in ("authentication", "could not read username", "not found", "403", "401", "terminal prompts disabled")):
        return False
    return None


def check_private(customer, allow_public):
    address = run(*store_git(customer), "remote", "get-url", "origin").stdout.strip()
    anonymous = anonymous_address(address)
    if not anonymous:
        return
    state = publicly_readable(anonymous)
    if state and not allow_public:
        raise Problem("nothing was pushed, because anyone can read %s without signing in.\n"
                      "Customer repositories must be private. Make it private, then run this again.\n"
                      "If you made it public on purpose, add --allow-public." % anonymous)
    if state is None:
        print("Could not check that %s is private. Check it yourself before sharing work." % anonymous)


def has_remote(customer):
    return run(*store_git(customer), "remote", "get-url", "origin").returncode == 0


def commit_of(git, ref):
    return run(*git, "rev-parse", "--verify", "--quiet", ref + "^{commit}").stdout.strip()


def contains(git, older, newer):
    return run(*git, "merge-base", "--is-ancestor", older, newer).returncode == 0


def copy_to_store(repo, customer):
    # Git documents fetching as safe for an untrusted source folder. No '+', so
    # rewritten history is refused instead of replacing the backup.
    done = run(*store_git(customer), "fetch", "--quiet", "--no-tags", "--no-auto-maintenance", repo, "refs/heads/*:refs/heads/*")
    if done.returncode:
        raise Problem("the backup was not updated. If it says 'non-fast-forward', history was rewritten in the project:\n" + done.stderr.strip())


def fetch_online(customer):
    must(*store_git(customer), "fetch", "--quiet", "--no-tags", "--prune", "--no-auto-maintenance", "origin", "+refs/heads/*:refs/remotes/origin/*")


def compare(customer):
    """Return same, ahead, behind, apart or empty, for this Mac against online."""
    git = store_git(customer)
    mine, theirs = commit_of(git, "refs/heads/main"), commit_of(git, "refs/remotes/origin/main")
    if not theirs:
        return "empty"
    if mine == theirs:
        return "same"
    if contains(git, theirs, mine):
        return "ahead"
    return "behind" if contains(git, mine, theirs) else "apart"


def warn_if_behind(customer):
    """A quick look online, so two people do not change the same customer."""
    if not (LOCAL / "backups" / (customer + ".git")).is_dir() or not has_remote(customer):
        return
    git = store_git(customer)
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    env.setdefault("GIT_SSH_COMMAND", "ssh -oBatchMode=yes -oConnectTimeout=8")
    try:
        found = run(*git, "ls-remote", "origin", "refs/heads/main", env=env, timeout=15)
    except subprocess.TimeoutExpired:
        found = None
    if not found or found.returncode:
        print("Could not check online for a colleague's newer work. Run scripts/sync-customer.sh if unsure.")
        return
    online = found.stdout.split("\t")[0].strip()
    mine = commit_of(git, "refs/heads/main")
    if online and online != mine and not (commit_of(git, online) and contains(git, online, mine)):
        raise Problem("there is newer work online for '%s'. Run this first:\n  scripts/sync-customer.sh customers/%s\nOr add --skip-sync-check to open anyway." % (customer, customer))


def scan_new_commits(store):
    """Repeat the secret scan outside the container before anything is pushed."""
    sys.path.insert(0, str(ROOT / ".claude" / "hooks"))
    import copilot_hooks as hooks
    git = ["git", "--git-dir", str(store)]
    pushed = must(*git, "for-each-ref", "--format=%(objectname)", "refs/pushed", "refs/remotes/origin").split()
    commits = must(*git, "rev-list", "--branches", *(["--not"] + pushed if pushed else [])).split()
    seen, problems = set(), []
    for commit in commits:
        fields = must(*git, "diff-tree", "-r", "-m", "--root", "--no-commit-id", "--no-renames", "--diff-filter=ACMT", "-z", commit).split("\0")
        for meta, name in zip(fields[0::2], fields[1::2]):
            mode, blob = meta.split()[1], meta.split()[3]
            if (name, blob) in seen or mode == "160000":
                continue
            seen.add((name, blob))
            content = run(*git, "cat-file", "blob", blob, text=False).stdout.decode("utf-8", "replace")
            found = "secret file type" if hooks.is_secret_file(name) else hooks.find_secret(content)
            if found:
                problems.append("%s in commit %s: %s" % (name, commit[:10], found))
    if problems:
        raise Problem("nothing was pushed. Possible secrets:\n- " + "\n- ".join(problems[:20]))
    return len(commits)


def backup(args):
    customer, repo = customer_repo(args.customer)
    check_repo(repo)
    store = create_store(customer)
    git = store_git(customer)
    if args.remote:
        set_remote(customer, args.remote)
    copy_to_store(repo, customer)
    print("Backed up on this Mac: %s" % store)
    if not has_remote(customer):
        scan_new_commits(store)
        print("No online backup is set. Create a private repository for this customer, then run:\n  scripts/backup-customer.sh customers/%s <repository-address>" % customer)
        return 0
    fetch_online(customer)
    state = compare(customer)
    if state in ("behind", "apart"):
        raise Problem("nothing was pushed, because there is newer work online. Run:\n  scripts/sync-customer.sh customers/%s" % customer)
    count = scan_new_commits(store)
    check_private(customer, args.allow_public)
    must(*git, "push", "origin", "refs/heads/*:refs/heads/*", capture_output=False)
    for line in must(*git, "for-each-ref", "--format=%(objectname) %(refname:lstrip=2)", "refs/heads").splitlines():
        commit, name = line.split(" ", 1)
        must(*git, "update-ref", "refs/pushed/" + name, commit)
    print("Pushed %d new commit(s)." % count)
    return 0


def quiet_git(repo):
    """For a folder that passed check_repo. Turns off hooks as a second layer."""
    return ["git", "-C", str(repo), "--no-optional-locks", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]


def uncommitted(repo):
    return [entry[3:] for entry in must(*quiet_git(repo), "status", "--porcelain", "-z", "--no-renames", "-uall").split("\0") if entry]


def refuse_nested(git, commit):
    if any(line.startswith("160000 ") for line in must(*git, "ls-tree", "-r", "-z", commit).split("\0")):
        raise Problem("the online work contains a nested repository, so it was not brought in")


def sync(args):
    customer, repo = customer_repo(args.customer)
    if is_running(customer):
        raise Problem("a session for '%s' is open. Close it first." % customer)
    check_repo(repo)
    if not (LOCAL / "backups" / (customer + ".git")).is_dir() or not has_remote(customer):
        raise Problem("no online backup is set for '%s'. Run scripts/backup-customer.sh with its address first." % customer)
    git, here = store_git(customer), quiet_git(repo)
    if must(*here, "symbolic-ref", "--short", "HEAD").strip() != "main":
        raise Problem("switch to the main branch first: open the project with --shell and run 'git switch main'")
    if uncommitted(repo):
        raise Problem("commit your changes first: open the project with --shell, or ask Claude to commit them")
    copy_to_store(repo, customer)
    fetch_online(customer)
    state = compare(customer)
    if state in ("same", "empty"):
        print("Already up to date.")
        return 0
    if state == "ahead":
        print("Nothing new online. You have work to push: scripts/backup-customer.sh customers/%s" % customer)
        return 0
    if state == "apart" and not args.combine:
        raise Problem("both you and a colleague have new work, so nothing was changed. To take theirs as main and keep yours on a saved branch, run:\n"
                      "  scripts/sync-customer.sh --combine customers/%s" % customer)
    mine, theirs = commit_of(git, "refs/heads/main"), commit_of(git, "refs/remotes/origin/main")
    refuse_nested(git, theirs)
    changed = [n for n in must(*git, "diff", "--name-only", "-z", mine, theirs).split("\0") if n]
    must(*here, "fetch", "--quiet", "--no-tags", "--no-write-fetch-head", "--no-auto-maintenance", git[2], "+refs/remotes/origin/main:refs/copilot/incoming")
    if state == "behind":
        must(*here, "merge", "--quiet", "--ff-only", "refs/copilot/incoming")
        print("Brought in %s new commit(s)." % must(*git, "rev-list", "--count", mine + ".." + theirs).strip())
    else:
        saved = "saved/" + datetime.now().strftime("%Y%m%d-%H%M%S")
        must(*here, "branch", saved, "main")
        must(*here, "reset", "--quiet", "--hard", "refs/copilot/incoming")
        must(*git, "update-ref", "refs/heads/" + saved, mine)
        print("Took your colleague's work as main. Yours is safe on the branch '%s'.\nOpen the project and ask Claude to merge that branch into main." % saved)
    must(*here, "update-ref", "-d", "refs/copilot/incoming")
    must(*git, "update-ref", "refs/heads/main", theirs)
    guards = [n for n in changed if "/.claude/" in "/" + n or n.endswith("CLAUDE.md")]
    if guards:
        print("Review these, because they change how Claude behaves:\n  " + "\n  ".join(guards[:20]))
    return 0


def restore(args):
    match = re.match(r"^(?:\./)?customers/(%s)/?$" % SLUG, args.customer)
    if not match:
        raise Problem("expected customers/<customer>, with lowercase letters, digits, '-' or '_'")
    customer = match.group(1)
    repo, store = ROOT / "customers" / customer, LOCAL / "backups" / (customer + ".git")
    if (ROOT / "customers").is_symlink() or os.path.lexists(str(repo)) or store.exists():
        raise Problem("'%s' already exists on this Mac. To get newer work, use scripts/sync-customer.sh." % customer)
    if not SAFE_REMOTE.match(args.remote):
        raise Problem("use an https:// or SSH repository address without a user name, password or token")
    done = False
    try:
        create_store(customer)
        git = store_git(customer)
        set_remote(customer, args.remote)
        fetch_online(customer)
        commit = commit_of(git, "refs/remotes/origin/main")
        if not commit:
            raise Problem("that repository has no main branch")
        refuse_nested(git, commit)
        must(*git, "update-ref", "refs/heads/main", commit)
        repo.mkdir(parents=True)
        must("git", "init", "--quiet", "--template=", repo)
        must("git", "-C", repo, "symbolic-ref", "HEAD", "refs/heads/main")
        hooks = repo / ".git" / "hooks"
        hooks.mkdir(exist_ok=True)
        for hook in (ROOT / "templates" / "githooks").iterdir():
            shutil.copy(str(hook), str(hooks / hook.name))
            (hooks / hook.name).chmod(0o755)
        must("git", "-C", repo, "config", "core.hooksPath", ".git/hooks")
        here = quiet_git(repo)
        must(*here, "fetch", "--quiet", "--no-tags", "--no-write-fetch-head", store, "refs/heads/main:refs/copilot/incoming")
        must(*here, "reset", "--quiet", "--hard", "refs/copilot/incoming")
        must(*here, "update-ref", "-d", "refs/copilot/incoming")
        check_repo(repo)
        projects = sorted(p.parent.relative_to(ROOT).as_posix() for p in repo.rglob("discovery.md"))
        if not projects:
            raise Problem("that repository does not look like a customer repository: it has no project")
        done = True
    finally:
        if not done:
            shutil.rmtree(str(repo), ignore_errors=True)
            shutil.rmtree(str(store), ignore_errors=True)
    print("Restored '%s'. Projects:\n  %s" % (customer, "\n  ".join(projects)))
    print("Next: if you have an exported state file, run scripts/import-state.sh. Then open a project with scripts/open-project.sh.")
    return 0


# --------------------------------------------------------------- moving a Mac
PRIVATE = re.compile(r"(?i)^(?:\.env(?:\..+)?|.+\.tfvars(?:\.json)?|.+\.tfstate(?:\..+)?|.+\.(?:pem|key|p8|p12|pfx|jks))$")


def private_files(repo):
    """Files Git ignores that a live POC may need. Links are never followed."""
    found = []
    for folder, folders, names in os.walk(str(repo)):
        folders[:] = sorted(f for f in folders if f not in (".git", "node_modules", ".venv", ".terraform"))
        for name in sorted(names):
            path = Path(folder) / name
            if PRIVATE.match(name) and not name.endswith((".example", ".lock.info")) and path.is_file() and not path.is_symlink():
                found.append(path.relative_to(repo))
    return found


def move_check(_args):
    problems = 0

    def report(title, items):
        nonlocal problems
        print("\n" + title)
        for item in items:
            print("  - " + item)
        problems += len(items)
        if not items:
            print("  ready")

    core = []
    if must(*quiet_git(ROOT), "status", "--porcelain"):
        core.append("uncommitted changes. Commit them.")
    if not must(*quiet_git(ROOT), "remote").strip():
        core.append("no online repository. Add a private one and push.")
    else:
        count = must(*quiet_git(ROOT), "rev-list", "--count", "--branches", "--not", "--remotes").strip()
        if count != "0":
            core.append("%s commit(s) not pushed, as of the last push or fetch." % count)
    report("Core workspace", core)
    folder = ROOT / "customers"
    for repo in sorted(p for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []:
        customer, items = repo.name, []
        try:
            check_repo(repo)
            if is_running(customer):
                items.append("a session is open. Close it.")
            dirty = uncommitted(repo)
            if dirty:
                items.append("%d uncommitted file(s), e.g. %s" % (len(dirty), dirty[0]))
            git = store_git(customer)
            if not Path(git[2]).is_dir() or not has_remote(customer):
                items.append("no online backup. Run scripts/backup-customer.sh customers/%s <address>" % customer)
            else:
                pushed = must(*git, "for-each-ref", "--format=%(objectname)", "refs/pushed", "refs/remotes/origin").split()
                for line in must(*quiet_git(repo), "for-each-ref", "--format=%(objectname) %(refname:lstrip=2)", "refs/heads").splitlines():
                    commit, name = line.split(" ", 1)
                    if not any(commit_of(git, commit) and contains(git, commit, p) for p in pushed):
                        items.append("branch '%s' has work that is not backed up. Run scripts/backup-customer.sh customers/%s" % (name, customer))
            private = private_files(repo)
            if private:
                items.append("%d file(s) Git does not carry:\n      %s\n    Run scripts/export-state.sh customers/%s if a POC must stay live." % (len(private), "\n      ".join(map(str, private[:10])), customer))
        except Problem as problem:
            items.append(str(problem))
        report("Customer: " + customer, items)
    print("\nNever moved: Claude and Okta sign-ins, Claude conversation history, and settings in .sandbox/.")
    print("Nothing was changed. An export made earlier is not detected here.")
    print("\nREADY TO MOVE" if not problems else "\n%d item(s) to deal with before you move." % problems)
    return 0 if not problems else 1


def state_container(image, mounts, action):
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise Problem("run this in your own terminal, because it asks for a passphrase")
    command = ["docker", "run", "--rm", "-i", "-t", "--network", "none"] + hardening("512m") + ["--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=256m"]
    for item in mounts:
        command += mount(*item)
    return subprocess.run([str(c) for c in command + [image, "/opt/copilot/state.sh", action]]).returncode


def export_state(args):
    customer, repo = customer_repo(args.customer)
    if is_running(customer):
        raise Problem("a session for '%s' is open. Close it first." % customer)
    files = private_files(repo)
    if not files:
        print("Nothing to export: no Terraform state, .env, .tfvars or key files.")
        return 0
    print("These files will be encrypted into one file:\n  " + "\n  ".join(map(str, files)))
    print("\nUse a long passphrase and send it separately from the file. It cannot be recovered.")
    require_docker()
    image = image_tag()
    ensure_image(image)
    out = LOCAL / "exports"
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    target = out / ("%s-%s.age" % (customer, datetime.now().strftime("%Y%m%d-%H%M%S")))
    with tempfile.TemporaryDirectory(dir=str(out)) as folder:
        work = Path(folder)
        (work / "out").mkdir()
        (work / "files").write_bytes(b"".join(os.fsencode("./" + f.as_posix()) + b"\0" for f in files))
        code = state_container(image, [(repo, "/in", True), (work / "files", "/run/copilot/files", True), (work / "out", "/out", False)], "export")
        if code or not (work / "out" / "export.age").is_file():
            raise Problem("the export did not finish. No file was made.")
        os.replace(str(work / "out" / "export.age"), str(target))
    target.chmod(0o600)
    print("\nSaved: %s\nMove it yourself, for example with AirDrop or a USB drive. Then delete every copy after the import." % target)
    print("From now on, run Terraform on one Mac only. Two copies of the state will drift apart.")
    return 0


def import_state(args):
    customer, repo = customer_repo(args.customer)
    if is_running(customer):
        raise Problem("a session for '%s' is open. Close it first." % customer)
    source = Path(args.file).expanduser().resolve()
    if not source.is_file():
        raise Problem("file not found: %s" % source)
    require_docker()
    image = image_tag()
    ensure_image(image)
    LOCAL.mkdir(exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(dir=str(LOCAL)) as folder:
        out = Path(folder)
        if state_container(image, [(source, "/run/copilot/export.age", True), (out, "/out", False)], "import"):
            raise Problem("the file could not be opened. Check the passphrase. Nothing was changed.")
        print("Brought in:\n  " + "\n  ".join(place_files(out, repo)))
    print("Delete the .age file now. Run 'terraform plan' before any change, to confirm the state matches Okta.")
    return 0


def place_files(source, repo):
    """Copy only expected file types, into existing folders, replacing nothing."""
    plan, problems = [], []
    for folder, _folders, names in os.walk(str(source)):
        for name in names:
            path = Path(folder) / name
            relative = path.relative_to(source)
            target = repo / relative
            if path.is_symlink() or not path.is_file() or not PRIVATE.match(name) or ".git" in relative.parts:
                problems.append("%s is not an expected file" % relative)
            elif not target.parent.is_dir() or target.parent.resolve() != repo.resolve() / relative.parent:
                problems.append("%s has no matching folder here. Run scripts/sync-customer.sh first." % relative)
            elif os.path.lexists(str(target)) and (target.is_symlink() or target.read_bytes() != path.read_bytes()):
                problems.append("%s already exists here and is different" % relative)
            else:
                plan.append((path, target, relative))
    if problems or not plan:
        raise Problem("nothing was changed:\n- " + "\n- ".join(problems or ["the file is empty"]))
    for path, target, _relative in plan:
        shutil.copyfile(str(path), str(target))
        target.chmod(0o600)
    return sorted(str(item[2]) for item in plan)


def main(argv):
    claude_args = []
    if "--" in argv:
        split = argv.index("--")
        argv, claude_args = argv[:split], argv[split + 1:]
    parser = argparse.ArgumentParser(prog="sandbox.py")
    commands = parser.add_subparsers(dest="command", required=True)
    opened = commands.add_parser("open", prog="scripts/open-project.sh", epilog="Anything after -- goes to Claude Code, e.g. -- --continue")
    opened.add_argument("project", help="customers/<customer>/<project>")
    opened.add_argument("--configure", action="store_true", help="change this customer's Okta org or client ID")
    opened.add_argument("--allow-packages", action="store_true", help="also allow PyPI and npm for this session")
    opened.add_argument("--allow-host", action="append", default=[], metavar="HOST", help="also allow one site for this session")
    opened.add_argument("--skip-sync-check", action="store_true", help="open even if a colleague has backed up newer work")
    opened.add_argument("--no-second-brain", action="store_true", help="open without the Second Brain")
    opened.add_argument("--memory", default="4g", help="memory limit (default 4g)")
    group = opened.add_mutually_exclusive_group()
    group.add_argument("--test", action="store_true", help="check the sandbox instead of starting Claude")
    group.add_argument("--shell", action="store_true", help="open a shell instead of Claude")
    group.add_argument("--dry-run", action="store_true", help="print the container command and stop")
    backed = commands.add_parser("backup", prog="scripts/backup-customer.sh")
    backed.add_argument("customer", help="customers/<customer>")
    backed.add_argument("remote", nargs="?", help="private repository address, needed once")
    backed.add_argument("--allow-public", action="store_true", help="push even though anyone can read the repository (only if you made it public yourself)")
    synced = commands.add_parser("sync", prog="scripts/sync-customer.sh")
    synced.add_argument("customer", help="customers/<customer>")
    synced.add_argument("--combine", action="store_true", help="if both sides changed, keep your work on a saved branch and take theirs as main")
    restored = commands.add_parser("restore", prog="scripts/restore-customer.sh")
    restored.add_argument("customer", help="customers/<customer>, which must not exist yet")
    restored.add_argument("remote", help="the customer's private repository address")
    connected = commands.add_parser("connect-second-brain", prog="scripts/connect-second-brain.sh")
    connected.add_argument("path", help="the Second Brain folder, in quotes")
    commands.add_parser("move-check", prog="scripts/move-check.sh")
    exported = commands.add_parser("export-state", prog="scripts/export-state.sh")
    exported.add_argument("customer", help="customers/<customer>")
    imported = commands.add_parser("import-state", prog="scripts/import-state.sh")
    imported.add_argument("customer", help="customers/<customer>")
    imported.add_argument("file", help="the .age file made by export-state.sh")
    checked = commands.add_parser("check")
    checked.add_argument("customer")
    args = parser.parse_args(argv)
    if args.command == "open":
        return open_project(args, claude_args)
    actions = {"backup": backup, "sync": sync, "restore": restore, "move-check": move_check, "export-state": export_state, "import-state": import_state,
               "connect-second-brain": connect_second_brain}
    if args.command in actions:
        return actions[args.command](args)
    customer, repo = customer_repo(args.customer)
    if is_running(customer):
        raise Problem("a session for '%s' is open. Close it first." % customer)
    check_repo(repo)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Problem as error:
        print("Error: %s" % error, file=sys.stderr)
        sys.exit(1)
