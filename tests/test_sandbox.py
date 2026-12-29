"""Tests for the customer containers and backups. Docker is replaced by a fake.

For a test of the real container, run:
  scripts/open-project.sh --test customers/<customer>/<project>
"""
import asyncio
import importlib
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_workspace import FAKE_TOKEN, SOURCE, Base  # noqa: E402

FAKE_DOCKER = """#!%s
import json, os, sys
here = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
open(here + "/docker.log", "a").write(json.dumps(args) + "\\n")
plan = json.load(open(here + "/docker.json"))
if args[0] == "version": print(plan.get("version", "29.0.0"))
elif args[0] == "ps" and plan.get("running"): print("abc")
elif args[0] == "logs": print("READY\\nBLOCKED evil.example.com:443" if not plan.get("broken") else "")
elif args[:2] == ["image", "inspect"]: sys.exit(1 if plan.get("no_image") else 0)
elif args[0] == "run": sys.exit(plan.get("exit", 0))
"""


class Sandboxed(Base):
    def setUp(self):
        super().setUp()
        config = self.tmp / "gitconfig"
        config.write_text("[user]\n\tname = T\n\temail = t@example.com\n")
        self.env["GIT_CONFIG_GLOBAL"] = str(config)
        self.ok(self.run_("bash", "scripts/setup.sh"))
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        docker = self.bin / "docker"
        docker.write_text(FAKE_DOCKER % sys.executable)
        docker.chmod(0o755)
        self.plan()
        self.env["PATH"] = str(self.bin) + os.pathsep + self.env["PATH"]
        self.ok(self.new("customers/acme/one"))
        self.ok(self.new("customers/acme/two"))
        self.ok(self.new("customers/globex/one"))
        self.acme = self.root / "customers/acme"
        (self.root / ".sandbox").mkdir()
        self.settings()

    def plan(self, **plan):
        (self.bin / "docker.json").write_text(json.dumps(plan))

    def settings(self, **values):
        (self.root / ".sandbox/acme.json").write_text(json.dumps(dict({"okta_org": "acme-demo.oktapreview.com", "okta_client_id": "0oaabc123"}, **values)))

    def open(self, *args):
        return self.run_("bash", "scripts/open-project.sh", *args)

    def calls(self, name):
        log = self.bin / "docker.log"
        return [c for c in map(json.loads, log.read_text().splitlines()) if c[0] == name] if log.exists() else []


class Opening(Sandboxed):
    def test_container_command(self):
        self.ok(self.open("customers/acme/one", "--", "--continue"))
        command = self.calls("run")[0]
        text = " ".join(command)
        mounts = [m for m in command if m.startswith("type=bind")]
        writable = sorted(re.search(r"target=([^,]+)", m).group(1) for m in mounts if not m.endswith(",readonly"))
        self.assertEqual(writable, ["/workspace/customers/acme", "/workspace/customers/acme/.git"])
        for target in (".git/hooks", ".git/config", ".claude", "one/.claude", "two/.claude"):
            self.assertTrue(any("target=/workspace/customers/acme/%s,readonly" % target in m for m in mounts), target)
        sources = [re.search(r"source=([^,]+)", m).group(1) for m in mounts]
        self.assertNotIn("globex", text)
        self.assertNotIn(str(self.root), sources)
        self.assertNotIn(str(self.root / ".git"), sources)
        self.assertNotIn(str(self.root / ".sandbox"), sources)
        self.assertNotIn("docker.sock", text)
        for flag in ("--cap-drop ALL", "--security-opt no-new-privileges", "--read-only", "--network okta-copilot-acme-net", "--dns 127.0.0.1", "--memory 4g"):
            self.assertIn(flag, text)
        self.assertEqual(command[-2:], ["/opt/copilot/start.sh", "--continue"])
        self.assertTrue(any("--internal" in c and "okta-copilot-acme-net" in c for c in self.calls("network")))

    def brain(self, code=0):
        vault = self.tmp / "My Brain"
        for folder in ("wiki", "okf", "raw", "tools"):
            (vault / folder).mkdir(parents=True, exist_ok=True)
        (vault / "tools/brain.py").write_text("import sys\nprint('PROBLEM HERE')\nsys.exit(%d)\n" % code)
        return vault

    def connect(self, path):
        return self.run_("bash", "scripts/connect-second-brain.sh", str(path))

    def test_second_brain_is_read_only_and_limited(self):
        self.ok(self.open("customers/acme/one"))
        self.assertNotIn("/second-brain", " ".join(self.calls("run")[0]))
        vault = self.brain()
        self.ok(self.connect(vault))
        self.ok(self.open("customers/acme/one"))
        mounts = [m for m in self.calls("run")[1] if "/second-brain" in m]
        self.assertEqual(mounts, ["type=bind,source=%s/%s,target=/second-brain/%s,readonly" % (vault, n, n) for n in ("wiki", "okf")])
        self.ok(self.open("--no-second-brain", "customers/acme/one"))
        self.assertNotIn("/second-brain", " ".join(self.calls("run")[2]))

    def test_second_brain_problems_stop_the_session(self):
        self.assertNotEqual(self.connect(self.tmp / "missing").returncode, 0)
        self.assertNotEqual(self.connect(self.root / "docs").returncode, 0)
        self.ok(self.connect(self.brain()))
        self.brain(code=1)
        result = self.open("customers/acme/one")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("PROBLEM HERE", result.stderr)
        self.assertEqual(self.calls("run"), [])
        vault = self.brain()
        (vault / "wiki").rmdir()
        (vault / "wiki").symlink_to(vault / "raw")
        self.assertNotEqual(self.open("customers/acme/one").returncode, 0)

    def test_network_list_and_cleanup(self):
        result = self.open("customers/acme/one")
        self.assertIn("evil.example.com", self.ok(result))
        hosts = self.calls("create")[0]
        hosts = hosts[hosts.index("/opt/copilot/egress_proxy.py") + 1:]
        self.assertIn("acme-demo.oktapreview.com", hosts)
        self.assertIn("www.rfc-editor.org", hosts)
        for host in ("github.com", "pypi.org", "registry.npmjs.org"):
            self.assertNotIn(host, hosts)
        self.ok(self.open("--allow-packages", "--allow-host", "api.example.com", "customers/acme/one"))
        later = self.calls("create")[1]
        self.assertIn("pypi.org", later)
        self.assertIn("api.example.com", later)
        self.assertEqual(self.calls("rm")[-1], ["rm", "-f", "okta-copilot-acme-egress"])
        self.assertFalse((self.root / ".sandbox/run/acme.mcp.json").exists())
        self.assertNotEqual(self.open("--allow-host", "*.example.com", "customers/acme/one").returncode, 0)

    def test_failures_stop_and_clean_up(self):
        self.plan(broken=True)
        self.assertNotEqual(self.open("customers/acme/one").returncode, 0)
        self.assertEqual(self.calls("run"), [])
        self.assertEqual(self.calls("network")[-1][1], "rm")
        self.plan(version="27.5.1")
        self.assertIn("28 or later", self.open("customers/acme/one").stderr)
        self.plan(running=True)
        self.assertIn("already open", self.open("customers/acme/one").stderr)
        self.assertNotEqual(self.new("customers/acme/three").returncode, 0)
        self.plan(exit=7)
        self.assertEqual(self.open("customers/acme/one").returncode, 7)
        self.plan(no_image=True)
        self.ok(self.open("customers/acme/one"))
        self.assertEqual(len(self.calls("build")), 1)

    def test_bad_projects_and_missing_settings(self):
        for path in ("customers/acme", "customers/acme/none", "customers/../x/y", "/etc/x/y", "customers/nobody/one"):
            self.assertNotEqual(self.open(path).returncode, 0, path)
        (self.root / ".sandbox/acme.json").unlink()
        self.assertIn("own terminal", self.open("customers/acme/one").stderr)
        os.symlink(str(self.root / "customers/globex/one"), str(self.acme / "link"))
        self.assertNotEqual(self.open("customers/acme/link").returncode, 0)

    def test_okta_settings_stay_outside_the_project(self):
        sys.path.insert(0, str(self.root / "scripts"))
        self.addCleanup(sys.path.remove, str(self.root / "scripts"))
        sys.modules.pop("sandbox", None)
        self.addCleanup(sys.modules.pop, "sandbox", None)
        module = importlib.import_module("sandbox")
        config = module.mcp_config({"okta_org": "a.okta.com", "okta_client_id": "0oaabc"})["mcpServers"]["okta-mcp-server"]["env"]
        self.assertEqual(config["OKTA_ORG_URL"], "https://a.okta.com")
        self.assertNotIn(".manage", config["OKTA_SCOPES"])
        self.assertEqual(module.mcp_config({})["mcpServers"], {})
        self.assertEqual(module.clean_host("https://Acme.okta.com/"), "acme.okta.com")
        for bad in ("a.okta.com/x", "127.0.0.1", "localhost", "a b.com", "a.com,b.com"):
            self.assertRaises(module.Problem, module.clean_host, bad)

    def test_terraform_version_is_the_same_everywhere(self):
        version = re.search(r'version = "([\d.]+)"', (SOURCE / "sandbox/provider.tf").read_text()).group(1)
        self.assertIn('version = "%s"' % version, (SOURCE / "templates/skills/okta-terraform.md").read_text())
        self.assertIn("Terraform provider " + version, (SOURCE / "templates/skills/stack-router.md").read_text())

    def test_every_docker_file_is_in_the_image(self):
        text = (SOURCE / "sandbox/Dockerfile").read_text()
        for path in (SOURCE / "sandbox").iterdir():
            if path.name not in ("Dockerfile", "__pycache__", ".DS_Store"):
                self.assertIn(path.name, text)


class TrustPerCustomer(Sandboxed):
    def person(self, args, answers):
        """Run in a pseudo-terminal and answer each prompt in turn."""
        import pty, select, time
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(str(self.root))
            os.execvpe(sys.executable, [sys.executable] + [str(a) for a in args], self.env)
        out, end, left = b"", time.time() + 30, list(answers)
        while time.time() < end:
            if select.select([fd], [], [], 0.2)[0]:
                try:
                    data = os.read(fd, 65536)
                except OSError:
                    break
                if not data:
                    break
                out += data
                if left and out.rstrip().endswith(b"':"):
                    os.write(fd, (left.pop(0) + "\n").encode())
        os.close(fd)
        return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), out.decode()

    def trust(self, *args, answers=("yes",)):
        return self.person([self.root / "scripts/trust_source.py"] + list(args), answers)

    def test_one_customer_only(self):
        url = "https://docs.vendor.example/api/"
        self.assertEqual(self.run_(sys.executable, "scripts/trust_source.py", "add", "customers/acme", url, "Vendor").returncode, 1,
                         "needs a person at a terminal")
        code, out = self.trust("add", "customers/acme", url, "Vendor", answers=("no",))
        self.assertEqual(code, 1, out)
        code, out = self.trust("add", "customers/acme", url, "Vendor", "--exclude", "blog")
        self.assertEqual(code, 0, out)
        settings = json.loads((self.root / ".sandbox/acme.json").read_text())
        self.assertEqual(settings["okta_org"], "acme-demo.oktapreview.com", "other settings are kept")
        self.assertEqual(settings["trusted_sources"][0]["exclude_segments"], ["blog"])
        record = json.loads((self.acme / "trusted-sources.project.json").read_text())
        self.assertEqual(record["sources"][0]["host"], "docs.vendor.example")
        log = subprocess.run(["git", "-C", str(self.acme), "log", "-1", "--format=%s"], capture_output=True, text=True, env=self.env).stdout
        self.assertIn("chore(acme): trust", log)
        self.assertIn("already trusted", self.trust("add", "customers/acme", url + "v2/", "Vendor")[1])
        # The container gets the list at a fixed read-only place, and the proxy lets the host through.
        self.ok(self.open("customers/acme/one"))
        command = self.calls("run")[-1]
        self.assertTrue(any("target=/run/copilot/trusted-sources.json,readonly" in m for m in command))
        self.assertIn("docs.vendor.example", self.calls("create")[-1])
        self.assertFalse((self.root / ".sandbox/run/acme.trust.json").exists())
        # Citation checks on the Mac find the customer's list from the folder.
        refs = {"id": "ref-vendor", "title": "Vendor API", "url": url + "auth", "date_accessed": "2026-12-29",
                "key_fact": "The token endpoint requires mutual TLS.", "source_type": "vendor-doc", "verification": "fact-checked"}
        for customer, expected in (("acme", 0), ("globex", 1)):
            path = self.root / "customers" / customer / "one" / "references.json"
            path.write_text(json.dumps([refs]))
            result = self.run_(sys.executable, "scripts/verify_citations.py", "--registry-only", path)
            self.assertEqual(result.returncode, expected, customer + result.stdout)
            self.assertEqual("not a trusted source" in result.stdout, bool(expected), result.stdout)
        # Other customers are not affected.
        (self.root / ".sandbox/globex.json").write_text(json.dumps({"okta_org": "", "okta_client_id": ""}))
        self.ok(self.open("customers/globex/one"))
        self.assertNotIn("docs.vendor.example", self.calls("create")[-1])
        code, out = self.trust("remove", "customers/acme", url)
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads((self.root / ".sandbox/acme.json").read_text())["trusted_sources"], [])

    def test_global_and_whole_host(self):
        code, out = self.trust("add", "--global", "https://docs.example.org/", "Example", "--whole-host", answers=("no",))
        self.assertEqual(code, 1, out)
        code, out = self.trust("add", "--global", "https://docs.example.org/", "Example", "--whole-host", answers=("whole host", "yes"))
        self.assertEqual(code, 0, out)
        self.assertIn("git add -- templates/trusted-sources.json", out)
        listed = json.loads((self.root / "templates/trusted-sources.json").read_text())["sources"]
        self.assertEqual(listed[-1]["host"], "docs.example.org")
        self.assertIn("docs.example.org", self.ok(self.run_(sys.executable, "scripts/trust_source.py", "list", "--global")))
        code, out = self.trust("add", "customers/acme", "https://docs.example.org/x/", "Example")
        self.assertIn("already trusted by", out)
        code, out = self.trust("add", "customers/acme", "https://community.example.org/x/", "Example")
        self.assertIn("anyone can write", out)
        code, out = self.trust("remove", "--global", "https://docs.example.org/")
        self.assertEqual(code, 0, out)

    def test_broken_project_list_stops_the_session(self):
        self.settings(trusted_sources=[{"host": "docs.vendor.example", "path_prefix": "api/", "owner": "V"}])
        self.assertNotEqual(self.open("customers/acme/one").returncode, 0)


class Tampering(Sandboxed):
    def tampered(self):
        self.assertNotEqual(self.open("customers/acme/one").returncode, 0)
        self.assertNotEqual(self.new("customers/acme/three").returncode, 0)
        self.assertNotEqual(self.run_("bash", "scripts/backup-customer.sh", "customers/acme").returncode, 0)

    def test_planted_settings_never_run(self):
        """Each trap would create a file on the Mac if Git obeyed it."""
        trap = self.tmp / "trapped"
        script = self.tmp / "trap.sh"
        script.write_text("#!/bin/sh\ntouch '%s'\n" % trap)
        script.chmod(0o755)
        git_dir = self.acme / ".git"
        config = (git_dir / "config").read_text()
        for extra in ("[core]\n\tfsmonitor = '%s'\n" % script, "[include]\n\tpath = /tmp/x\n", "[alias]\n\tstatus = !%s\n" % script,
                      "[core]\n\tsshCommand = %s\n" % script, "[remote \"o\"]\n\turl = ext::sh -c x\n", "[filter \"x\"]\n\tclean = %s\n" % script):
            (git_dir / "config").write_text(config + extra)
            self.tampered()
        (git_dir / "config").write_text(config)
        evil = self.acme / "one/poc/evil"
        evil.mkdir()
        (evil / "config").write_text(config + "[core]\n\tfsmonitor = %s\n" % script)
        (git_dir / "commondir").write_text("../one/poc/evil\n")
        self.tampered()
        (git_dir / "commondir").unlink()
        hook = git_dir / "hooks/pre-commit"
        good = hook.read_text()
        hook.write_text(script.read_text())
        self.tampered()
        hook.write_text(good)
        (git_dir / "hooks/post-checkout").write_text("x")
        self.tampered()
        (git_dir / "hooks/post-checkout").unlink()
        self.assertFalse(trap.exists())
        self.ok(self.open("customers/acme/one"))

    def test_nested_repository_and_swapped_git_folder(self):
        nested = self.acme / "one/poc/sub"
        nested.mkdir()
        self.git(nested, "init", "-q")
        (nested / "a").write_text("a")
        self.git(nested, "add", "a")
        self.ok(self.run_("git", "-C", nested, "commit", "-qm", "x"))
        self.git(self.acme, "add", "one/poc/sub")
        self.tampered()
        self.git(self.acme, "rm", "-q", "-f", "--cached", "one/poc/sub")
        self.ok(self.open("customers/acme/one"))
        os.rename(str(self.acme / ".git"), str(self.tmp / "real"))
        os.symlink(str(self.tmp / "real"), str(self.acme / ".git"))
        self.tampered()


class Backup(Sandboxed):
    def backup(self, *args):
        return self.run_("bash", "scripts/backup-customer.sh", "customers/acme", *args)

    def test_backup_push_and_secret_scan(self):
        self.assertIn("No online backup", self.ok(self.backup()))
        store = self.root / ".sandbox/backups/acme.git"
        head = self.git(self.acme, "rev-parse", "HEAD")
        self.assertEqual(self.git(store, "rev-parse", "main"), head)
        for bad in ("ext::sh -c x", "https://user:pw@example.com/x", "/tmp/x", "--upload-pack=x"):
            self.assertNotEqual(self.backup(bad).returncode, 0, bad)
        online = self.tmp / "online.git"
        self.ok(self.run_("git", "init", "-q", "--bare", online))
        self.git(store, "remote", "add", "origin", str(online))
        self.assertIn("Pushed 3 new", self.ok(self.backup()))
        self.assertEqual(self.git(online, "rev-parse", "main"), head)
        # A commit that skipped the container's own hooks is still caught.
        (self.acme / "one/poc/a.txt").write_text(FAKE_TOKEN)
        self.git(self.acme, "add", "one/poc/a.txt")
        self.git(self.acme, "commit", "-q", "--no-verify", "-m", "x")
        result = self.backup()
        self.assertIn("nothing was pushed", result.stderr)
        self.assertNotIn(FAKE_TOKEN, result.stderr)
        self.assertEqual(self.git(online, "rev-parse", "main"), head)

    def test_rewritten_history_is_refused(self):
        self.ok(self.backup())
        store = self.root / ".sandbox/backups/acme.git"
        before = self.git(store, "rev-parse", "main")
        self.git(self.acme, "reset", "-q", "--hard", "HEAD~1")
        (self.acme / "x").write_text("x")
        self.git(self.acme, "add", "x")
        self.git(self.acme, "commit", "-q", "--no-verify", "-m", "x")
        self.assertNotEqual(self.backup().returncode, 0)
        self.assertEqual(self.git(store, "rev-parse", "main"), before)


class PrivateRepository(Base):
    """Customer repositories must stay private; only the user makes one public."""
    def setUp(self):
        super().setUp()
        sys.dont_write_bytecode = True
        sys.path.insert(0, str(SOURCE / "scripts"))
        self.addCleanup(sys.path.remove, str(SOURCE / "scripts"))
        sys.modules.pop("sandbox", None)
        self.addCleanup(sys.modules.pop, "sandbox", None)
        self.module = importlib.import_module("sandbox")

    def test_addresses(self):
        address = self.module.anonymous_address
        self.assertEqual(address("git@github.com:acme/poc.git"), "https://github.com/acme/poc.git")
        self.assertEqual(address("ssh://git@github.com/acme/poc.git"), "https://github.com/acme/poc.git")
        self.assertEqual(address("https://github.com/acme/poc.git"), "https://github.com/acme/poc.git")
        for local in ("/tmp/x.git", "./x", "file:///tmp/x"):
            self.assertIsNone(address(local), local)

    def test_public_repository_is_refused(self):
        online = self.tmp / "online.git"
        self.ok(self.run_("git", "init", "-q", "--bare", online))
        store = self.tmp / "store.git"
        self.ok(self.run_("git", "init", "-q", "--bare", store))
        self.git(store, "remote", "add", "origin", str(online))
        self.module.store_git = lambda customer: ["git", "--git-dir", str(store)]
        # A local path stands in for an address that anyone can read.
        self.module.anonymous_address = lambda address: address
        self.assertTrue(self.module.publicly_readable(str(online)))
        with self.assertRaises(self.module.Problem) as caught:
            self.module.check_private("acme", False)
        self.assertIn("must be private", str(caught.exception))
        self.module.check_private("acme", True)
        self.assertFalse(self.module.publicly_readable(str(self.tmp / "missing.git")) is True)


class Proxy(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(SOURCE / "sandbox"))
        self.addCleanup(sys.path.remove, str(SOURCE / "sandbox"))
        sys.modules.pop("egress_proxy", None)
        self.addCleanup(sys.modules.pop, "egress_proxy", None)
        sys.dont_write_bytecode = True
        self.module = importlib.import_module("egress_proxy")
        self.logs = []
        self.module.log = self.logs.append

    def test_request_rules(self):
        allowed = {"ok.example.com"}
        check = self.module.wanted_host
        self.assertEqual(check("CONNECT OK.example.com.:443 HTTP/1.1", allowed), ("ok.example.com", 443))
        for line in ("CONNECT ok.example.com:22 HTTP/1.1", "CONNECT ok.example.com.evil.com:443 HTTP/1.1", "CONNECT evil-ok.example.com:443 HTTP/1.1",
                     "CONNECT sub.ok.example.com:443 HTTP/1.1", "GET http://ok.example.com/ HTTP/1.1", "CONNECT 1.2.3.4:443 HTTP/1.1", "CONNECT ok.example.com:443 HTTP/1.1 x", ""):
            self.assertIsNone(check(line, allowed), line)

    def test_private_addresses_are_refused(self):
        async def lookup(address):
            loop = asyncio.get_running_loop()

            async def fake(*args, **kwargs):
                return [(0, 0, 0, "", (address, 443))]
            loop.getaddrinfo = fake
            return await self.module.resolve("x", 443)
        for address in ("127.0.0.1", "10.0.0.5", "192.168.1.1", "169.254.169.254", "::1", "fd00::1"):
            self.assertEqual(asyncio.run(lookup(address)), [], address)
        self.assertEqual(asyncio.run(lookup("8.8.8.8")), ["8.8.8.8"])

    def test_tunnel_and_refusal(self):
        async def scenario():
            async def echo(reader, writer):
                writer.write(b"got " + await reader.read(100))
                await writer.drain()
                writer.close()
            target = await asyncio.start_server(echo, "127.0.0.1", 0)
            port = target.sockets[0].getsockname()[1]
            real = self.module.wanted_host
            self.module.wanted_host = lambda line, allowed: (real(line, allowed) or (None,))[0] and ("ok.example.com", port)

            async def local(*_args):
                return ["127.0.0.1"]
            self.module.resolve = local
            proxy = await self.module.serve({"ok.example.com"}, "127.0.0.1", 0)
            address = proxy.sockets[0].getsockname()

            async def ask(host, payload):
                reader, writer = await asyncio.open_connection(*address[:2])
                writer.write(("CONNECT %s:443 HTTP/1.1\r\n\r\n" % host).encode())
                head = await reader.readuntil(b"\r\n\r\n")
                body = b""
                if b" 200 " in head:
                    writer.write(payload)
                    body = await asyncio.wait_for(reader.read(), 5)
                writer.close()
                return head.split(b"\r\n")[0], body
            good = await ask("ok.example.com", b"hello")
            bad = await ask("evil.example.com", b"hello")
            proxy.close()
            target.close()
            return good, bad
        good, bad = asyncio.run(scenario())
        self.assertEqual(good, (b"HTTP/1.1 200 Connection established", b"got hello"))
        self.assertIn(b"403", bad[0])
        self.assertEqual(self.logs, ["BLOCKED evil.example.com:443"])


if __name__ == "__main__":
    unittest.main()
