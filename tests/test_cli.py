"""Host-neutral command rules, against a fake provider."""

import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import FakeShell, call, cli, core, patch_run


class FakeProvider:
    name, cli = "fake", "fake"

    def __init__(self, items, login="me"):
        self.items = {i.number: i for i in items}
        self.login = login
        self.events = []
        self.prs = {}

    def me(self):
        return self.login

    def closes_ref(self, n):
        return f"Closes #{n}"

    def get(self, n, comments=False):
        return self.items[n]

    def list(self, include_closed=False):
        return [i for i in self.items.values() if include_closed or i.stage != "Done"]

    def update(self, n, **kw):
        self.events.append(("update", n, kw))

    def set_stage(self, n, stage):
        self.events.append(("stage", n, stage))

    def create(self, type_, title, body, labels):
        self.events.append(("create", type_, title, labels))
        return core.Item(77, title, labels={f"type:{type_}", *labels}, url="u")

    def pr_find(self, n):
        return [core.PullRequest(id=4, title="x", state=s) for s in self.prs.get(n, [])]

    def pr_create(self, n, title, body, branch, base):
        self.events.append(("pr", n, title, body, branch))
        return core.PullRequest(id=5, title=title, url="pr-url")


class CliCase(unittest.TestCase):
    def use(self, provider, branch="feature"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        (Path(tmp.name) / ".aidlc").mkdir()
        (Path(tmp.name) / ".aidlc/config.json").write_text(json.dumps({"provider": "github", "repo": "o/r"}))
        self.shell = patch_run(self, FakeShell()
                               .on(["git", "rev-parse", "--show-toplevel"], tmp.name + "\n")
                               .on(["git", "rev-parse", "--abbrev-ref"], branch + "\n"))
        original = cli.get_provider
        cli.get_provider = lambda cfg: provider
        self.addCleanup(setattr, cli, "get_provider", original)
        return provider


def story(n=7, stage="Todo", **kw):
    labels = kw.pop("labels", {"type:story", "area:web"})
    return core.Item(n, kw.pop("title", "Overdue list"), stage=stage, labels=labels, **kw)


class Claim(CliCase):
    def test_claims_todo_story_and_warns_on_area(self):
        p = self.use(FakeProvider([story(), story(8, "In Progress", title="Other", assignees=["ann"])]))
        code, out, _ = call("claim", "7")
        self.assertEqual(code, 0)
        self.assertIn(("update", 7, {"assign_me": True}), p.events)
        self.assertIn(("stage", 7, "In Progress"), p.events)
        self.assertIn(["git", "switch", "-c", "7-overdue-list"], self.shell.calls)
        self.assertIn("#8 [story] Other @ann", out)

    def test_refuses_with_all_reasons(self):
        p = self.use(FakeProvider([story(stage="Shaping", assignees=["bob"], labels={"type:story", "blocked"})]))
        code, _, err = call("claim", "7")
        self.assertEqual(code, 2)
        for reason in ("@bob", "Shaping", "blocked"):
            self.assertIn(reason, err)
        self.assertEqual(p.events, [])

    def test_refuses_epic(self):
        self.use(FakeProvider([story(labels={"type:epic"})]))
        self.assertEqual(call("claim", "7")[0], 2)


class Commands(CliCase):
    def test_new_defaults_stage_by_type(self):
        p = self.use(FakeProvider([]))
        call("new", "--type", "request", "--title", "Idea", "--body", "x")
        call("new", "--type", "story", "--title", "S", "--body", "x", "--label", "area:web")
        self.assertEqual([e for e in p.events if e[0] == "stage"], [("stage", 77, "Inbox"), ("stage", 77, "Shaping")])
        self.assertIn(("create", "story", "S", ["area:web"]), p.events)

    def test_pr_create_adds_link_and_moves_to_review(self):
        p = self.use(FakeProvider([story()]), branch="7-overdue-list")
        code, out, _ = call("pr", "create", "7", "--title", "Overdue list", "--body", "AC table")
        self.assertEqual(code, 0)
        pr = next(e for e in p.events if e[0] == "pr")
        self.assertTrue(pr[3].startswith("Closes #7\n"))
        self.assertEqual(pr[4], "7-overdue-list")
        self.assertIn(("stage", 7, "In Review"), p.events)

    def test_pr_create_refuses_on_main(self):
        self.use(FakeProvider([story()]), branch="main")
        self.assertEqual(call("pr", "create", "7", "--title", "x")[0], 2)

    def test_board_marks_merged_items_waiting_for_acceptance(self):
        p = FakeProvider([story(16, "In Review", title="Pin"), story(17, "In Review", title="Open MR")])
        p.prs = {16: ["merged"], 17: ["opened"]}
        self.use(p)
        out = call("board")[1]
        self.assertIn("#16 [story] Pin  ← PR #4 merged: accept, then `aidlc move 16 Done`", out)
        self.assertNotIn("Open MR  ←", out)
        rows = {r["number"]: r["merged_pr"] for r in json.loads(call("board", "--json")[1])}
        self.assertEqual(rows, {16: 4, 17: None})

    def test_board_puts_po_queue_first(self):
        self.use(FakeProvider([story(1, "Shaping", title="Refund limits", labels={"type:story", "needs-po"}),
                               story(2, "Done", title="Old"), story(3, "Todo", title="Crash")]))
        code, out, _ = call("board")
        self.assertTrue(out.startswith("WAITING FOR PO"))
        self.assertIn("#1 [story] Refund limits {needs-po}", out)
        self.assertNotIn("Old", out)


class Setup(unittest.TestCase):
    def test_missing_config_is_clear(self):
        with tempfile.TemporaryDirectory() as tmp:
            patch_run(self, FakeShell().on(["git", "rev-parse", "--show-toplevel"], tmp + "\n"))
            code, _, err = call("board")
            self.assertEqual(code, 2)
            self.assertIn("aidlc setup", err)


if __name__ == "__main__":
    unittest.main()


class Guide(unittest.TestCase):
    def test_overview_lists_workflows_topics_and_state(self):
        code, out, _ = call("guide")
        self.assertEqual(code, 0)
        for expected in ("aidlc-guide", "aidlc-adopt", "Topic `po`", "`developer`", "This repo right now"):
            self.assertIn(expected, out)

    def test_topics_print_the_docs(self):
        code, out, _ = call("guide", "po")
        self.assertEqual(code, 0)
        self.assertIn("# Product Owner guide", out)
        code, out, _ = call("guide", "workflows")
        self.assertIn("aidlc-build: from Todo to an open PR", out)
        self.assertNotIn("description:", out)


class Doctor(CliCase):
    def test_failed_login_prints_the_fix(self):
        class NoLogin(FakeProvider):
            name, cli, login_hint = "github", "gh", ".aidlc/bin/aidlc exec gh auth login"

            def check(self):
                raise core.AidlcError("not logged in")
        self.use(NoLogin([]))
        code, out, _ = call("doctor")
        self.assertEqual(code, 1)
        self.assertIn("fix   if you are not logged in yet: .aidlc/bin/aidlc exec gh auth login", out)
