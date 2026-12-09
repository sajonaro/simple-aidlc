import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from tests.helpers import core
from aidlc_cli.install import install, uninstall

COMMON = ["docs/aidlc/process.md", "docs/aidlc/setup.md", "docs/aidlc/reference.md", "docs/aidlc/po-guide.md",
          "docs/aidlc/developer-guide.md", "docs/aidlc/img/po-gitlab-board.svg", ".aidlc/bin/aidlc", ".aidlc/docker/Dockerfile", ".aidlc/lib/aidlc_cli/cli.py",
          ".aidlc/lib/aidlc_cli/providers/azure.py", ".aidlc/VERSION",
          ".aidlc/skills/aidlc-intake/SKILL.md", ".claude/skills/aidlc-build/SKILL.md",
          ".cursor/commands/aidlc-review.md", "knowledge/glossary.md", "inbox/README.md", "CLAUDE.md", ".mcp.json", ".cursor/mcp.json"]
PER_HOST = {
    "github": [".github/ISSUE_TEMPLATE/1-request.yml", ".github/pull_request_template.md"],
    "gitlab": [".gitlab/issue_templates/Request.md", ".gitlab/merge_request_templates/Default.md"],
    "azure": [".azuredevops/pull_request_template.md"],
}


def quiet_install(*args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return install(*args, **kwargs)


class Install(unittest.TestCase):
    def test_each_host_gets_its_own_templates(self):
        for host, files in PER_HOST.items():
            with self.subTest(host=host), tempfile.TemporaryDirectory() as tmp:
                t = Path(tmp)
                quiet_install(t, provider=host)
                for rel in COMMON + files:
                    self.assertTrue((t / rel).is_file(), rel)
                others = [f for h, fs in PER_HOST.items() if h != host for f in fs]
                for rel in others:
                    self.assertFalse((t / rel).exists(), rel)
                self.assertFalse(list(t.rglob("__pycache__")))

    def test_upgrade_keeps_team_files_and_merges_agents(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "AGENTS.md").write_text("# Product rules\n\nUse tabs.\n")
            (t / "CLAUDE.md").write_text("Be terse.\n")
            quiet_install(t, provider="github")
            (t / "knowledge/glossary.md").write_text("team edits\n")
            quiet_install(t, provider="github")
            self.assertEqual((t / "knowledge/glossary.md").read_text(), "team edits\n")
            agents = (t / "AGENTS.md").read_text()
            self.assertIn("Use tabs.", agents)
            self.assertEqual(agents.count(core.AGENTS_START), 1)
            self.assertEqual((t / "CLAUDE.md").read_text(), "@AGENTS.md\n\nBe terse.\n")
            self.assertFalse((t / ".cursor/commands/aidlc-review.md").read_text().startswith("---"))
            quiet_install(t, provider="github", force=True)
            self.assertNotEqual((t / "knowledge/glossary.md").read_text(), "team edits\n")

    def test_upgrade_removes_the_old_docs_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / ".aidlc/docs").mkdir(parents=True)
            (t / ".aidlc/img").mkdir()
            (t / ".aidlc/PROCESS.md").write_text("old")
            quiet_install(t, provider="github")
            for old in (".aidlc/PROCESS.md", ".aidlc/docs", ".aidlc/img"):
                self.assertFalse((t / old).exists(), old)
            self.assertTrue((t / "docs/aidlc/process.md").is_file())

    def test_one_line_installer_piped_into_sh(self):
        # Like `curl ... | sh`: the script arrives on stdin. Local source, no Docker.
        import os
        import subprocess
        from tests.helpers import ROOT
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-q", tmp], check=True)
            env = {**os.environ, "AIDLC_SOURCE": str(ROOT), "AIDLC_NATIVE": "1"}
            subprocess.run(["sh", "-s", "--", "--provider", "gitlab"], input=(ROOT / "install.sh").read_text(),
                           cwd=tmp, env=env, capture_output=True, text=True, check=True)
            self.assertTrue((Path(tmp) / ".aidlc/bin/aidlc").is_file())
            self.assertTrue((Path(tmp) / ".gitlab/issue_templates/Request.md").is_file())
            self.assertTrue((Path(tmp) / "docs/aidlc/po-guide.md").is_file())

    def test_installed_launcher_runs_natively(self):
        # The Docker path is checked by hand (see README); AIDLC_NATIVE=1 skips Docker.
        import os
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            quiet_install(Path(tmp), provider="gitlab")
            launcher = Path(tmp) / ".aidlc/bin/aidlc"
            self.assertTrue(os.access(launcher, os.X_OK))
            out = subprocess.run(["sh", str(launcher), "--version"], env={**os.environ, "AIDLC_NATIVE": "1"},
                                 capture_output=True, text=True, check=True).stdout
            self.assertIn("aidlc", out)
            self.assertFalse(list(Path(tmp).rglob("__pycache__")))


class Choices(unittest.TestCase):
    def test_claude_only_without_templates(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            quiet_install(t, provider="gitlab", assistants=["claude"], templates=False)
            self.assertTrue((t / ".claude/skills/aidlc-build/SKILL.md").is_file())
            self.assertTrue((t / ".mcp.json").is_file())
            self.assertTrue((t / "CLAUDE.md").is_file())
            self.assertTrue((t / "knowledge/glossary.md").is_file())
            for absent in (".cursor", ".gitlab"):
                self.assertFalse((t / absent).exists(), absent)

    def test_cursor_only_writes_no_claude_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            quiet_install(t, provider="github", assistants=["cursor"])
            self.assertTrue((t / ".cursor/commands/aidlc-build.md").is_file())
            for absent in (".claude", ".mcp.json", "CLAUDE.md"):
                self.assertFalse((t / absent).exists(), absent)

    def test_narrowing_an_install_removes_the_rest_and_is_remembered(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            quiet_install(t, provider="gitlab")
            (t / ".gitlab/issue_templates/Bug.md").write_text("ours\n")
            quiet_install(t, provider="gitlab", assistants=["claude"], templates=False)
            self.assertFalse((t / ".cursor").exists())
            self.assertFalse((t / ".gitlab/issue_templates/Story.md").exists())
            self.assertEqual((t / ".gitlab/issue_templates/Bug.md").read_text(), "ours\n")
            quiet_install(t, provider="gitlab")  # upgrade with no flags keeps the choice
            self.assertFalse((t / ".cursor").exists())
            self.assertFalse((t / ".gitlab/issue_templates/Story.md").exists())

    def test_cli_flags(self):
        from aidlc_cli.cli import build_parser
        a = build_parser().parse_args(["install", ".", "--claude", "--gitlab", "--no-templates"])
        self.assertEqual((a.provider, a.claude, a.cursor, a.no_templates), ("gitlab", True, False, True))


def quiet_uninstall(*args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return uninstall(*args, **kwargs)


class Uninstall(unittest.TestCase):
    def test_fresh_install_leaves_nothing_behind(self):
        for host in PER_HOST:
            with self.subTest(host=host), tempfile.TemporaryDirectory() as tmp:
                t = Path(tmp)
                (t / ".git").mkdir()
                quiet_install(t, provider=host)
                quiet_uninstall(t)
                self.assertEqual(sorted(p.name for p in t.iterdir()), [".git"])

    def test_keeps_the_teams_own_work(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "AGENTS.md").write_text("# Product rules\n\nUse tabs.\n")
            (t / "CLAUDE.md").write_text("Be terse.\n")
            (t / ".mcp.json").write_text(json.dumps({"mcpServers": {"other": {"command": "x"}}}))
            (t / ".claude/skills/mine").mkdir(parents=True)
            (t / ".claude/skills/mine/SKILL.md").write_text("mine")
            quiet_install(t, provider="github")
            (t / "knowledge/glossary.md").write_text("team edits\n")
            (t / "knowledge/notes.md").write_text("new file\n")
            quiet_uninstall(t)
            self.assertEqual((t / "AGENTS.md").read_text(), "# Product rules\n\nUse tabs.\n")
            self.assertEqual((t / "CLAUDE.md").read_text(), "@AGENTS.md\n\nBe terse.\n")
            self.assertEqual(json.loads((t / ".mcp.json").read_text()), {"mcpServers": {"other": {"command": "x"}}})
            self.assertFalse((t / ".cursor").exists())
            self.assertTrue((t / ".claude/skills/mine/SKILL.md").is_file())
            self.assertFalse((t / ".claude/skills/aidlc-build").exists())
            self.assertEqual((t / "knowledge/glossary.md").read_text(), "team edits\n")
            self.assertTrue((t / "knowledge/notes.md").is_file())
            self.assertFalse((t / "knowledge/product.md").exists())
            for gone in (".aidlc", "docs", "inbox", ".github"):
                self.assertFalse((t / gone).exists(), gone)

    def test_install_without_a_manifest_removes_unchanged_templates(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            quiet_install(t, provider="gitlab")
            (t / ".aidlc/installed.json").unlink()  # installed before 0.6.1
            (t / "knowledge/glossary.md").write_text("team edits\n")
            quiet_uninstall(t)
            self.assertEqual((t / "knowledge/glossary.md").read_text(), "team edits\n")
            self.assertFalse((t / "knowledge/product.md").exists())
            self.assertFalse((t / ".gitlab").exists())
            self.assertFalse((t / ".aidlc").exists())

    def test_refuses_a_repo_without_aidlc(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(core.AidlcError):
                uninstall(Path(tmp))

    def test_one_line_uninstaller_piped_into_sh(self):
        import os
        import subprocess
        from tests.helpers import ROOT
        with tempfile.TemporaryDirectory() as tmp:
            quiet_install(Path(tmp), provider="github")
            # The fresh copy runs, not the installed one: repos from before 0.6.1 have no uninstall.
            subprocess.run(["sh", "-s"], input=(ROOT / "uninstall.sh").read_text(), cwd=tmp,
                           env={**os.environ, "AIDLC_NATIVE": "1", "AIDLC_SOURCE": str(ROOT)}, capture_output=True, text=True, check=True)
            self.assertEqual(list(Path(tmp).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
