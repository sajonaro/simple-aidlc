import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.helpers import ROOT, core
from aidlc_cli.install import install, uninstall

AIDLC = [".aidlc/AGENTS.md", ".aidlc/VERSION", ".aidlc/bin/aidlc", ".aidlc/docker/Dockerfile",
         ".aidlc/lib/aidlc_cli/cli.py", ".aidlc/lib/aidlc_cli/providers/azure.py",
         ".aidlc/docs/process.md", ".aidlc/docs/po-guide.md", ".aidlc/docs/img/po-gitlab-board.svg",
         ".aidlc/skills/aidlc-intake/SKILL.md", "docs/knowledge/glossary.md", "docs/inbox/README.md"]
HOST_TEMPLATES = {
    "github": [".github/ISSUE_TEMPLATE/1-request.yml", ".github/pull_request_template.md"],
    "gitlab": [".gitlab/issue_templates/Request.md", ".gitlab/merge_request_templates/Default.md"],
    "azure": [".azuredevops/pull_request_template.md"],
}


def core_sha(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def quiet(fn, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*args, **kwargs)


def top(t: Path) -> list[str]:
    return sorted(p.name for p in t.iterdir() if p.name != ".git")


def repo(tmp: str) -> Path:
    t = Path(tmp)
    (t / ".git").mkdir()
    return t


class Install(unittest.TestCase):
    def test_default_puts_everything_in_two_hidden_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = repo(tmp)
            quiet(install, t, provider="gitlab")
            self.assertEqual(top(t), [".aidlc", ".claude", "docs"])
            for rel in AIDLC + [".claude/skills/aidlc-build/SKILL.md"]:
                self.assertTrue((t / rel).is_file(), rel)
            self.assertEqual((t / ".claude/CLAUDE.md").read_text(), "@../.aidlc/AGENTS.md\n")
            perms = json.loads((t / ".claude/settings.local.json").read_text())["permissions"]
            self.assertEqual(perms["allow"], ["Bash(.aidlc/bin/aidlc:*)"])
            self.assertIn("Bash(.aidlc/bin/aidlc exec:*)", perms["ask"])
            self.assertFalse(list(t.rglob("__pycache__")))

    def test_only_the_projects_content_reaches_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            subprocess.run(["git", "init", "-q", tmp], check=True)
            quiet(install, t, provider="gitlab", assistants=["claude", "cursor"])
            (t / ".aidlc/config.json").write_text("{}")
            listed = subprocess.run(["git", "-C", tmp, "status", "--porcelain", "-uall"],
                                    capture_output=True, text=True, check=True).stdout.split()
            files = [f for f in listed if f != "??"]
            self.assertTrue(files)
            self.assertEqual([f for f in files if not f.startswith(("docs/knowledge/", "docs/inbox/"))], [])
            quiet(uninstall, t)
            self.assertNotIn("aidlc", (t / ".git/info/exclude").read_text())

    def test_upgrade_from_08_moves_the_teams_folders_to_docs(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = repo(tmp)
            quiet(install, t, provider="gitlab")
            (t / "docs/knowledge/glossary.md").write_text("team edits\n")
            (t / "docs/knowledge").rename(t / ".aidlc/knowledge")          # where 0.8 kept them
            (t / "docs/inbox").rename(t / ".aidlc/inbox")
            (t / "docs").rmdir()
            (t / ".aidlc/inbox/README.md").write_text("old template\n")        # untouched since install
            manifest = json.loads((t / ".aidlc/installed.json").read_text())
            manifest["team_files"] = {k.replace("docs/", ".aidlc/"): v for k, v in manifest["team_files"].items()}
            manifest["team_files"][".aidlc/inbox/README.md"] = core_sha(t / ".aidlc/inbox/README.md")
            (t / ".aidlc/installed.json").write_text(json.dumps(manifest))
            quiet(install, t, provider="gitlab")
            self.assertEqual((t / "docs/knowledge/glossary.md").read_text(), "team edits\n")
            self.assertEqual((t / "docs/inbox/README.md").read_bytes(),
                             (ROOT / "templates/common/inbox/README.md").read_bytes())
            self.assertFalse((t / ".aidlc/knowledge").exists())

    def test_upgrade_clears_earlier_ignore_files_and_shared_permissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = repo(tmp)
            (t / ".gitignore").write_text("node_modules/\n\n# aidlc:start: old\n.aidlc/*\n# aidlc:end\n")  # 0.9.1
            (t / ".aidlc").mkdir()
            (t / ".aidlc/.gitignore").write_text("*\n")                                          # 0.9.0
            (t / ".claude/skills").mkdir(parents=True)
            (t / ".claude/skills/.gitignore").write_text("aidlc-*/\n")
            shared = {"model": "x", "permissions": {"allow": ["Bash(.aidlc/bin/aidlc:*)", "Bash(make:*)"]}}
            (t / ".claude/settings.json").write_text(json.dumps(shared))                         # 0.8.1
            quiet(install, t, provider="gitlab")
            quiet(install, t, provider="gitlab")
            self.assertEqual((t / ".gitignore").read_text(), "node_modules/\n")
            self.assertFalse((t / ".aidlc/.gitignore").exists())
            self.assertFalse((t / ".claude/skills/.gitignore").exists())
            self.assertEqual(json.loads((t / ".claude/settings.json").read_text()),
                             {"model": "x", "permissions": {"allow": ["Bash(make:*)"]}})
            self.assertEqual((t / ".git/info/exclude").read_text().count("# aidlc:start"), 1)

    def test_cursor_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = repo(tmp)
            quiet(install, t, provider="github", assistants=["cursor"])
            self.assertEqual(top(t), [".aidlc", ".cursor", "docs"])
            self.assertFalse((t / ".cursor/commands/aidlc-review.md").read_text().startswith("---"))
            self.assertIn("alwaysApply: true", (t / ".cursor/rules/aidlc.mdc").read_text())

    def test_templates_are_opt_in_per_host(self):
        for host, files in HOST_TEMPLATES.items():
            with self.subTest(host=host), tempfile.TemporaryDirectory() as tmp:
                t = repo(tmp)
                quiet(install, t, provider=host, templates=True)
                for rel in files:
                    self.assertTrue((t / rel).is_file(), rel)
                for rel in [f for h, fs in HOST_TEMPLATES.items() if h != host for f in fs]:
                    self.assertFalse((t / rel).exists(), rel)

    def test_upgrade_keeps_team_files_and_remembers_choices(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = repo(tmp)
            (t / ".claude").mkdir()
            (t / ".claude/CLAUDE.md").write_text("Be terse.\n")
            quiet(install, t, provider="gitlab", templates=True)
            self.assertEqual((t / ".claude/CLAUDE.md").read_text(), "@../.aidlc/AGENTS.md\n\nBe terse.\n")
            (t / "docs/knowledge/glossary.md").write_text("team edits\n")
            (t / ".gitlab/issue_templates/Bug.md").write_text("ours\n")
            quiet(install, t, provider="gitlab", assistants=["cursor"], templates=False)
            self.assertEqual((t / "docs/knowledge/glossary.md").read_text(), "team edits\n")
            self.assertEqual((t / ".gitlab/issue_templates/Bug.md").read_text(), "ours\n")
            self.assertFalse((t / ".gitlab/issue_templates/Story.md").exists())
            self.assertEqual((t / ".claude/CLAUDE.md").read_text(), "Be terse.\n")
            self.assertFalse((t / ".claude/skills").exists())
            quiet(install, t, provider="gitlab")                      # no flags: same choice
            self.assertTrue((t / ".cursor/rules/aidlc.mdc").is_file())
            self.assertFalse((t / ".claude/skills").exists())
            self.assertFalse((t / ".gitlab/issue_templates/Story.md").exists())
            quiet(install, t, provider="gitlab", force=True)
            self.assertNotEqual((t / "docs/knowledge/glossary.md").read_text(), "team edits\n")

    def test_upgrade_drops_workflows_that_no_longer_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = repo(tmp)
            quiet(install, t, provider="github")
            for rel in (".aidlc/skills/aidlc-old/SKILL.md", ".claude/skills/aidlc-old/SKILL.md"):
                (t / rel).parent.mkdir(parents=True)
                (t / rel).write_text("old")
            quiet(install, t, provider="github")
            self.assertFalse((t / ".claude/skills/aidlc-old").exists())

    def test_upgrade_moves_an_old_root_install_into_aidlc(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = repo(tmp)
            quiet(install, t, provider="gitlab")
            legacy(t, agents_extra="# Product rules\n\nUse tabs.\n\n")
            quiet(install, t, provider="gitlab")
            self.assertEqual((t / "docs/knowledge/glossary.md").read_text(), "team edits\n")
            self.assertEqual((t / "AGENTS.md").read_text(), "# Product rules\n\nUse tabs.\n")
            self.assertEqual((t / "CLAUDE.md").read_text(), "@AGENTS.md\n\nBe terse.\n")
            self.assertEqual(json.loads((t / ".mcp.json").read_text()), {"mcpServers": {"other": {"command": "x"}}})
            self.assertEqual(top(t), [".aidlc", ".claude", ".mcp.json", "AGENTS.md", "CLAUDE.md", "docs"])
            self.assertFalse((t / ".aidlc/installed.json").read_text().count('"cursor"'))

    def test_old_install_with_nothing_of_the_teams_leaves_no_root_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = repo(tmp)
            quiet(install, t, provider="gitlab")
            legacy(t, agents_extra="", claude_extra="")
            quiet(install, t, provider="gitlab")
            self.assertEqual(top(t), [".aidlc", ".claude", "docs"])

    def test_one_line_installer_piped_into_sh(self):
        # Like `curl ... | sh`: the script arrives on stdin. Local source, no Docker.
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-q", tmp], check=True)
            env = {**os.environ, "AIDLC_SOURCE": str(ROOT), "AIDLC_NATIVE": "1"}
            subprocess.run(["sh", "-s", "--", "--ai-harness", "claude", "--source-control", "gitlab", "--templates"],
                           input=(ROOT / "install.sh").read_text(),
                           cwd=tmp, env=env, capture_output=True, text=True, check=True)
            self.assertEqual(top(Path(tmp)), [".aidlc", ".claude", ".gitlab", "docs"])

    def test_installed_launcher_runs_natively(self):
        # The Docker path is checked by hand (see README); AIDLC_NATIVE=1 skips Docker.
        with tempfile.TemporaryDirectory() as tmp:
            quiet(install, Path(tmp), provider="gitlab")
            launcher = Path(tmp) / ".aidlc/bin/aidlc"
            self.assertTrue(os.access(launcher, os.X_OK))
            out = subprocess.run(["sh", str(launcher), "--version"], env={**os.environ, "AIDLC_NATIVE": "1"},
                                 capture_output=True, text=True, check=True).stdout
            self.assertIn("aidlc", out)
            self.assertFalse(list(Path(tmp).rglob("__pycache__")))

    def test_cli_flags(self):
        from aidlc_cli.cli import build_parser
        parse = build_parser().parse_args
        a = parse(["install", ".", "--ai-harness", "claude,cursor", "--source-control", "ado", "--templates"])
        self.assertEqual((a.assistants, a.provider, a.templates), ([["claude", "cursor"]], "azure", True))
        a = parse(["install", ".", "--ai-harness", "cursor", "--ai-harness", "Claude"])
        self.assertEqual(a.assistants, [["cursor"], ["claude"]])
        a = parse(["install", ".", "--claude", "--gitlab", "--no-templates"])     # older spellings
        self.assertEqual((a.assistants, a.provider, a.templates), (["claude"], "gitlab", False))
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            parse(["install", ".", "--ai-harness", "vim"])
        a = parse(["install", "."])
        self.assertEqual((a.assistants, a.provider, a.templates), (None, None, None))
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            parse(["install", ".", "--source-control", "svn"])
        self.assertEqual(parse(["setup", "--source-control", "ado"]).provider, "azure")   # same knob as install
        self.assertEqual(parse(["setup", "--provider", "gitlab"]).provider, "gitlab")     # older spelling

    def test_launcher_reads_the_host_from_the_options(self):
        script = (ROOT / "bin/aidlc").read_text()
        fn = script[script.index("provider_arg() {"):script.index("}\n", script.index("provider_arg() {")) + 2]
        for args, want in ((["x", "--source-control", "ado"], "azure"), (["--source-control=gitlab"], "gitlab"),
                           (["--github"], "github"), (["x"], "")):
            out = subprocess.run(["sh", "-c", fn + 'provider_arg "$@"', "sh", *args],
                                 capture_output=True, text=True, check=True).stdout.strip()
            self.assertEqual(out, want, args)

def legacy(t: Path, agents_extra: str = "", claude_extra: str = "Be terse.\n") -> None:
    """Turn a fresh install into what 0.7 left: the team's folders and aidlc's files at the root."""
    a = t / ".aidlc"
    (t / "docs/knowledge/glossary.md").write_text("team edits\n")
    (t / "docs/knowledge").rename(t / "knowledge")
    (t / "docs/inbox").rename(t / "inbox")
    (a / "docs").rename(t / "docs/aidlc")
    (a / "AGENTS.md").unlink()
    (a / "installed.json").write_text(json.dumps({"assistants": ["claude", "cursor"], "templates": True}))
    for rel in (".claude/CLAUDE.md", ".claude/settings.local.json"):
        (t / rel).unlink()
    block = f"{core.AGENTS_START}\nrules\n{core.AGENTS_END}\n"
    (t / "AGENTS.md").write_text(agents_extra + block)
    (t / "CLAUDE.md").write_text("@AGENTS.md\n\n" + claude_extra if claude_extra else "@AGENTS.md\n")
    other = {"other": {"command": "x"}} if agents_extra else {}
    (t / ".mcp.json").write_text(json.dumps({"mcpServers": {**other, "aidlc": {"command": "sh"}}}))
    (t / ".cursor/commands").mkdir(parents=True)
    (t / ".cursor/commands/aidlc-build.md").write_text("x")
    (t / ".cursor/mcp.json").write_text(json.dumps({"mcpServers": {"aidlc": {"command": "sh"}}}))


class Uninstall(unittest.TestCase):
    def test_fresh_install_leaves_nothing_behind(self):
        for host in HOST_TEMPLATES:
            with self.subTest(host=host), tempfile.TemporaryDirectory() as tmp:
                t = repo(tmp)
                quiet(install, t, provider=host, assistants=["claude", "cursor"], templates=True)
                quiet(uninstall, t)
                self.assertEqual(top(t), [])

    def test_keeps_the_teams_own_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = repo(tmp)
            (t / ".claude").mkdir()
            (t / ".claude/CLAUDE.md").write_text("Be terse.\n")
            mine = {"model": "x", "permissions": {"allow": ["Bash(make:*)"]}}
            (t / ".claude/settings.json").write_text(json.dumps(mine))
            quiet(install, t, provider="github")
            quiet(install, t, provider="github")                      # rules added once
            (t / "docs/knowledge/glossary.md").write_text("team edits\n")
            (t / "docs/knowledge/notes.md").write_text("new file\n")
            quiet(uninstall, t)
            self.assertEqual((t / ".claude/CLAUDE.md").read_text(), "Be terse.\n")
            self.assertEqual(json.loads((t / ".claude/settings.json").read_text()), mine)
            self.assertFalse((t / ".claude/skills").exists())
            self.assertFalse((t / ".aidlc").exists())
            self.assertEqual(sorted(p.name for p in (t / "docs/knowledge").iterdir()), ["glossary.md", "notes.md"])

    def test_old_root_install_without_a_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = repo(tmp)
            quiet(install, t, provider="gitlab", templates=True)
            legacy(t, agents_extra="", claude_extra="")
            (t / ".aidlc/installed.json").unlink()          # installed before 0.6.1
            quiet(uninstall, t)
            self.assertEqual(top(t), ["docs"])
            self.assertEqual((t / "docs/knowledge/glossary.md").read_text(), "team edits\n")
            self.assertEqual(len(list((t / "docs").rglob("*.md"))), 1)

    def test_refuses_a_repo_without_aidlc(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(core.AidlcError):
                uninstall(Path(tmp))

    def test_one_line_uninstaller_piped_into_sh(self):
        with tempfile.TemporaryDirectory() as tmp:
            quiet(install, Path(tmp), provider="github")
            # The fresh copy runs, not the installed one: repos from before 0.6.1 have no uninstall.
            subprocess.run(["sh", "-s"], input=(ROOT / "uninstall.sh").read_text(), cwd=tmp,
                           env={**os.environ, "AIDLC_NATIVE": "1", "AIDLC_SOURCE": str(ROOT)},
                           capture_output=True, text=True, check=True)
            self.assertEqual(list(Path(tmp).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
