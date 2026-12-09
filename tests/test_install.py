import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from tests.helpers import core
from aidlc_cli.install import install

COMMON = [".aidlc/PROCESS.md", ".aidlc/bin/aidlc", ".aidlc/lib/aidlc_cli/cli.py",
          ".aidlc/lib/aidlc_cli/providers/azure.py", ".aidlc/VERSION",
          ".aidlc/skills/aidlc-intake/SKILL.md", ".claude/skills/aidlc-build/SKILL.md",
          ".cursor/commands/aidlc-review.md", "knowledge/glossary.md", "inbox/README.md", "CLAUDE.md"]
PER_HOST = {
    "github": [".github/ISSUE_TEMPLATE/1-request.yml", ".github/pull_request_template.md"],
    "gitlab": [".gitlab/issue_templates/Request.md", ".gitlab/merge_request_templates/Default.md"],
    "azure": [".azuredevops/pull_request_template.md", ".azuredevops/AIDLC-PO-GUIDE.md"],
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

    def test_installed_cli_runs(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            quiet_install(Path(tmp), provider="gitlab")
            out = subprocess.run([sys.executable, str(Path(tmp) / ".aidlc/bin/aidlc"), "--version"],
                                 capture_output=True, text=True, check=True).stdout
            self.assertIn("aidlc", out)


if __name__ == "__main__":
    unittest.main()
