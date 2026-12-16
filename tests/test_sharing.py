"""Tests for backing up, sharing and moving customers between two Macs."""
import importlib
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_sandbox import FAKE_DOCKER  # noqa: E402
from test_workspace import Base  # noqa: E402

ADDRESS = "https://git.example.com/me/acme.git"


class TwoMacs(Base):
    def setUp(self):
        super().setUp()
        online = self.tmp / "online"
        online.mkdir()
        self.online = online / "acme.git"
        config = self.tmp / "gitconfig"
        # Sends the example address to a local folder. The scripts are unchanged.
        config.write_text("[user]\n\tname = T\n\temail = t@example.com\n[init]\n\tdefaultBranch = main\n"
                          "[url \"%s/\"]\n\tinsteadOf = https://git.example.com/me/\n" % online)
        self.env["GIT_CONFIG_GLOBAL"] = str(config)
        docker = self.tmp / "bin/docker"
        docker.parent.mkdir()
        docker.write_text(FAKE_DOCKER % sys.executable)
        docker.chmod(0o755)
        (docker.parent / "docker.json").write_text("{}")
        self.env["PATH"] = str(docker.parent) + os.pathsep + self.env["PATH"]
        self.ok(self.run_("git", "init", "-q", "--bare", self.online))
        self.ok(self.run_("bash", "scripts/setup.sh"))
        self.other = self.tmp / "mac two"
        shutil.copytree(str(self.root), str(self.other))  # Already free of personal files.
        self.ok(self.new("customers/acme/one"))
        self.ok(self.script("backup-customer", "customers/acme", ADDRESS))

    def script(self, name, *args, mac=None):
        mac = mac or self.root
        return self.run_("bash", mac / "scripts" / (name + ".sh"), *args, cwd=mac)

    def restore(self):
        self.ok(self.script("restore-customer", "customers/acme", ADDRESS, mac=self.other))

    def work(self, mac, name):
        repo = mac / "customers/acme"
        (repo / "one" / name).write_text(name)
        self.ok(self.commit(repo, "one/" + name, scope="one"))

    def head(self, where):
        return self.git(where, "rev-parse", "main").strip()


class Sharing(TwoMacs):
    def test_taking_turns(self):
        self.restore()
        there, here = self.other / "customers/acme", self.root / "customers/acme"
        self.assertEqual(self.head(there), self.head(here))
        self.assertEqual(self.git(there, "status", "--porcelain"), "")
        self.work(self.other, "theirs.txt")
        self.ok(self.script("backup-customer", "customers/acme", mac=self.other))
        blocked = self.script("open-project", "customers/acme/one")
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("newer work online", blocked.stderr)
        self.assertIn("Brought in 1", self.ok(self.script("sync-customer", "customers/acme")))
        self.assertTrue((here / "one/theirs.txt").is_file())
        self.assertIn("up to date", self.ok(self.script("sync-customer", "customers/acme")))
        self.work(self.root, "mine.txt")
        self.assertIn("work to push", self.ok(self.script("sync-customer", "customers/acme")))
        self.assertIn("Pushed 1", self.ok(self.script("backup-customer", "customers/acme")))
        self.ok(self.script("sync-customer", "customers/acme", mac=self.other))
        self.assertEqual(self.head(there), self.head(here))

    def test_both_changed(self):
        self.restore()
        self.work(self.other, "theirs.txt")
        self.ok(self.script("backup-customer", "customers/acme", mac=self.other))
        self.work(self.root, "mine.txt")
        here = self.root / "customers/acme"
        mine, online = self.head(here), self.head(self.online)
        self.assertIn("newer work online", self.script("backup-customer", "customers/acme").stderr)
        self.assertIn("nothing was changed", self.script("sync-customer", "customers/acme").stderr)
        self.assertEqual(self.head(here), mine)
        self.assertEqual(self.head(self.online), online)
        self.assertIn("saved/", self.ok(self.script("sync-customer", "--combine", "customers/acme")))
        self.assertEqual(self.head(here), online)
        saved = self.git(here, "branch", "--list", "saved/*", "--format=%(refname:short)").strip()
        self.assertEqual(self.git(here, "rev-parse", saved).strip(), mine)
        # Merge as Claude would in the container, then back up normally.
        self.git(here, "merge", "-q", "--no-edit", saved)
        self.ok(self.script("backup-customer", "customers/acme"))
        self.assertEqual(self.head(self.online), self.head(here))
        self.ok(self.script("sync-customer", "customers/acme", mac=self.other))
        self.assertTrue((self.other / "customers/acme/one/mine.txt").is_file())

    def test_sync_protects_unsaved_work_and_flags_rule_changes(self):
        self.restore()
        there = self.other / "customers/acme"
        (there / "one/CLAUDE.md").write_text("changed")
        self.ok(self.commit(there, "one/CLAUDE.md", scope="one"))
        self.ok(self.script("backup-customer", "customers/acme", mac=self.other))
        draft = self.root / "customers/acme/one/draft.txt"
        draft.write_text("x")
        self.assertIn("commit your changes first", self.script("sync-customer", "customers/acme").stderr)
        draft.unlink()
        self.assertIn("one/CLAUDE.md", self.ok(self.script("sync-customer", "customers/acme")))

    def test_restore_refuses_bad_sources(self):
        self.restore()
        self.assertIn("already exists", self.script("restore-customer", "customers/acme", ADDRESS, mac=self.other).stderr)
        for address in ("/tmp/x", "ext::sh -c x", "https://user:pw@git.example.com/x"):
            self.assertNotEqual(self.script("restore-customer", "customers/new", address, mac=self.other).returncode, 0)
        plain, bare = self.tmp / "plain", self.online.parent / "plain.git"
        self.ok(self.run_("git", "init", "-q", plain))
        (plain / "a").write_text("a")
        self.git(plain, "add", "a")
        self.git(plain, "commit", "-qm", "x")
        self.ok(self.run_("git", "clone", "-q", "--bare", plain, bare))
        result = self.script("restore-customer", "customers/plain", "https://git.example.com/me/plain.git", mac=self.other)
        self.assertIn("no project", result.stderr)
        self.assertFalse((self.other / "customers/plain").exists())
        self.assertFalse((self.other / ".sandbox/backups/plain.git").exists())


class Moving(TwoMacs):
    def test_move_check(self):
        check = self.script("move-check")
        self.assertEqual(check.returncode, 1)
        self.assertIn("uncommitted changes", check.stdout)
        core = self.tmp / "online/core.git"
        self.ok(self.run_("git", "init", "-q", "--bare", core))
        self.git(self.root, "add", "--", ".")
        self.ok(self.run_("git", "-C", self.root, "commit", "-q", "--no-verify", "-m", "x"))
        self.git(self.root, "remote", "add", "origin", str(core))
        self.git(self.root, "push", "-q", "origin", "main")
        self.assertIn("READY TO MOVE", self.ok(self.script("move-check")))
        terraform = self.root / "customers/acme/one/poc/terraform"
        terraform.mkdir()
        (terraform / "terraform.tfstate").write_text("{}")
        (terraform / "terraform.tfvars.example").write_text("")
        self.work(self.root, "new.txt")
        (self.root / "customers/acme/one/draft.txt").write_text("x")
        self.ok(self.new("customers/globex/one"))
        check = self.script("move-check")
        for text in ("terraform.tfstate", "draft.txt", "branch 'main' has work", "customers/globex <address>"):
            self.assertIn(text, check.stdout)
        self.assertNotIn(".example", check.stdout)
        (self.root / "customers/acme/.git/commondir").write_text("x")
        self.assertIn("tampered", self.script("move-check").stdout)

    def module(self):
        sys.path.insert(0, str(self.root / "scripts"))
        self.addCleanup(sys.path.remove, str(self.root / "scripts"))
        sys.modules.pop("sandbox", None)
        self.addCleanup(sys.modules.pop, "sandbox", None)
        return importlib.import_module("sandbox")

    def test_import_accepts_only_expected_files(self):
        module, repo = self.module(), self.root / "customers/acme"
        source = self.tmp / "source"

        def attempt(name, content="{}", link=None):
            shutil.rmtree(str(source), ignore_errors=True)
            (source / name).parent.mkdir(parents=True)
            if link:
                os.symlink(link, str(source / name))
            else:
                (source / name).write_text(content)
            return module.place_files(source, repo)
        self.assertEqual(attempt("one/poc/terraform.tfstate"), ["one/poc/terraform.tfstate"])
        self.assertEqual((repo / "one/poc/terraform.tfstate").stat().st_mode & 0o777, 0o600)
        attempt("one/poc/terraform.tfstate")
        for name, content, link in (("one/poc/terraform.tfstate", "different", None), ("one/poc/run.sh", "x", None), (".git/x.pem", "x", None),
                                    ("missing/x.tfstate", "x", None), ("one/poc/y.tfstate", None, "/etc/passwd")):
            with self.assertRaises(module.Problem, msg=name):
                attempt(name, content, link)
        os.symlink(str(self.tmp), str(repo / "one/poc/out"))
        self.assertRaises(module.Problem, attempt, "one/poc/out/x.tfstate")
        self.assertFalse((self.tmp / "x.tfstate").exists())
        self.assertEqual([str(p) for p in module.private_files(repo)], ["one/poc/terraform.tfstate"])

    def test_state_commands_need_a_terminal(self):
        (self.root / "customers/acme/one/poc/terraform.tfstate").write_text("{}")
        self.assertIn("own terminal", self.script("export-state", "customers/acme").stderr)
        self.assertEqual([p for p in (self.root / ".sandbox/exports").iterdir()], [])

    @unittest.skipUnless(shutil.which("age") and sys.platform.startswith("linux"), "needs the 'age' tool on Linux; the container has it")
    def test_real_encryption_round_trip(self):
        """Runs the container's own script, with its fixed paths moved here."""
        work = self.tmp / "age"
        for name in ("in/one", "out", "back", "run", "tmp"):
            (work / name).mkdir(parents=True)
        (work / "in/one/-odd name.tfstate").write_text("secret-state")
        (work / "run/files").write_bytes(b"./one/-odd name.tfstate\0")
        text = (self.root / "sandbox/state.sh").read_text()

        def go(action, out, passphrase):
            script = work / "state.sh"
            places = {"/run/copilot": work / "run", "/tmp/files.tar": work / "tmp/files.tar", "/in": work / "in", "/out": work / out}
            script.write_text(re.sub(r"(?<=[ ])(/run/copilot|/tmp/files\.tar|/in\b|/out\b)", lambda m: str(places[m.group(1)]), text))
            child, terminal = pty.fork()
            if child == 0:
                os.execvp("bash", ["bash", str(script), action])
            shown, sent, limit = b"", 0, time.time() + 60
            while time.time() < limit:
                if select.select([terminal], [], [], 1)[0]:
                    try:
                        data = os.read(terminal, 4096)
                    except OSError:
                        break
                    if not data:
                        break
                    shown += data
                    if shown.lower().count(b"passphrase") > sent:
                        sent = shown.lower().count(b"passphrase")
                        time.sleep(0.3)
                        os.write(terminal, passphrase + b"\n")
            return os.waitstatus_to_exitcode(os.waitpid(child, 0)[1])
        self.assertEqual(go("export", "out", b"long test passphrase"), 0)
        sealed = (work / "out/export.age").read_bytes()
        self.assertNotIn(b"secret-state", sealed)
        (work / "run/export.age").write_bytes(sealed)
        self.assertNotEqual(go("import", "back", b"wrong passphrase"), 0)
        self.assertEqual(list((work / "back").iterdir()), [])
        self.assertEqual(go("import", "back", b"long test passphrase"), 0)
        self.assertEqual((work / "back/one/-odd name.tfstate").read_text(), "secret-state")


if __name__ == "__main__":
    unittest.main()
