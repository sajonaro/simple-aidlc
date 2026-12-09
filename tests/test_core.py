import unittest

from tests.helpers import core


class Helpers(unittest.TestCase):
    def test_normalize_stage(self):
        self.assertEqual(core.normalize_stage("in-progress"), "In Progress")
        self.assertEqual(core.normalize_stage("READY"), "Ready")
        with self.assertRaises(core.AidlcError):
            core.normalize_stage("doing")

    def test_normalize_type(self):
        self.assertEqual(core.normalize_type("type:Story"), "story")
        with self.assertRaises(core.AidlcError):
            core.normalize_type("feature")

    def test_branch_name(self):
        self.assertEqual(core.branch_name(12, "Owners see overdue invoices!"), "12-owners-see-overdue-invoices")
        self.assertEqual(core.branch_name(3, "???"), "3-work")

    def test_upsert_block(self):
        once = core.upsert_block("# Mine\n\nkeep me\n", "v1")
        twice = core.upsert_block(once, "v2")
        self.assertTrue(twice.startswith("# Mine\n\nkeep me\n\n"))
        self.assertNotIn("v1", twice)
        self.assertEqual(twice.count(core.AGENTS_START), 1)

    def test_strip_frontmatter(self):
        self.assertEqual(core.strip_frontmatter("---\nname: a\n---\n\n# Body\n"), "# Body\n")

    def test_markdown_html_round_trip(self):
        md = "## AC\n- **AC1** Given `x` <y>\n- [ ] Q1\n\ntext"
        html = core.md_to_html(md)
        self.assertIn("<h2>AC</h2>", html)
        self.assertIn("<li><b>AC1</b> Given <code>x</code> &lt;y&gt;</li>", html)
        self.assertIn("☐ Q1", html)
        self.assertIn("- AC1 Given x <y>", core.html_to_text(html))

    def test_parse_remote(self):
        cases = {
            "https://github.com/me/app.git": {"provider": "github", "repo": "me/app"},
            "git@github.com:me/app.git": {"provider": "github", "repo": "me/app"},
            "https://gitlab.com/grp/sub/app.git": {"provider": "gitlab", "repo": "grp/sub/app"},
            "git@gitlab.acme.io:grp/app.git": {"provider": "gitlab", "host": "gitlab.acme.io"},
            "https://me@dev.azure.com/acme/Shop/_git/web": {
                "provider": "azure", "org": "https://dev.azure.com/acme", "project": "Shop", "repo": "web"},
            "git@ssh.dev.azure.com:v3/acme/Shop/web": {
                "provider": "azure", "org": "https://dev.azure.com/acme", "project": "Shop", "repo": "web"},
            "https://acme.visualstudio.com/Shop/_git/web": {
                "provider": "azure", "org": "https://acme.visualstudio.com", "project": "Shop"},
        }
        for url, expected in cases.items():
            got = core.parse_remote(url)
            for key, value in expected.items():
                self.assertEqual(got.get(key), value, f"{url}: {key}")

    def test_overlapping(self):
        items = [core.Item(1, "a", stage="In Progress", labels={"area:web"}),
                 core.Item(2, "b", stage="Ready", labels={"area:web"}),
                 core.Item(3, "c", stage="In Review", labels={"area:api"}),
                 core.Item(4, "d", stage="In Progress", labels={"area:web"})]
        self.assertEqual([i.number for i in core.overlapping(items, 4, {"area:web"})], [1])


if __name__ == "__main__":
    unittest.main()
