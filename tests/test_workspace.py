"""Tests for the scripts and hooks. Run: python3 -m unittest discover -s tests

Everything runs in a temporary copy. No internet, Okta tenant or Claude needed.
"""
import contextlib
import hashlib
import importlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
OKTA = "https://developer.okta.com/docs/concepts/xaa/"
IDJAG = "https://datatracker.ietf.org/doc/draft-ietf-oauth-identity-assertion-authz-grant/"
TITLE_ONLY = "https://www.rfc-editor.org/rfc/rfc9999.html"
FAKE_TOKEN = "00" + "aB3" * 13 + "x"  # Built at runtime so this file passes the scan.
MESSAGE = "docs(%s): test\n\nWhat changed:\n- x\n\nWhy:\n- y\n"


def copy_workspace(source, target):
    """Copy the workspace without anything personal to this Mac."""
    shutil.copytree(str(source), str(target), ignore=shutil.ignore_patterns(
        ".git", "customers", ".sandbox", ".mcp.json", ".env", "__pycache__"))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, str(self.tmp), True)
        # A space in the path catches quoting mistakes.
        self.root = self.tmp / "co pilot"
        copy_workspace(SOURCE, self.root)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "OKTA_", "CLAUDE"))}
        self.env.update(GIT_AUTHOR_NAME="T", GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_NAME="T",
                        GIT_COMMITTER_EMAIL="t@example.com", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

    def run_(self, *args, cwd=None, stdin=None, env=None):
        # Empty input by default. Otherwise a command would read the terminal of
        # whoever runs the tests, and could stop to ask them a question.
        return subprocess.run([str(a) for a in args], cwd=str(cwd or self.root), input=stdin or "",
                              env=env or self.env, capture_output=True, text=True)

    def ok(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def git(self, repo, *args):
        return self.ok(self.run_("git", "-C", repo, *args))

    def new(self, path, stack="terraform", env=None):
        return self.run_("bash", self.root / "scripts/new-project.sh", path, stack, env=env)

    def commit(self, repo, *paths, scope="core"):
        self.git(repo, "add", "--", *paths)
        return self.run_("git", "-C", repo, "commit", "-F", "-", "--", *paths, stdin=MESSAGE % scope)


class Scaffold(Base):
    def test_tests_never_copy_personal_files(self):
        used = self.tmp / "used"
        copy_workspace(self.root, used)
        for name in (".sandbox/backups", "customers/acme"):
            (used / name).mkdir(parents=True)
        (used / ".sandbox/acme.json").write_text("{}")
        copy_workspace(used, self.tmp / "copy")
        self.assertFalse((self.tmp / "copy/.sandbox").exists())
        self.assertFalse((self.tmp / "copy/customers").exists())
        self.assertTrue((self.tmp / "copy/.claude/settings.json").is_file())

    def test_each_customer_has_its_own_repository(self):
        self.ok(self.run_("bash", "scripts/setup.sh"))
        self.ok(self.new("customers/acme/gateway"))
        self.ok(self.new("customers/acme/2026/xaa", "terraform,ui-runbook"))
        self.ok(self.new("customers/globex/gateway", "sdk-python"))
        acme, globex = self.root / "customers/acme", self.root / "customers/globex"
        for repo in (acme, globex):
            self.assertEqual(Path(self.git(repo, "rev-parse", "--show-toplevel").strip()), repo)
            self.assertEqual(self.git(repo, "status", "--porcelain"), "")
            self.assertEqual(self.git(repo, "remote"), "")
            self.assertEqual(self.git(repo, "branch", "--show-current").strip(), "main")
        self.assertNotIn("globex", self.git(acme, "log", "-p"))
        self.assertNotIn("acme", self.git(globex, "log", "-p"))
        self.assertEqual(len(self.git(acme, "log", "--oneline").splitlines()), 3)
        self.assertNotIn("customers/", self.git(self.root, "status", "--porcelain", "-uall"))
        self.assertIn("provisioning_stack: [terraform, ui-runbook]", (acme / "2026/xaa/discovery.md").read_text())
        for made in (acme / "gateway").rglob("*.md"):
            self.assertNotIn("{{", made.read_text())
        self.assertTrue((acme / "gateway/.claude/settings.json").exists())

    def test_okta_mcp_alone_warns(self):
        alone = self.new("customers/acme/one", "okta-mcp")
        self.ok(alone)
        self.assertIn("okta-mcp is the only stack", alone.stderr)
        paired = self.new("customers/acme/two", "okta-mcp,admin-api")
        self.ok(paired)
        self.assertNotIn("Warning", paired.stderr)

    def test_invalid_input_creates_nothing(self):
        for path, stack in [("customers/acme/x", "terrafrom"), ("customers/acme/x", ""), ("customers/acme/x", ","),
                            ("customers/acme/x", "terraform,terraform"), ("../escaped/x", "terraform"), ("customers/../x", "terraform"),
                            ("customers/acme", "terraform"), ("/tmp/x/y", "terraform"), ("customers/Acme/x", "terraform"),
                            ("customers/acme/a b", "terraform"), ("customers/acme/" + "x" * 41, "terraform")]:
            self.assertNotEqual(self.new(path, stack).returncode, 0, (path, stack))
        self.assertNotEqual(self.run_("bash", "scripts/new-project.sh", "customers/acme/x").returncode, 0)
        self.assertFalse((self.root / "customers").exists())
        self.assertFalse((self.tmp / "escaped").exists())

    def test_existing_work_is_untouched(self):
        self.ok(self.new("customers/acme/one"))
        repo = self.root / "customers/acme"
        (repo / "wip.txt").write_text("wip")
        self.git(repo, "add", "wip.txt")
        self.ok(self.new("customers/acme/two"))
        self.assertNotIn("wip.txt", self.git(repo, "show", "--stat", "--format="))
        self.assertIn("A  wip.txt", self.git(repo, "status", "--porcelain"))
        self.assertNotEqual(self.new("customers/acme/two").returncode, 0)
        self.assertNotEqual(self.new("customers/acme/two/nested").returncode, 0)

    def test_failure_rolls_back(self):
        hook = self.root / "templates/githooks/pre-commit"
        good = hook.read_text()
        hook.write_text("#!/bin/sh\nexit 1\n")
        self.assertNotEqual(self.new("customers/acme/one").returncode, 0)
        self.assertFalse((self.root / "customers/acme").exists())
        hook.write_text(good)
        self.ok(self.new("customers/acme/one"))
        repo = self.root / "customers/acme"
        (repo / ".git/hooks/pre-commit").write_text("#!/bin/sh\nexit 1\n")
        self.assertNotEqual(self.new("customers/acme/2026/two").returncode, 0)
        self.assertFalse((repo / "2026").exists())
        self.assertEqual(self.git(repo, "status", "--porcelain"), "")

    def test_core_template_and_live_hook_files_match(self):
        for name in ("settings.json", "copilot-hook.sh", "skills/capture-lesson/SKILL.md"):
            self.assertEqual((SOURCE / ".claude" / name).read_text(), (SOURCE / "templates/claude-dir" / name).read_text())


class UpdateProject(Base):
    def person(self, args, answer):
        """Run in a pseudo-terminal, as a person would."""
        import pty, select, time
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(str(self.root))
            os.execvpe(sys.executable, [sys.executable] + [str(a) for a in args], self.env)
        out, end, sent = b"", time.time() + 30, False
        while time.time() < end:
            if select.select([fd], [], [], 0.2)[0]:
                try:
                    data = os.read(fd, 65536)
                except OSError:
                    break
                if not data:
                    break
                out += data
                if not sent and b"Type 'yes'" in out:
                    os.write(fd, (answer + "\n").encode())
                    sent = True
        os.close(fd)
        return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), out.decode()

    def test_updates_only_template_files(self):
        self.ok(self.run_("bash", "scripts/setup.sh"))
        self.ok(self.new("customers/acme/one"))
        self.ok(self.new("customers/acme/two"))
        repo = self.root / "customers/acme"
        self.assertIn("Already up to date", self.ok(self.run_("bash", "scripts/update-project.sh", "customers/acme")))
        (self.root / "templates/CLAUDE.md").write_text("new rules\n")
        (repo / "one/adr.md").write_text("my design\n")
        out = self.ok(self.run_("bash", "scripts/update-project.sh", "customers/acme", "--dry-run"))
        self.assertIn("one/CLAUDE.md", out)
        self.assertIn("two/CLAUDE.md", out)
        self.assertEqual(self.run_("bash", "scripts/update-project.sh", "customers/acme").returncode, 1)
        script = self.root / "scripts/update_project.py"
        self.assertEqual(self.person([script, "customers/acme/one"], "no")[0], 1)
        code, out = self.person([script, "customers/acme/one"], "yes")
        self.assertEqual(code, 0, out)
        self.assertEqual((repo / "one/CLAUDE.md").read_text(), "new rules\n")
        self.assertNotEqual((repo / "two/CLAUDE.md").read_text(), "new rules\n")
        self.assertEqual((repo / "one/adr.md").read_text(), "my design\n")
        self.assertIn("update project rules", self.git(repo, "log", "-1", "--format=%s"))
        self.assertIn("one/adr.md", self.git(repo, "status", "--porcelain"))
        (repo / "two/CLAUDE.md").write_text("edited\n")
        self.assertIn("uncommitted", self.run_("bash", "scripts/update-project.sh", "customers/acme/two").stderr)
        self.assertNotEqual(self.run_("bash", "scripts/update-project.sh", "../x").returncode, 0)


class ScrubSecrets(Base):
    def test_finds_labelled_secrets_only(self):
        brief = self.tmp / "brief.md"
        brief.write_text("Laptop password: `tulip-482-Kx`.\nKey " + FAKE_TOKEN + "\nThe token is rejected. A password is required.\n"
                         "client_secret: process.env.X\npassword: <your-password>\n")
        result = self.run_("bash", "scripts/scrub-secrets.sh", "--check", brief)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.count("line "), 2, result.stdout)
        self.assertNotIn("tulip", result.stdout)
        self.assertIn("own terminal", self.run_("bash", "scripts/scrub-secrets.sh", brief).stdout)
        self.assertIn("tulip", brief.read_text())
        brief.write_text("Nothing secret here.\n")
        self.ok(self.run_("bash", "scripts/scrub-secrets.sh", "--check", brief))


class GuideMatchesPoc(Base):
    def test_names_paths_and_defaults(self):
        project = self.tmp / "p"
        tf = project / "poc/terraform"
        tf.mkdir(parents=True)
        (tf / "variables.tf").write_text('variable "access_token_lifetime_minutes" {\n  type = number\n  default = 5\n}\n'
                                         'variable "claims_introspection_public_jwk" {\n  type = string\n}\n')
        (tf / "outputs.tf").write_text('output "claims_introspection_client_id" {\n  value = 1\n}\n')
        (tf / "main.tf").write_text('resource "okta_auth_server" "claims" {\n}\n')
        guide = project / "handoff-guide.md"
        good = ("See `poc/terraform/` and `poc/terraform/main.tf`.\n- Set the variable `claims_introspection_public_jwk`.\n"
                "- Terraform output `claims_introspection_client_id`.\n- `access_token_lifetime_minutes = 5`\n"
                "- `okta_auth_server.claims`, `client_secret_post`, `grant_type`\n```\nvar.not_checked_in_code\n```\n")
        guide.write_text(good)
        script = self.root / "scripts/check_guide.py"
        self.assertIn("PASS", self.ok(self.run_(sys.executable, script, guide, project / "poc")))
        for bad in ("`poc/missing.md`", "Terraform output `claims_introspect_client_id`", "`var.lifetime`",
                    "`access_token_lifetime_minutes = 15`", "`okta_auth_server.survey`", "use `claims_introspection_client_idx`"):
            guide.write_text(good + bad + "\n")
            self.assertEqual(self.run_(sys.executable, script, guide, project / "poc").returncode, 1, bad)


class GitHooks(Base):
    def setUp(self):
        super().setUp()
        self.ok(self.run_("bash", "scripts/setup.sh"))
        self.ok(self.new("customers/acme/one"))
        self.repo = self.root / "customers/acme"

    def test_secrets_are_blocked(self):
        cases = {"a.txt": FAKE_TOKEN, "b.txt": 'client_secret = "' + "aB3dE5gH7j" * 3 + '"',
                 "c.txt": "-----BEGIN PRIVATE " + "KEY-----\n" + "A" * 40, "d.pem": "x", "e.tfstate": "{}",
                 "f.json": '{"d": "' + "a1B2" * 12 + '"}'}
        for name, content in cases.items():
            (self.repo / name).write_text(content)
            self.git(self.repo, "add", "-f", "--", name)
            result = self.run_("git", "-C", self.repo, "commit", "-F", "-", "--", name, stdin=MESSAGE % "one")
            self.assertNotEqual(result.returncode, 0, name)
            self.assertNotIn(FAKE_TOKEN, result.stderr)
            self.git(self.repo, "rm", "-q", "--cached", "-f", name)

    def test_placeholders_are_allowed(self):
        (self.repo / ".env.example").write_text("OKTA_CLIENT_SECRET=<your-client-secret-goes-here>\nOKTA_API_TOKEN=your-api-token-placeholder\n")
        (self.repo / "main.tf").write_text("client_secret = var.okta_client_secret_value_1\nid = \"00u1abcd2EFGH3ijkl45\"\n")
        self.ok(self.commit(self.repo, ".env.example", "main.tf", scope="one"))

    def test_message_format(self):
        (self.repo / "x.txt").write_text("x")
        self.git(self.repo, "add", "x.txt")
        for message in ("update", "docs(one): no body", "docs(one): " + "x" * 80 + "\n\nWhat changed:\n- a\n\nWhy:\n- b",
                        "docs(one): t\n\nWhat changed:\n\nWhy:\n- b"):
            self.assertNotEqual(self.run_("git", "-C", self.repo, "commit", "-F", "-", stdin=message).returncode, 0, message)
        self.ok(self.run_("git", "-C", self.repo, "commit", "-F", "-", stdin=MESSAGE % "one"))

    def test_customer_files_cannot_enter_core(self):
        shutil.rmtree(str(self.repo / ".git"))
        self.git(self.root, "add", "-f", "customers/acme/one/adr.md")
        self.assertNotEqual(self.run_("git", "-C", self.root, "commit", "-F", "-", stdin=MESSAGE % "core").returncode, 0)

    def test_whole_core_workspace_passes_its_own_scan(self):
        self.git(self.root, "add", "--", ".copilot-root", ".gitignore", ".claude", "ARCHITECTURE_PLAN.md", "CLAUDE.md",
                 "README.md", "docs", "sandbox", "scripts", "templates", "tests")
        self.ok(self.run_("git", "-C", self.root, "commit", "-F", "-", stdin=MESSAGE % "core"))
        self.ok(self.run_("bash", "scripts/setup.sh"))


class ClaudeHooks(Base):
    def setUp(self):
        super().setUp()
        self.ok(self.run_("bash", "scripts/setup.sh"))
        self.ok(self.new("customers/acme/one"))
        self.ok(self.new("customers/globex/two"))
        self.acme = self.root / "customers/acme/one"
        self.globex = self.root / "customers/globex/two"

    def hook(self, mode, event, start=None):
        start = start or self.acme
        event = dict({"session_id": "s1", "cwd": str(start)}, **event)
        # Run exactly the command that settings.json gives Claude Code.
        key = {"pre-tool": "PreToolUse", "post-tool": "PostToolUse", "stop": "Stop"}[mode]
        command = json.loads((start / ".claude/settings.json").read_text())["hooks"][key][0]["hooks"][0]["command"]
        return self.run_("bash", "-c", command, cwd=start, stdin=json.dumps(event), env=dict(self.env, CLAUDE_PROJECT_DIR=str(start)))

    def tool(self, name, start=None, **data):
        return self.hook("pre-tool", {"tool_name": name, "tool_input": data}, start).returncode

    def test_bash_rules(self):
        for command in ("git add -A", "git add .", "git -C x add --all", "git commit --no-verify -m x", "git commit -nm x", "git commit -am x",
                        "git add -f .env", "git config core.hooksPath /dev/null",
                        "python3 ../../../scripts/review_claims.py --accept abc adr.md references.json", "echo {} > claim-review.json",
                        "sed -i s/a/b/ claim-review.json", "echo {} > ../trusted-sources.project.json", "cp x.json trusted-sources.project.json", "cd . && rm claim-review.json", "cp x.json claim-review.json", "git show HEAD:a > claim-review.json", "tee claim-review.json < x", "curl -H 'Authorization: SSWS " + FAKE_TOKEN + "'",
                        "cat ../../globex/two/adr.md", "cat " + str(self.globex).replace(" ", "\\ ") + "/adr.md", "ls " + '"' + str(self.globex) + '"'):
            self.assertEqual(self.tool("Bash", command=command), 2, command)
        for command in ("git add -- adr.md", "git add ./adr.md", "git commit -F - -- adr.md", "git commit -m 'docs: an example'", "npm test", "python3 ../../../scripts/review_claims.py adr.md references.json",
                        "git add -- adr.md claim-review.json", "cat claim-review.json", "git diff --name-only",
                        "git add -- claim-review.json 2>&1", "git commit -F - <<'EOF'\ndocs(one): record review\n\nWhat changed:\n- Added claim-review.json\n\nWhy:\n- Gate 5\nEOF"):
            self.assertEqual(self.tool("Bash", command=command), 0, command)

    def test_file_rules(self):
        self.assertEqual(self.tool("Read", file_path=str(self.acme / "adr.md")), 0)
        self.assertEqual(self.tool("Read", file_path=str(self.root / "templates/skills/stack-router.md")), 0)
        self.assertEqual(self.tool("Read", file_path=str(self.globex / "adr.md")), 2)
        self.assertEqual(self.tool("Read", file_path="../../globex/two/adr.md"), 2)
        self.assertEqual(self.tool("Grep", pattern="x", path=str(self.root)), 2)
        self.assertEqual(self.tool("Write", file_path=str(self.acme / "claim-review.json"), content="{}"), 2)
        self.assertEqual(self.tool("Write", file_path=str(self.acme / "trusted-sources.project.json"), content="{}"), 2)
        self.assertEqual(self.tool("Write", file_path=str(self.acme / "poc/.env"), content="x"), 2)
        self.assertEqual(self.tool("Write", file_path=str(self.acme / "poc/.env.example"), content="A=<your-value>"), 0)
        self.assertEqual(self.tool("Write", file_path=str(self.acme / "poc/a.py"), content=FAKE_TOKEN), 2)
        self.assertEqual(self.tool("Edit", file_path=str(self.acme / "a"), old_string="a", new_string=FAKE_TOKEN), 2)
        self.assertEqual(self.tool("Write", start=self.root, file_path=str(self.acme / "adr.md"), content="x"), 2)

    def test_stop_reports_only_this_sessions_changes(self):
        (self.acme / "mine.txt").write_text("the user was editing this")
        self.tool("Bash", command="ls")
        self.assertEqual(self.hook("stop", {"stop_hook_active": False}).returncode, 0)
        (self.acme / "adr.md").write_text("changed")
        result = self.hook("stop", {"stop_hook_active": False})
        self.assertEqual(result.returncode, 2)
        self.assertIn("adr.md", result.stderr)
        self.assertNotIn("mine.txt", result.stderr)
        again = self.hook("stop", {"stop_hook_active": True})
        self.assertEqual(again.returncode, 0)
        self.assertIn("adr.md", json.loads(again.stdout)["systemMessage"])
        self.ok(self.commit(self.root / "customers/acme", "one/adr.md", scope="one"))
        self.assertEqual(self.hook("stop", {"stop_hook_active": False}).returncode, 0)

    def test_post_edit_audit(self):
        guide = self.acme / "handoff-guide.md"
        event = {"tool_name": "Write", "tool_input": {"file_path": str(guide)}}
        guide.write_text("# G\n\nOkta tokens never expire.\n")
        self.assertEqual(self.hook("post-tool", event).returncode, 2)
        guide.write_text("# G\n\nOkta issues the ID-JAG ([XAA](%s)).\n" % OKTA)
        self.assertEqual(self.hook("post-tool", event).returncode, 0)

    def test_broken_setup_blocks(self):
        self.assertEqual(self.run_("bash", self.acme / ".claude/copilot-hook.sh", "pre-tool", stdin="not json").returncode, 2)
        self.assertEqual(self.run_("bash", self.acme / ".claude/copilot-hook.sh", "pre-tool", stdin="{}",
                                   env=dict(self.env, OKTA_COPILOT_ROOT="/nonexistent")).returncode, 2)


class Citations(Base):
    def setUp(self):
        super().setUp()
        self.refs = json.loads((self.root / "templates/standards-catalog.json").read_text())

    def audit(self, text, *flags, refs=None):
        (self.tmp / "d.md").write_text(text)
        (self.tmp / "r.json").write_text(json.dumps(self.refs if refs is None else refs))
        result = self.run_(sys.executable, "scripts/verify_citations.py", "--offline", *flags, self.tmp / "d.md", self.tmp / "r.json")
        self.assertNotIn("Traceback", result.stderr)
        return result.returncode, result.stdout

    def test_good_document(self):
        code, out = self.audit("# G\n\nOkta issues the ID-JAG ([XAA](%s)).\n\n## Draft\n\nThe ID-JAG draft ([draft 06](%s#section-1)) defines it.\n\n```\nhttps://acme.okta.com/oauth2\n```\n" % (OKTA, IDJAG), "--strict")
        self.assertEqual(code, 0, out)

    def test_bad_documents(self):
        good = "# G\n\nOkta issues the ID-JAG ([XAA](%s)).\n\n" % OKTA
        refs = self.refs + [{"id": "ref-unread", "title": "Unread page", "url": TITLE_ONLY, "date_accessed": "2026-12-24",
                             "key_fact": "Title only: not read yet.", "source_type": "specification", "verification": "title-only"}]
        cases = {"no citations": "# G\n\nhello\n", "uncited section": good + "## B\n\nOkta tokens never expire.\n",
                 "draft not labelled": good + "ID-JAG is [defined](%s).\n" % IDJAG, "title-only": good + "[PRM](%s)\n" % TITLE_ONLY,
                 "bare": good + "See https://blog.example.com/x\n", "autolink": good + "See <https://blog.example.com/x>\n",
                 "reference style": good + "See [x][1]\n\n[1]: https://blog.example.com/x\n",
                 "unregistered": good + "[x](https://developer.okta.com/docs/other/)\n",
                 "lookalike": good + "[x](https://developer.okta.com.evil.example/)\n"}
        for name, text in cases.items():
            self.assertEqual(self.audit(text, refs=refs)[0], 1, name)
        self.assertIn("title-only", self.audit(cases["title-only"], refs=refs)[1])
        self.assertIn("WARN", self.audit(good + "Okta tokens never expire.\n")[1])
        self.assertEqual(self.audit(good + "Okta tokens never expire.\n", "--strict")[0], 1)
        self.assertEqual(self.audit(good + "Okta tokens may expire. [REQUIRES TENANT VERIFICATION]\n", "--strict")[0], 0)

    def test_repository_rules(self):
        def only(kind):
            return next(item for item in self.refs if item["id"] == kind)["url"]
        sdk, editors = only("ref-okta-sdk-nodejs"), only("ref-editors-id-jag")
        self.assertEqual(self.audit("The Okta SDK manages AI agents ([source](%s)).\n" % sdk)[0], 0)
        self.assertEqual(self.audit("Okta clients MUST do this ([source](%s)).\n" % sdk)[0], 1)
        self.assertEqual(self.audit("Okta clients MUST do this ([source](%s), [XAA](%s)).\n" % (sdk, OKTA))[0], 0)
        self.assertEqual(self.audit("ID-JAG is [changing](%s).\n" % editors)[0], 1)
        self.assertEqual(self.audit("The ID-JAG draft is [changing](%s).\n" % editors)[0], 0)
        repo = "https://github.com/okta/okta-mcp-server"
        for suffix, expected in (("", 1), ("/blob/main/README.md", 1), ("/tree/v1", 1), ("/tree/v1.1.8", 0), ("/releases/tag/v1.1.8", 0), ("/blob/" + "a" * 40 + "/README.md", 0)):
            refs = [dict(self.refs[0], url=repo + suffix)]
            self.assertEqual(self.audit("Okta [x](%s).\n" % refs[0]["url"], refs=refs)[0], expected, suffix)

    def test_parentheses_and_review(self):
        url = "https://developer.okta.com/docs/a_(b)"
        refs = [dict(self.refs[0], url=url)]
        self.assertEqual(self.audit("Okta [x](%s).\n" % url, refs=refs)[0], 0)
        self.assertIn("Recorded fact", self.audit("Okta [x](%s).\n" % url, "--review", refs=refs)[1])

    def test_bad_registries(self):
        base = self.refs[0]
        bad = [[{}], {}, ["x"], [dict(base, url="https://example.com/x")], [dict(base, url="http://developer.okta.com/")],
               [dict(base, date_accessed="2026-99-99")], [dict(base, date_accessed="2999-01-01")], [base, base],
               [dict(base, extra="x")], [dict(base, source_type="blog")], [dict(base, url="https://github.com/okta-evil/x/tree/v1.0")],
               [dict(base, url="https://github.com/okta/../evil/x/tree/v1.0")]]
        for refs in bad:
            self.assertEqual(self.audit("Okta [x](%s)\n" % OKTA, refs=refs)[0], 1, refs)

    def test_fetch(self):
        spec = importlib.util.spec_from_file_location("v", str(self.root / "scripts/verify_citations.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.time.sleep = lambda _seconds: None
        counts = {"/flaky": 0}

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                redirects = {"/a/old": "/a/new", "/a/gone": "/", "/a/b/c": "/a/b", "/a/away": "http://localhost:%d/ok" % port}
                if self.path in redirects:
                    self.send_response(302)
                    self.send_header("Location", redirects[self.path])
                elif self.path == "/flaky":
                    counts["/flaky"] += 1
                    self.send_response(503 if counts["/flaky"] == 1 else 200)
                else:
                    self.send_response({"/empty": 204, "/missing": 404, "/denied": 403}.get(self.path, 200))
                self.end_headers()

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        port = server.server_port
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        opener = module.urllib.request.build_opener(module.urllib.request.ProxyHandler({}))
        module.urllib.request.urlopen = opener.open
        base = "http://127.0.0.1:%d" % port
        for path in ("/ok", "/flaky"):
            self.assertEqual(module.fetch(base + path), (None, None), path)
        for path in ("/empty", "/missing", "/denied", "/a/gone", "/a/b/c", "/a/away"):
            self.assertTrue(module.fetch(base + path)[0], path)
        self.assertIn("moved", module.fetch(base + "/a/old")[1])

    def test_default_catalog_is_valid(self):
        self.ok(self.run_(sys.executable, "scripts/verify_citations.py", "--registry-only", "templates/standards-catalog.json"))
        urls = " ".join(item["url"] for item in self.refs)
        for needed in ("rfc8693", "rfc9728", "identity-assertion", "client-id-metadata", "JWT-SVID", "modelcontextprotocol.io", "openid-connect-core"):
            self.assertIn(needed, urls)


PAGE = "The exp claim MUST be set, and validators MUST reject tokens without this claim. " + "Filler text for the page. " * 30
REAL = "validators MUST reject tokens without this claim"


class Reviewer(Base):
    """Uses a fake 'claude' command and fake pages: no account or internet."""

    def setUp(self):
        super().setUp()
        sys.path.insert(0, str(self.root / "scripts"))
        self.addCleanup(sys.path.remove, str(self.root / "scripts"))
        for name in ("verify_citations", "review_claims", "word_guard"):
            sys.modules.pop(name, None)
            self.addCleanup(sys.modules.pop, name, None)
        self.module = importlib.import_module("review_claims")
        self.page = PAGE
        self.module.page_text = lambda url, trusted: (self.page, None)
        self.project = self.tmp / "project"
        self.project.mkdir()
        self.doc, self.refs = self.project / "adr.md", self.project / "references.json"
        shutil.copy(str(self.root / "templates/standards-catalog.json"), str(self.refs))
        self.doc.write_text("# A\n\nIntro text.\n\nOkta requires `exp` ([XAA](%s)).\n" % OKTA)
        binary = self.tmp / "bin"
        binary.mkdir()
        fake = binary / "claude"
        fake.write_text("#!%s\n" % sys.executable + """import json, os, re, sys
text = sys.stdin.read()
here = os.path.dirname(os.path.abspath(__file__))
checker = sys.argv[sys.argv.index("--system-prompt") + 1].startswith("You double-check")
name = "check" if checker else "call"
json.dump({"argv": sys.argv[1:], "input": text, "key": os.environ.get("ANTHROPIC_API_KEY"), "cwd": os.listdir(".")}, open(here + "/" + name + ".json", "w"))
open(here + ("/checks" if checker else "/count"), "a").write("x")
plan = json.load(open(here + "/plan.json"))
if plan.get("raw") is not None:
    print(plan["raw"]); sys.exit(plan.get("exit", 0))
ids = re.findall(r'"id": "([0-9a-z]+)"', text.split("Page text")[0])
result = plan.get("check", {"decision": "confirm", "differences": [], "reason": "r"}) if checker else plan["result"]
print(json.dumps({"structured_output": {"results": [dict(result, id=i) for i in ids]}}))
""")
        fake.chmod(0o755)
        self.bin = binary
        old = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(old)))
        os.environ["PATH"] = str(binary) + os.pathsep + os.environ["PATH"]
        os.environ["ANTHROPIC_API_KEY"] = "dummy"

    def plan(self, verdict="supported", quote=REAL, **other):
        (self.bin / "plan.json").write_text(json.dumps(dict({"result": {"verdict": verdict, "quote": quote, "reason": "r"}}, **other)))

    def review(self, *flags):
        old, out = sys.argv, io.StringIO()
        sys.argv = ["review_claims.py", "--skip-links"] + list(flags) + [str(self.doc), str(self.refs)]
        try:
            with contextlib.redirect_stdout(out):
                try:
                    code = self.module.main()
                except self.module.ReviewerError as exc:
                    code = "error: %s" % exc
        finally:
            sys.argv = old
        return code, out.getvalue()

    def calls(self):
        return len((self.bin / "count").read_text()) if (self.bin / "count").exists() else 0

    def record(self):
        return json.loads((self.project / "claim-review.json").read_text())

    def test_supported_claim_passes_and_is_cached(self):
        self.plan()
        self.assertEqual(self.review()[0], 0)
        call = json.loads((self.bin / "call.json").read_text())
        self.assertIsNone(call["key"])
        self.assertEqual(call["cwd"], [])
        self.assertIn("--restricted", call["argv"])
        self.assertEqual(call["argv"][call["argv"].index("--tools") + 1], "")
        self.assertIn("Okta requires `exp`", call["input"])
        self.assertIn("Intro text.", call["input"])
        self.assertEqual(self.review()[0], 0)
        self.assertEqual(self.calls(), 1)
        self.page = PAGE + "changed"  # The quoted passage is still there.
        self.assertEqual(self.review()[0], 0)
        self.assertEqual(self.calls(), 1)
        self.assertIn("Kept from", self.record()["reviews"][0]["reason"])
        self.page = PAGE.replace("validators", "clients") + "changed"
        self.review()
        self.assertEqual(self.calls(), 2)
        self.doc.write_text(self.doc.read_text().replace("requires", "always requires"))
        self.review("--use-api-key")
        self.assertEqual(self.calls(), 3)
        self.assertEqual(json.loads((self.bin / "call.json").read_text())["key"], "dummy")

    def test_other_verdicts_do_not_pass(self):
        for verdict, quote, expected in (("unsupported", "", 1), ("partly_supported", REAL, 3), ("cannot_tell", "", 3),
                                         ("supported", "this sentence was invented by the model", 3), ("supported", "", 3), ("supported", "the exp", 3)):
            self.plan(verdict, quote)
            self.assertEqual(self.review("--recheck")[0], expected, (verdict, quote))

    def test_broken_reviewer_fails_closed(self):
        for raw, code in (("not json", 0), ("{}", 0), ('{"is_error": true, "result": "login"}', 0), ('{"structured_output": {"results": []}}', 0), ("{}", 1)):
            self.plan(raw=raw, exit=code)
            self.assertNotEqual(self.review("--recheck")[0], 0, raw)
        (self.bin / "claude").unlink()
        os.environ["PATH"] = str(self.bin)
        self.assertNotEqual(self.review("--recheck")[0], 0)

    def test_failed_audit_stops_before_review(self):
        self.plan()
        self.doc.write_text("# A\n\nOkta [x](https://blog.example.com/x).\n")
        self.assertEqual(self.review()[0], 1)
        self.assertEqual(self.calls(), 0)

    def test_person_accepts_only_this_claim_and_page(self):
        self.plan("partly_supported")
        self.assertEqual(self.review()[0], 3)
        claim = self.record()["reviews"][0]["claim_id"]
        self.assertIn("own terminal", self.review("--accept", claim)[0])
        self.module.confirm_by_person = lambda claim, rows: {"by": self.module.person(), "note": "checked section 3"}
        os.environ["GIT_AUTHOR_NAME"] = "S. Tester"
        self.assertEqual(self.review("--accept", claim)[0], 0)
        self.assertEqual(self.record()["decisions"][0]["by"], "S. Tester")
        self.assertEqual(self.review()[0], 0)
        self.page = PAGE + "changed"  # The quoted passage is still there.
        self.assertEqual(self.review()[0], 0)
        self.page = PAGE.replace("validators", "clients")
        self.assertEqual(self.review()[0], 3)

    def test_several_claims_accepted_in_one_run(self):
        self.doc.write_text("# A\n\nOkta requires `exp` ([XAA](%s)).\n\nOkta requires `iss` ([XAA](%s)).\n" % (OKTA, OKTA))
        self.plan("partly_supported")
        code, out = self.review()
        self.assertEqual(code, 3)
        ids = [c["id"] for c in self.module.collect_claims(self.doc)]
        self.assertIn("--accept %s %s adr.md references.json" % (ids[0], ids[1]), out)
        self.assertIn("open-project.sh --shell", out)
        self.module.confirm_by_person = lambda claim, rows: {"by": "T", "note": "checked the page"}
        self.assertEqual(self.review("--accept", *ids)[0], 0)
        self.assertEqual(len(self.record()["decisions"]), 2)
        self.assertIn("no reviewed claim", str(self.review("--accept", "000000000000")[0]))

    def test_design_columns_are_not_judged(self):
        self.doc.write_text("# A\n\n| Need | Okta fact | Our design | Citation |\n| --- | --- | --- | --- |\n"
                            "| R4 | Introspection shows revocation | Cache 30 s | [XAA](%s) |\n" % OKTA)
        self.plan()
        self.review()
        sent = json.loads((self.bin / "call.json").read_text())["input"]
        self.assertIn("[design, not reviewed]", sent)
        self.assertNotIn("Cache 30 s", sent.split("Page text")[0].split("table_header")[0])
        self.assertIn("Cache 30 s", self.record()["reviews"][0]["claim"])

    def test_observations_are_checked_against_the_approved_lesson(self):
        brain = self.tmp / "brain"
        (brain / "wiki/lab").mkdir(parents=True)
        os.environ["COPILOT_SECOND_BRAIN"] = str(brain)
        lesson = brain / "wiki/lab/Same client.md"
        front, body = "title: Same client\ntype: lesson", "\n## Lesson\nThe agent that requests the ID-JAG must also redeem it, or Okta returns invalid_grant.\n"
        sha = hashlib.sha256((front + "\n---\n" + body).encode()).hexdigest()[:16]
        refs = json.loads(self.refs.read_text()) + [{"id": "ref-obs-same-client", "title": "Same client", "url": "observation:ref-obs-same-client",
                 "date_accessed": "2026-12-24", "key_fact": "The requesting agent must redeem the ID-JAG.", "source_type": "observation",
                 "verification": "fact-checked", "second_brain_page": "wiki/lab/Same client.md", "observed": "2026-09"}]
        self.refs.write_text(json.dumps(refs))
        self.doc.write_text("# A\n\nOkta rejects an ID-JAG redeemed by another client [Observed: ref-obs-same-client].\n")
        # Use the real page reader: it reads the lesson from the Second Brain.
        sys.modules.pop("review_claims")
        self.module = importlib.import_module("review_claims")
        self.plan(quote="must also redeem it, or Okta returns invalid_grant")
        self.assertEqual(self.review()[0], 1, "an unapproved lesson must fail")
        lesson.write_text("---\n%s\nconfidentiality_reviewed: 2026-12-24\nreview_hash: %s\n---\n%s" % (front, sha, body))
        self.assertEqual(self.review()[0], 0)
        self.assertIn("Same client", json.loads((self.bin / "call.json").read_text())["input"])
        self.doc.write_text("# A\n\nOkta rejects an ID-JAG redeemed by another client.[^ref-obs-same-client]\n\n"
                            "[^ref-obs-same-client]: Observed in a live Okta org, September 2026.\n")
        self.assertEqual(self.review()[0], 0, "the footnote form")
        self.doc.write_text(self.doc.read_text().replace("Observed in a live Okta org, September 2026.", "See notes."))
        self.assertEqual(self.review()[0], 1, "a footnote must say observed, with month and year")
        self.doc.write_text("# A\n\nOkta rejects it.[^ref-obs-same-client]\n")
        self.assertEqual(self.review()[0], 1, "a footnote needs its definition")
        self.doc.write_text("# A\n\nOkta rejects an ID-JAG redeemed by another client.[^ref-obs-same-client]\n\n"
                            "[^ref-obs-same-client]: Observed in a live Okta org, September 2026.\n")
        lesson.write_text(lesson.read_text() + "Edited later.\n")
        self.assertEqual(self.review()[0], 1, "an edit after approval must fail")

    def checks(self):
        return len((self.bin / "checks").read_text()) if (self.bin / "checks").exists() else 0

    def test_second_check_confirms_disputes_and_is_cached(self):
        self.plan()
        self.assertEqual(self.review()[0], 0)
        self.assertEqual(self.checks(), 1)
        sent = json.loads((self.bin / "check.json").read_text())["input"]
        self.assertIn("reviewer_quote", sent)
        self.assertIn(REAL, sent)
        self.assertEqual(self.review()[0], 0)
        self.assertEqual((self.calls(), self.checks()), (1, 1), "both stages are cached")
        self.review("--check-model", "opus")
        self.assertEqual((self.calls(), self.checks()), (1, 2), "a new check model checks again, the reviewer does not")
        self.plan(check={"decision": "dispute", "differences": ["requires"], "reason": "The page says MUST for validators."})
        code, out = self.review("--recheck")
        self.assertEqual(code, 3)
        row = self.record()["reviews"][0]
        self.assertEqual((row["reviewer_verdict"], row["verdict"], row["stage"]), ("supported", "held", "check"))
        self.assertIn("Held by the second check", out)
        self.module.confirm_by_person = lambda claim, rows: {"by": "T", "note": "checked the page myself"}
        self.assertEqual(self.review("--accept", row["claim_id"])[0], 0, "a person can accept a held claim")

    def test_broken_or_missing_check_holds_the_claim(self):
        for check in ({"decision": "maybe", "differences": [], "reason": "r"}, {"differences": [], "reason": "r"}):
            self.plan(check=check)
            self.assertEqual(self.review("--recheck")[0], 3, check)
        self.plan()
        (self.bin / "plan.json").write_text(json.dumps({"result": {"verdict": "supported", "quote": REAL, "reason": "r"}, "check": "not a dict"}))
        self.assertNotEqual(self.review("--recheck")[0], 0)

    def test_word_guard_holds_before_the_second_check(self):
        self.page = "Only the org authorization server can mint access tokens with Okta API scopes. " + "Filler text for the page. " * 30
        self.doc.write_text("# A\n\nA custom authorization server can mint access tokens with Okta API scopes ([XAA](%s)).\n" % OKTA)
        self.plan(quote="the org authorization server can mint access tokens with Okta API scopes")
        code, out = self.review()
        self.assertEqual(code, 3)
        self.assertEqual(self.checks(), 0, "no second check is spent on a held claim")
        self.assertIn("Held by the word guard: the page says 'only'", out)
        # Editing the word list applies at once, without asking the reviewer again.
        words = self.root / "templates/restricting-words.txt"
        words.write_text(words.read_text().replace("only, solely, exclusively, sole | just", "solely, exclusively, sole | just"))
        self.assertEqual(self.review()[0], 0)
        self.assertEqual((self.calls(), self.checks()), (1, 1))
        words.write_text("[page words]\nthis line has no bar\n")
        code, out = self.review()
        self.assertIn("restricting-word list is broken, so nothing was reviewed", str(code))

    def test_parts_must_agree_with_the_verdict(self):
        self.plan(parts=[{"part": "exp", "status": "found"}, {"part": "requires", "status": "contradicted"}])
        (self.bin / "plan.json").write_text(json.dumps({"result": {"verdict": "supported", "quote": REAL, "reason": "r",
                                                                   "parts": [{"part": "exp", "status": "found"}, {"part": "requires", "status": "contradicted"}]}}))
        self.assertEqual(self.review()[0], 1)
        self.assertEqual(self.record()["reviews"][0]["verdict"], "unsupported")
        (self.bin / "plan.json").write_text(json.dumps({"result": {"verdict": "supported", "quote": REAL, "reason": "r",
                                                                   "parts": [{"part": "exp", "status": "missing"}]}}))
        self.assertEqual(self.review("--recheck")[0], 3)
        self.assertEqual(self.record()["reviews"][0]["verdict"], "partly_supported")

    def test_every_run_is_scored(self):
        a = "https://developer.okta.com/a"
        items = [{"id": "b01", "urls": [a], "expected": {a: "unsupported"}, "acceptable": {a: ["partly_supported"]}},
                 {"id": "b02", "urls": [a], "expected": {a: "supported"}}]
        pairs = [(item, a) for item in items]
        row = lambda said, final, stage="reviewer": {"reviewer_verdict": said, "verdict": final, "stage": stage}
        good = self.module.score({("b01", a): row("partly_supported", "partly_supported"),
                                  ("b02", a): row("supported", "held", "check")}, items, pairs)
        self.assertEqual(good["exact"], 2, "an accepted alternative counts as right")
        self.assertEqual(good["held_wrongly"], [("b02", "check")])
        self.assertEqual(good["approved_wrongly"], [])
        bad = self.module.score({("b01", a): row("supported", "supported"), ("b02", a): row("supported", "supported")}, items, pairs)
        self.assertEqual(bad["approved_wrongly"], [("b01", a)])
        self.assertEqual(bad["stopped"]["nothing"], ["b01"])

    def test_benchmark_only_and_stage_report(self):
        key = self.tmp / "key.json"
        page_url = "https://developer.okta.com/a"
        key.write_text(json.dumps([
            {"id": "b01", "claim": "The exp claim must be set.", "urls": [page_url], "expected": {page_url: "supported"}},
            {"id": "b02", "claim": "Clients must reject tokens.", "urls": [page_url], "expected": {page_url: "unsupported"}}]))
        self.plan(check={"decision": "dispute", "differences": ["Clients"], "reason": "validators, not clients"})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(self.module.benchmark("x", False, [], str(key), only=["b02"]), 0)
        text = out.getvalue()
        self.assertNotIn("b01", text)
        self.assertIn("by the second check: 1 b02", text)
        self.assertIn("Differs: Clients", text)
        with self.assertRaises(self.module.ReviewerError):
            self.module.benchmark("x", False, [], str(key), only=["b99"])

    def test_check_words_command(self):
        result = self.run_(sys.executable, "scripts/review_claims.py", "--check-words")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("[page words]", result.stdout)
        self.assertIn("[claim words]", result.stdout)

    def test_mixed_sources_need_a_person(self):
        self.assertEqual(self.module.combine(["supported", "unsupported"]), "person")
        self.assertEqual(self.module.combine(["unsupported", "unsupported"]), "unsupported")
        self.assertEqual(self.module.combine([]), "person")

    def test_claims_keep_original_text_and_lines(self):
        self.doc.write_text("# A\n\n\n[1]: %s\n\nUse `aud` here [x][1].\n\n| Need | Why |\n| --- | --- |\n| Token | Set `iss` ([x](%s)) |\n\n## References\n\n- [x](%s)\n" % (OKTA, OKTA, OKTA))
        claims = self.module.collect_claims(self.doc)
        self.assertEqual([(c["line"], c["claim"][:9]) for c in claims], [(6, "Use `aud`"), (10, "| Token |")])
        self.assertEqual(claims[1]["context"]["table_header"], "| Need | Why |")

    def test_github_links_and_html(self):
        read = self.module.readable_url
        self.assertEqual(read("https://github.com/o/r/blob/abc/d/e.md#x"), "https://raw.githubusercontent.com/o/r/abc/d/e.md")
        self.assertEqual(read("https://github.com/o/r/tree/abc"), "https://raw.githubusercontent.com/o/r/abc/README.md")
        self.assertIsNone(read("https://github.com/o/r/releases/tag/v1.0"))
        extractor = self.module.TextExtractor()
        extractor.feed("<p>A &amp; B</p><script>hidden</script><p>C</p>")
        self.assertEqual("".join(extractor.parts).split(), ["A", "&", "B", "C"])

    def test_benchmark_file(self):
        items = json.loads((self.root / "tests/reviewer_benchmark.json").read_text())
        self.assertEqual(len(items), 20)
        self.assertTrue({"supported", "unsupported"} <= {i["expected"] for i in items})
        self.plan()  # Approving everything must fail the benchmark.
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.module.benchmark("x", False, []), 1)


    def test_benchmark_version_2(self):
        a, b = "https://developer.okta.com/a", "https://help.okta.com/b"
        key = self.tmp / "key.json"
        words = " ".join(PAGE.split()[:6])
        key.write_text(json.dumps([
            {"id": "b01", "claim": "The exp claim must be set.", "urls": [a], "expected": {a: "supported"}, "anchor": {a: words}, "trap": "t1"},
            {"id": "b02", "claim": "Validators must reject tokens without exp.", "urls": [a, b], "expected": {a: "supported", b: "supported"},
             "anchor": {a: words, b: words}, "trap": "t2"},
            {"id": "b03", "claim": "Gone.", "urls": [b], "expected": {b: "unsupported"}, "anchor": {b: "words not on the page"}, "trap": "t1"}]))
        self.plan()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(self.module.benchmark("x", False, [], str(key), repeat=2), 0)
        text = out.getvalue()
        self.assertIn("STALE b03", text)
        self.assertIn("Run 1: reviewer 3 of 3 exact", text)
        self.assertIn("Run 2: reviewer 3 of 3 exact", text)
        self.assertNotIn("changed between runs", text)
        self.assertEqual(self.calls(), 4)  # two pages, twice
        self.assertEqual(len((self.bin / "checks").read_text()), 4)  # and a second check for each
        # Approving a claim that should go to a person fails, even when combined.
        key.write_text(json.dumps([{"id": "b01", "claim": "One.", "urls": [a, b], "expected": {a: "supported", b: "partly_supported"}}]))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.module.benchmark("x", False, [], str(key)), 1)


class IgnoredFiles(unittest.TestCase):
    def test_delivered_zips_are_ignored(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, str(folder), True)
        subprocess.run(["git", "init", "-q", str(folder)], check=True)
        shutil.copy(SOURCE / ".gitignore", folder / ".gitignore")
        names = ["okta-copilot-workspace-v21.zip", "benchmark-answer-key.zip", "benchmark-marking-packs.zip",
                 "second-brain-update-v11.zip", "downloads/second-brain-fix.zip"]
        result = subprocess.run(["git", "-C", str(folder), "check-ignore", "--no-index"] + names, capture_output=True, text=True)
        self.assertEqual(sorted(result.stdout.split()), sorted(names))
        kept = subprocess.run(["git", "-C", str(folder), "check-ignore", "--no-index", "scripts/trust_source.py", "README.md"],
                              capture_output=True, text=True)
        self.assertEqual(kept.stdout, "")


class TrustedSources(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(SOURCE / "scripts"))
        self.addCleanup(sys.path.remove, str(SOURCE / "scripts"))
        for name in ("verify_citations", "sandbox", "trust_source"):
            sys.modules.pop(name, None)
            self.addCleanup(sys.modules.pop, name, None)
        sys.dont_write_bytecode = True
        self.vc = importlib.import_module("verify_citations")
        self.trust = importlib.import_module("trust_source")

    def test_excluded_folders_in_any_language(self):
        source = [{"host": "learn.example.com", "path_prefix": "/", "owner": "X", "exclude_segments": ["answers"]}]
        self.assertTrue(self.vc.is_trusted("https://learn.example.com/en-us/entra/agent-id/overview", source))
        for path in ("/en-us/answers/questions/1", "/en-gb/answers/x", "/answers/", "/en-us/Answers/x"):
            self.assertFalse(self.vc.is_trusted("https://learn.example.com" + path, source), path)

    def test_shipped_list_is_valid_and_excludes_community_pages(self):
        sources = self.vc.load_trusted()
        self.assertTrue(all(self.vc.source_problem(s) is None for s in sources))
        trusted = lambda url: self.vc.is_trusted(url, sources)
        self.assertTrue(trusted("https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/identity.html"))
        self.assertTrue(trusted("https://learn.microsoft.com/en-us/entra/agent-id/what-is-microsoft-entra-agent-id"))
        self.assertTrue(trusted("https://docs.cloud.google.com/agent-builder/agent-engine/overview"))
        self.assertTrue(trusted("https://cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview"))
        for url in ("https://learn.microsoft.com/en-us/answers/questions/1", "https://cloud.google.com/blog/products/x",
                    "https://aws.amazon.com/blogs/security/x", "https://repost.aws/questions/1"):
            self.assertFalse(trusted(url), url)

    def test_fixed_file_in_the_container(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, str(folder), True)
        fixed = folder / "trusted-sources.json"
        fixed.write_text(json.dumps({"sources": [{"host": "docs.vendor.example", "path_prefix": "/api/", "owner": "Vendor"}]}))
        self.vc.PROJECT_TRUST = fixed
        self.assertTrue(self.vc.is_trusted("https://docs.vendor.example/api/x", self.vc.load_trusted()))
        fixed.write_text(json.dumps({"sources": [{"host": "docs.vendor.example", "path_prefix": "api/", "owner": "Vendor"}]}))
        with self.assertRaises(ValueError):
            self.vc.load_trusted()

    def test_refused_entries(self):
        parse, ugc = self.trust.parse_folder, self.trust.user_content_problem
        for address, whole in (("http://docs.example.com/a/", False), ("https://docs.example.com/a", False),
                               ("https://docs.example.com/", False), ("https://docs.example.com/a/", True),
                               ("https://u@docs.example.com/a/", False), ("https://docs.example.com/a/?x=1", False)):
            with self.assertRaises(self.trust.Problem, msg=address):
                parse(address, whole)
        self.assertEqual(parse("https://docs.example.com/", True), ("docs.example.com", "/"))
        for host in ("repost.aws", "stackoverflow.com", "security.stackexchange.com", "community.okta.com", "someone.github.io", "medium.com"):
            self.assertTrue(ugc(host, "/x/"), host)
        self.assertIsNone(ugc("docs.aws.amazon.com", "/"))
        with self.assertRaises(self.trust.Problem):
            self.trust.check_excludes(["../x"])


class WordGuard(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(SOURCE / "scripts"))
        self.addCleanup(sys.path.remove, str(SOURCE / "scripts"))
        sys.modules.pop("word_guard", None)
        self.addCleanup(sys.modules.pop, "word_guard", None)
        sys.dont_write_bytecode = True
        self.guard = importlib.import_module("word_guard")
        self.rules = self.guard.parse()

    def test_shipped_list_parses(self):
        self.assertGreaterEqual(len(self.rules), 30)
        self.assertEqual({rule[0] for rule in self.rules}, {"page", "claim"})

    def test_broken_lists_are_refused(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, str(folder), True)
        for text in ("only | just\n", "[page words]\nonly just\n", "[page words]\n | just\n", "[page words]\na | b | c\n", "# nothing\n"):
            (folder / "w.txt").write_text(text)
            with self.assertRaises(self.guard.WordListError, msg=text):
                self.guard.parse(folder / "w.txt")

    def test_matching(self):
        self.assertFalse(self.guard.has("permission is needed", "per"))
        self.assertTrue(self.guard.has("one per user", "per"))
        self.assertTrue(self.guard.has(self.guard.norm("you can\u2019t change it"), "n't"))
        self.assertFalse(self.guard.has("self-service ea", "service"))

    def test_sentence_stops_at_lines_and_full_stops(self):
        page = "Heading\nFirst sentence here. You can only activate one method at a time. Next one.\nOther line"
        self.assertEqual(self.guard.sentence(page, "activate one method"), "you can only activate one method at a time.")
        self.assertEqual(self.guard.sentence(page, "not on the page"), "not on the page")

    def test_clause_keeps_carried_restrictions_and_drops_list_neighbours(self):
        listing = "- `grant_type_whitelist` Accepted values, `password`, `token-exchange` (*Early Access Property*),`device_code` (*Early Access Property*), `interaction_code` (*OIE only*)."
        clause = self.guard.sentence(listing, "`token-exchange` (*Early Access Property*)")
        self.assertNotIn("only", clause)
        self.assertEqual(self.guard.check(self.rules, "token-exchange is accepted and marked Early Access.", clause), [])
        staged = "You can stage multiple client registration methods, but you can only activate one method at a time."
        self.assertIn("only activate", self.guard.sentence(staged, "You can stage multiple client registration methods"))
        unless = "Unless the client is public, the server rejects the request; other text."
        self.assertEqual(self.guard.sentence(unless, "the server rejects the request"), "unless the client is public, the server rejects the request;")

    def test_cases_from_the_benchmark(self):
        check = lambda claim, page: self.guard.check(self.rules, claim, page)
        self.assertTrue(check("The introspection response includes a uid claim for access tokens.",
                              "This parameter is returned only if the token is an access token and the subject is an end user."))
        self.assertTrue(check("An AI agent can have more than one client registration method active at the same time.",
                              "You can stage multiple client registration methods, but you can only activate one method at a time."))
        self.assertTrue(check("An ID-JAG issued by Okta always expires after 300 seconds.", '"expires_in": 300,'))
        self.assertEqual(check("An AI agent can have at most two client secrets active at the same time, to allow rotation.",
                               "You can have a maximum of two client secrets active at a time for rotation."), [])
        self.assertEqual(check("Okta recommends assigning at least two owners to each AI agent.",
                               "Okta recommends that you assign at least two owners to an AI agent to ensure that it always has an owner."), [])


class BenchmarkMarking(Base):
    """Option C of P5: a second agent marks the benchmark without seeing the key."""
    U1, U2 = "https://developer.okta.com/docs/concepts/xaa/", "https://help.okta.com/oie/en-us/content/topics/x.htm"

    def setUp(self):
        super().setUp()
        self.key = self.tmp / "key.json"
        self.key.write_text(json.dumps([
            {"id": "b02", "claim": "Two-page claim.", "urls": [self.U1, self.U2],
             "expected": {self.U1: "partly_supported", self.U2: "partly_supported"},
             "trap": "needs both pages", "why": "secret reason", "anchor": {self.U1: "secret anchor"}},
            {"id": "b01", "claim": "One-page claim.", "urls": [self.U1], "expected": {self.U1: "supported"},
             "trap": "MUST vs SHOULD", "why": "secret reason"}]))

    def tool(self, *args):
        return self.run_("python3", self.root / "scripts/benchmark_marking.py", *args)

    def marks(self, verdicts, notes=()):
        rows = [{"id": n, "url": u, "verdict": v, "confidence": "high", "section": "", "reason": "r",
                 "quote": "one two three four five six" if v != "unsupported" else ""} for (n, u), v in verdicts.items()]
        path = self.tmp / "marks.json"
        path.write_text(json.dumps({"marker": {}, "pages": [], "marks": rows, "claim_notes": list(notes)}))
        return path

    def test_blind_file_hides_the_answers(self):
        out = self.tmp / "blind.json"
        self.ok(self.tool("blind", self.key, out))
        text = out.read_text()
        for secret in ("expected", "partly_supported", "secret", "MUST vs SHOULD", "trap", "anchor"):
            self.assertNotIn(secret, text)
        self.assertEqual([c["id"] for c in json.loads(text)], ["b01", "b02"])
        self.assertNotEqual(self.tool("blind", self.key, out).returncode, 0)

    def test_compare(self):
        agree = {("b01", self.U1): "supported", ("b02", self.U1): "partly_supported", ("b02", self.U2): "partly_supported"}
        self.assertIn("Agreement: 3 of 3", self.ok(self.tool("compare", self.key, self.marks(agree))))
        differ = {**agree, ("b02", self.U2): "supported"}
        result = self.tool("compare", self.key, self.marks(differ))
        self.assertEqual(result.returncode, 1)
        self.assertIn("DIFF b02", result.stdout)
        noted = self.tool("compare", self.key, self.marks(agree, [{"id": "b01", "note": "two readings"}]))
        self.assertIn("NOTE b01", noted.stdout)
        missing = dict(agree)
        del missing["b02", self.U2]
        self.assertEqual(self.tool("compare", self.key, self.marks(missing)).returncode, 2)

    def saved_pages(self):
        folder = self.tmp / "pages"
        folder.mkdir()
        index = []
        for number, (url, text) in enumerate([(self.U1, "Alpha beta gamma delta epsilon zeta.\nEta theta."),
                                              (self.U2, "One two three four five six seven.")], 1):
            (folder / ("page-%02d.txt" % number)).write_text(text)
            index.append({"file": "page-%02d.txt" % number, "url": url, "characters": len(text), "sha256": "x"})
        (folder / "index.json").write_text(json.dumps(index))
        return folder

    def test_packs_hold_one_page_each_and_no_answers(self):
        folder, blind, packs = self.saved_pages(), self.tmp / "blind.json", self.tmp / "packs"
        self.ok(self.tool("blind", self.key, blind))
        self.ok(self.tool("pack", blind, folder, packs))
        first, second = (packs / "pack-01.md").read_text(), (packs / "pack-02.md").read_text()
        self.assertIn("## Part B", first)
        self.assertNotIn("## Part A", first)
        self.assertIn("Alpha beta", first)
        self.assertNotIn("One two three", first)
        self.assertIn('"b01"', first)
        self.assertNotIn('"b01"', second)
        self.assertNotIn(self.U2, first.split("## The claims in this pack")[1])
        for secret in ('"expected":', "secret", "MUST vs SHOULD", '"trap"'):
            self.assertNotIn(secret, first + second)
        self.assertNotEqual(self.tool("pack", self.key, folder, self.tmp / "other").returncode, 0)

    def test_marks_from_packs_are_merged_and_quotes_checked(self):
        folder = self.saved_pages()
        one = {"marks": [{"id": "b01", "url": self.U1, "verdict": "supported", "confidence": "high", "quote": "Alpha beta  gamma\ndelta epsilon"},
                         {"id": "b02", "url": self.U1, "verdict": "partly_supported", "confidence": "high", "quote": "made up words not here"}]}
        two = {"marks": [{"id": "b02", "url": self.U2, "verdict": "partly_supported", "confidence": "low", "quote": "two three four five six"}]}
        paths = []
        for n, part in enumerate((one, two), 1):
            paths.append(self.tmp / ("marks-%02d.json" % n))
            paths[-1].write_text(json.dumps(part))
        result = self.tool("compare", self.key, *paths, "--pages", folder / "index.json")
        self.assertIn("Agreement: 3 of 3", result.stdout)
        self.assertIn("QUOTE b02", result.stdout)
        self.assertNotIn("QUOTE b01", result.stdout)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.tool("compare", self.key, paths[0], paths[0]).returncode, 2)
        quoted = self.tool("compare", self.key, str(self.tmp / "marks-*.json"), "--pages", folder / "index.json")
        self.assertIn("Agreement: 3 of 3", quoted.stdout)
        self.assertIn("Combined result differs for 0 claim(s) with several pages", quoted.stdout)
        self.assertEqual(self.tool("compare", self.key, str(self.tmp / "none-*.json")).returncode, 2)

    def test_settled_okta_key_is_valid(self):
        spec = importlib.util.spec_from_file_location("marking_t", self.root / "scripts/benchmark_marking.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        key = json.loads((self.root / "tests/reviewer_benchmark_okta.json").read_text())
        module.check_key(key)
        for item in key:
            self.assertEqual(set(item["anchor"]), set(item["urls"]), item["id"])
        verdicts = [v for item in key for v in item["expected"].values()]
        self.assertEqual((len(key), len(verdicts)), (32, 38))

    def test_candidate_pages_are_trusted(self):
        for name in ("review_claims", "verify_citations", "word_guard"):
            sys.modules.pop(name, None)
            self.addCleanup(sys.modules.pop, name, None)
        sys.path.insert(0, str(self.root / "scripts"))
        self.addCleanup(sys.path.remove, str(self.root / "scripts"))
        spec = importlib.util.spec_from_file_location("check_pages_t", self.root / "scripts/check_pages.py")
        sys.dont_write_bytecode = True
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        trusted = json.loads(module.rc.vc.TRUSTED.read_text(encoding="utf-8"))["sources"]
        urls = module.read_candidates(module.CANDIDATES)
        self.assertGreaterEqual(len(urls), 6)
        for url in urls:
            self.assertTrue(module.rc.vc.is_trusted(url, trusted), url)
        existing = self.tmp / "exists"
        existing.mkdir()
        result = self.run_("python3", self.root / "scripts/check_pages.py", "--save", existing, self.U1)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already exists", result.stderr)


class Documents(Base):
    def test_commit_messages_in_the_guide_are_accepted(self):
        guide = (SOURCE / "docs/git-commit-guide.md").read_text(encoding="utf-8")
        messages = re.findall(r"<<'EOF'\n(.*?)\n[ ]*EOF", guide, re.S)
        self.assertGreaterEqual(len(messages), 3)
        for message in messages:
            path = self.tmp / "message"
            path.write_text(message.replace("<project>", "demo") + "\n")
            self.ok(self.run_(sys.executable, ".claude/hooks/copilot_hooks.py", "commit-msg", path))


if __name__ == "__main__":
    unittest.main()
