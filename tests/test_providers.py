"""Each adapter builds the right host CLI calls and maps answers to the neutral model."""

import json
import unittest

from tests.helpers import FakeShell, core, patch_run
from aidlc_cli.providers import get_provider

GH_CFG = {"provider": "github", "repo": "o/r", "owner": "o", "project": 1}
GL_CFG = {"provider": "gitlab", "repo": "grp/app", "host": "gitlab.com"}
AZ_CFG = {"provider": "azure", "org": "https://dev.azure.com/acme", "project": "Shop", "repo": "web",
          "user": "me@acme.com"}


def gh_board(items):
    return (FakeShell()
            .on(["gh", "project", "view"], {"id": "PROJ"})
            .on(["gh", "project", "field-list"], {"fields": [{"id": "F", "name": "Stage", "options": [
                {"id": f"OPT-{s}", "name": s} for s in core.STAGES]}]})
            .on(["gh", "project", "item-list"], {"items": items})
            .on(["gh", "project", "item-add"], {"id": "NEW"}))


class GitHubAdapter(unittest.TestCase):
    def test_list_maps_items_and_defaults_untriaged_to_inbox(self):
        patch_run(self, gh_board([
            {"id": "I1", "content": {"number": 1, "title": "A", "type": "Issue", "repository": "o/r"},
             "stage": "Todo", "labels": ["type:story"], "assignees": ["ann"]},
            {"id": "I2", "content": {"number": 2, "title": "B", "type": "Issue", "repository": "o/r"},
             "labels": ["type:request"]},
            {"id": "I3", "content": {"number": 3, "title": "PR", "type": "PullRequest"}},
            {"id": "I4", "content": {"number": 4, "title": "Other", "type": "Issue", "repository": "x/y"}},
        ]))
        items = get_provider(GH_CFG).list()
        self.assertEqual([(i.number, i.stage, i.type, i.assignees) for i in items],
                         [(1, "Todo", "story", ["ann"]), (2, "Inbox", "request", [])])

    def test_set_stage_adds_missing_item_then_edits(self):
        shell = patch_run(self, gh_board([]))
        get_provider(GH_CFG).set_stage(9, "in review")
        edit = shell.ran("gh", "project", "item-edit")[0]
        self.assertIn("NEW", edit)
        self.assertIn("OPT-In Review", edit)

    def test_create_reads_number_from_url(self):
        shell = patch_run(self, FakeShell().on(["gh", "issue", "create"], "https://github.com/o/r/issues/42\n"))
        item = get_provider(GH_CFG).create("story", "T", "B", ["area:web"])
        self.assertEqual(item.number, 42)
        self.assertTrue(shell.ran("gh", "label", "create", "area:web"))
        self.assertIn("type:story,area:web", shell.ran("gh", "issue", "create")[0])


class GitHubSetup(unittest.TestCase):
    def shell(self, projects):
        return (FakeShell()
                .on(["gh", "project", "list"], {"projects": projects})
                .on(["gh", "project", "create"], {"number": 9})
                .on(["gh", "project", "field-list"], {"fields": [{"name": "Stage"}]}))

    def test_reuses_the_teams_project(self):
        shell = patch_run(self, self.shell([{"number": 4, "title": "r delivery"}]))
        p = get_provider({"provider": "github", "repo": "o/r", "owner": "o"})
        p.setup(type("A", (), {})())
        self.assertEqual(p.cfg["project"], 4)
        self.assertFalse(shell.ran("gh", "project", "create"))

    def test_creates_one_when_there_is_none(self):
        shell = patch_run(self, self.shell([{"number": 2, "title": "other"}]))
        p = get_provider({"provider": "github", "repo": "o/r", "owner": "o"})
        p.setup(type("A", (), {})())
        self.assertEqual(p.cfg["project"], 9)
        self.assertTrue(shell.ran("gh", "project", "create"))


class GitLabAdapter(unittest.TestCase):
    def test_get_splits_stage_from_labels(self):
        patch_run(self, FakeShell().on(["glab", "api", "projects/grp%2Fapp/issues/5"], {
            "iid": 5, "title": "T", "description": "D", "state": "opened",
            "labels": ["type:story", "area:web", "stage::Todo"], "assignees": [{"username": "ann", "id": 7}],
            "web_url": "u"}))
        item = get_provider(GL_CFG).get(5)
        self.assertEqual((item.stage, item.type, item.areas, item.assignees), ("Todo", "story", {"area:web"}, ["ann"]))

    def test_set_stage_uses_scoped_label(self):
        shell = patch_run(self, FakeShell())
        get_provider(GL_CFG).set_stage(5, "in-progress")
        call = shell.calls[0]
        self.assertEqual(call[:3], ["glab", "api", "projects/grp%2Fapp/issues/5"])
        self.assertIn("PUT", call)
        self.assertIn("add_labels=stage::In Progress", call)
        # GitLab Free keeps old scoped labels, so the others go in the same request
        self.assertIn("remove_labels=stage::Inbox,stage::Shaping,stage::Todo,stage::In Review,stage::Done", call)
        self.assertIn("state_event=reopen", call)

    def test_move_to_done_closes_the_issue(self):
        shell = patch_run(self, FakeShell())
        get_provider(GL_CFG).set_stage(5, "done")
        self.assertIn("state_event=close", shell.calls[0])

    def test_assign_me_keeps_existing_assignees(self):
        shell = patch_run(self, FakeShell()
                          .on(["glab", "api", "user"], {"id": 3, "username": "me"})
                          .on(["glab", "api", "projects/grp%2Fapp/issues/5", "--hostname", "gitlab.com", "-X", "GET"],
                              {"assignees": [{"id": 7}]}))
        get_provider(GL_CFG).update(5, assign_me=True)
        put = [c for c in shell.calls if "PUT" in c][0]
        self.assertIn("assignee_ids=3,7", put)

    def test_pr_find_matches_exact_reference(self):
        shell = patch_run(self, FakeShell().on(["glab", "api"], [
            {"iid": 1, "title": "a", "description": "Closes #5\n", "source_branch": "5-x", "target_branch": "main"},
            {"iid": 2, "title": "b", "description": "Closes #55\n"}]))
        self.assertEqual([p.id for p in get_provider(GL_CFG).pr_find(5)], [1])
        self.assertTrue(shell.calls[0][2].startswith("projects/grp%2Fapp/merge_requests?state=all"))


class GitLabClosed(unittest.TestCase):
    """A merged MR closes its issue but leaves the stage label: closed means Done."""

    def issue(self, state, labels):
        return {"iid": 1, "title": "T", "state": state, "labels": labels}

    def test_closed_issue_is_done_and_its_label_is_fixed(self):
        shell = patch_run(self, FakeShell().on(
            ["glab", "api", "projects/grp%2Fapp/issues/1", "--hostname", "gitlab.com", "-X", "GET"],
            self.issue("closed", ["type:task", "stage::In Review"])))
        self.assertEqual(get_provider(GL_CFG).get(1).stage, "Done")
        put = [c for c in shell.calls if "PUT" in c][0]
        self.assertIn("add_labels=stage::Done", put)
        self.assertIn("remove_labels=stage::Inbox,stage::Shaping,stage::Todo,stage::In Progress,stage::In Review", put)

    def test_closed_done_issue_needs_no_write(self):
        shell = patch_run(self, FakeShell().on(["glab", "api"], self.issue("closed", ["stage::Done"])))
        self.assertEqual(get_provider(GL_CFG).get(1).stage, "Done")
        self.assertFalse([c for c in shell.calls if "PUT" in c])

    def test_open_issue_keeps_its_stage(self):
        shell = patch_run(self, FakeShell().on(["glab", "api"], self.issue("opened", ["stage::In Review"])))
        self.assertEqual(get_provider(GL_CFG).get(1).stage, "In Review")
        self.assertFalse([c for c in shell.calls if "PUT" in c])

    def test_closing_sets_done(self):
        shell = patch_run(self, FakeShell())
        get_provider(GL_CFG).update(1, close=True)
        put = shell.calls[0]
        self.assertIn("state_event=close", put)
        self.assertIn("add_labels=stage::Done", put)


class GitLabErrors(unittest.TestCase):
    """Some glab versions print a 4xx error body and still exit 0: it must not pass as data."""

    UNAUTHORIZED = {"message": "401 Unauthorized"}

    def test_error_body_raises(self):
        patch_run(self, FakeShell().on(["glab", "api", "user"], self.UNAUTHORIZED))
        with self.assertRaisesRegex(core.AidlcError, "401 Unauthorized"):
            get_provider(GL_CFG).me()

    def test_pages_rejects_a_non_list(self):
        patch_run(self, FakeShell().on(["glab", "api"], {"id": 1, "oops": True}))
        with self.assertRaisesRegex(core.AidlcError, "expected a list"):
            get_provider(GL_CFG).list()

    def test_setup_tolerates_existing_labels(self):
        labels = [{"name": n, "id": i} for i, n in enumerate(
            [*core.LABELS, *(f"stage::{s}" for s in core.STAGES)])]
        def reply(cmd):
            url, method = cmd[2], cmd[cmd.index("-X") + 1]
            if url.endswith("/labels") and method == "POST":
                return {"message": "Label already exists"}
            if "/labels?" in url:
                return labels
            if url.endswith("/boards") and method == "GET":
                return [{"id": 3, "name": "aidlc", "lists": []}]
            return {"id": 1}
        shell = patch_run(self, FakeShell().on(["glab", "api"], reply))
        p = get_provider(dict(GL_CFG))
        manual = self.setup_in(p, form=False)
        self.assertEqual(p.cfg["board"], 3)
        self.assertEqual(len([c for c in shell.calls if "/lists" in c[2]]), len(core.STAGES) - 1)
        self.assertIn("No Request form", manual[0])
        self.assertIn("Request form labels", self.setup_in(get_provider(dict(GL_CFG)), form=True)[0])

    def setup_in(self, provider, form):
        import tempfile
        from pathlib import Path
        tmp = Path(tempfile.mkdtemp())
        if form:
            (tmp / ".gitlab/issue_templates").mkdir(parents=True)
            (tmp / ".gitlab/issue_templates/Request.md").write_text("x")
        original = core.repo_root
        core.repo_root = lambda: tmp
        try:
            return provider.setup(type("A", (), {})())
        finally:
            core.repo_root = original

    def test_setup_stops_before_any_change_when_not_logged_in(self):
        import tempfile
        from pathlib import Path
        from tests.helpers import call
        tmp = Path(tempfile.mkdtemp())
        original = core.repo_root
        core.repo_root = lambda: tmp
        self.addCleanup(setattr, core, "repo_root", original)
        shell = patch_run(self, FakeShell().on(["glab", "api", "user"], self.UNAUTHORIZED))
        code, out, err = call("setup", "--source-control", "gitlab", "--repo", "grp/app")
        self.assertNotEqual(code, 0)
        self.assertIn("glab auth login", out + err)
        self.assertFalse([c for c in shell.calls if "POST" in c])
        self.assertFalse((tmp / core.CONFIG_PATH).exists())


class AzureAdapter(unittest.TestCase):
    def wi(self, tags="aidlc; type:x; area:web; stage:Shaping", wit="User Story", state="New"):
        return {"id": 8, "fields": {"System.Title": "T", "System.State": state, "System.Tags": tags,
                                    "System.WorkItemType": wit, "System.Description": "<p>Hello</p>",
                                    "System.AssignedTo": {"uniqueName": "ann@acme.com"}}}

    def test_item_mapping(self):
        patch_run(self, FakeShell().on(["az", "boards", "work-item", "show"], self.wi(tags="aidlc; area:web; stage:Todo")))
        item = get_provider(AZ_CFG).get(8)
        self.assertEqual((item.type, item.stage, item.areas, item.body, item.assignees),
                         ("story", "Todo", {"area:web"}, "Hello", ["ann@acme.com"]))

    def test_set_stage_rewrites_stage_tag_and_maps_state(self):
        shell = patch_run(self, FakeShell().on(["az", "boards", "work-item", "show"], self.wi()))
        get_provider(AZ_CFG).set_stage(8, "In Progress")
        upd = shell.ran("az", "boards", "work-item", "update")[0]
        tags = next(a for a in upd if a.startswith("System.Tags="))
        self.assertEqual(tags, "System.Tags=aidlc; type:x; area:web; stage:In Progress")
        self.assertEqual(upd[upd.index("--state") + 1], "Active")

    def test_task_in_review_stays_active(self):
        shell = patch_run(self, FakeShell().on(["az", "boards", "work-item", "show"],
                                               self.wi(wit="Task", state="Active")))
        get_provider(AZ_CFG).set_stage(8, "In Review")
        self.assertNotIn("--state", shell.ran("az", "boards", "work-item", "update")[0])

    def test_create_uses_type_map_tags_and_html(self):
        shell = patch_run(self, FakeShell().on(["az", "boards", "work-item", "create"], self.wi()))
        get_provider(AZ_CFG).create("story", "T", "- **AC1** x", ["area:web", "ai-draft"])
        cmd = shell.ran("az", "boards", "work-item", "create")[0]
        self.assertEqual(cmd[cmd.index("--type") + 1], "User Story")
        self.assertIn("System.Tags=aidlc; area:web; ai-draft", cmd)
        self.assertIn("<li><b>AC1</b> x</li>", cmd[cmd.index("--description") + 1])

    def test_list_only_aidlc_items(self):
        shell = patch_run(self, FakeShell().on(["az", "boards", "query"], [self.wi()]))
        items = get_provider(AZ_CFG).list()
        wiql = shell.calls[0][shell.calls[0].index("--wiql") + 1]
        self.assertIn("CONTAINS 'aidlc'", wiql)
        self.assertIn("NOT [System.Tags] CONTAINS 'stage:Done'", wiql)
        self.assertEqual(items[0].stage, "Shaping")

    def test_pr_comment_posts_a_thread(self):
        shell = patch_run(self, FakeShell())
        get_provider(AZ_CFG).pr_comment(3, "looks good")
        cmd = shell.calls[0]
        self.assertIn("pullRequestThreads", cmd)
        self.assertIn("POST", cmd)


if __name__ == "__main__":
    unittest.main()


class Untracked(unittest.TestCase):
    """`list --untracked`: the host's open items that are not on the board yet."""

    def test_github_subtracts_board_items_from_open_issues(self):
        shell = gh_board([{"id": "I1", "content": {"number": 1, "title": "A", "type": "Issue", "repository": "o/r"}}])
        shell.on(["gh", "issue", "list"], [{"number": 1, "title": "A"}, {"number": 2, "title": "Old bug",
                                           "labels": [{"name": "bug"}], "assignees": [{"login": "ann"}]}])
        patch_run(self, shell)
        items = get_provider(GH_CFG).untracked()
        self.assertEqual([(i.number, i.title, i.labels, i.assignees) for i in items],
                         [(2, "Old bug", {"bug"}, ["ann"])])

    def test_gitlab_returns_issues_without_a_stage_label(self):
        patch_run(self, FakeShell().on(["glab", "api"], [
            {"iid": 1, "title": "On board", "state": "opened", "labels": ["stage::Todo"]},
            {"iid": 2, "title": "Legacy", "state": "opened", "labels": ["bug"]}]))
        self.assertEqual([i.number for i in get_provider(GL_CFG).untracked()], [2])

    def test_azure_queries_open_items_without_the_aidlc_tag(self):
        shell = patch_run(self, FakeShell().on(["az", "boards", "query"], [
            {"id": 3, "fields": {"System.Title": "Legacy", "System.State": "Active", "System.Tags": "",
                                 "System.WorkItemType": "Bug"}}]))
        items = get_provider(AZ_CFG).untracked()
        self.assertEqual([(i.number, i.type) for i in items], [(3, "bug")])
        wiql = shell.ran("az", "boards", "query")[0]
        wiql = wiql[wiql.index("--wiql") + 1]
        self.assertIn("NOT [System.Tags] CONTAINS 'aidlc'", wiql)
        self.assertIn("'User Story'", wiql)
