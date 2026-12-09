"""The MCP server: tools generated from the CLI parser, calls run the CLI."""

import io
import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import cli
from tests.test_cli import CliCase, FakeProvider, story
from aidlc_cli import mcp
from aidlc_cli.install import _register_mcp


def tool_index():
    return mcp.tools(cli.build_parser())


class Tools(unittest.TestCase):
    def test_every_command_but_admin_ones_is_a_tool(self):
        tools, _ = tool_index()
        names = {t["name"] for t in tools}
        for expected in ("aidlc_board", "aidlc_claim", "aidlc_move", "aidlc_pr_create", "aidlc_pr_diff"):
            self.assertIn(expected, names)
        for skipped in ("aidlc_install", "aidlc_setup", "aidlc_mcp"):
            self.assertNotIn(skipped, names)

    def test_schema_follows_the_parser(self):
        tools, _ = tool_index()
        by = {t["name"]: t for t in tools}
        move = by["aidlc_move"]["inputSchema"]
        self.assertEqual(move["required"], ["number", "stage"])
        self.assertEqual(move["properties"]["number"]["type"], "integer")
        new = by["aidlc_new"]["inputSchema"]["properties"]
        self.assertEqual(new["label"]["type"], "array")
        self.assertIn("body", new)
        self.assertNotIn("body_file", new)  # would read the server's own stdin
        self.assertEqual(by["aidlc_board"]["annotations"], {"readOnlyHint": True})
        self.assertNotIn("annotations", by["aidlc_claim"])

    def test_arguments_become_argv(self):
        _, index = tool_index()
        path, sub = index["aidlc_new"]
        argv = mcp.argv_for(path, sub, {"type": "story", "title": "X", "label": ["area:web", "ai-draft"]})
        self.assertEqual(argv, ["new", "--type", "story", "--title", "X",
                                "--label", "area:web", "--label", "ai-draft"])
        path, sub = index["aidlc_pr_create"]
        self.assertEqual(mcp.argv_for(path, sub, {"number": 7, "title": "T"}),
                         ["pr", "create", "--title", "T", "--", "7"])
        with self.assertRaises(ValueError):
            mcp.argv_for(path, sub, {"number": 7, "nope": 1})


class Calls(CliCase):
    def test_tool_call_runs_the_cli(self):
        p = self.use(FakeProvider([story()]))
        _, index = tool_index()
        result = mcp.call_tool(cli.main, index, "aidlc_move", {"number": 7, "stage": "In Review"})
        self.assertFalse(result["isError"], result)
        self.assertIn(("stage", 7, "In Review"), p.events)

    def test_cli_errors_come_back_as_tool_errors(self):
        self.use(FakeProvider([story(stage="Shaping")]))
        _, index = tool_index()
        result = mcp.call_tool(cli.main, index, "aidlc_claim", {"number": 7})
        self.assertTrue(result["isError"])
        self.assertIn("not 'Todo'", result["content"][0]["text"])

    def test_bad_arguments_do_not_kill_the_server(self):
        _, index = tool_index()
        result = mcp.call_tool(cli.main, index, "aidlc_move", {"number": 7, "stage": "Nowhere"})
        self.assertTrue(result["isError"])


class Protocol(unittest.TestCase):
    def converse(self, *messages):
        stdin = io.StringIO("".join(json.dumps(m) + "\n" for m in messages))
        stdout = io.StringIO()
        mcp.serve(cli.build_parser(), cli.main, stdin, stdout)
        return [json.loads(line) for line in stdout.getvalue().splitlines()]

    def test_handshake_list_and_unknown_method(self):
        replies = self.converse(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "nope"},
        )
        self.assertEqual([r["id"] for r in replies], [1, 2, 3])  # the notification gets no reply
        self.assertEqual(replies[0]["result"]["serverInfo"]["name"], "aidlc")
        self.assertIn("tools", replies[0]["result"]["capabilities"])
        self.assertTrue(any(t["name"] == "aidlc_claim" for t in replies[1]["result"]["tools"]))
        self.assertEqual(replies[2]["error"]["code"], -32601)


class Register(unittest.TestCase):
    def test_keeps_other_servers_and_refreshes_ours(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".mcp.json"
            path.write_text(json.dumps({"mcpServers": {"other": {"command": "x"}, "aidlc": {"command": "old"}}}))
            _register_mcp(path, {"command": "python3", "args": ["a"]})
            servers = json.loads(path.read_text())["mcpServers"]
            self.assertEqual(servers["other"], {"command": "x"})
            self.assertEqual(servers["aidlc"], {"command": "python3", "args": ["a"]})


if __name__ == "__main__":
    unittest.main()


class Guide(unittest.TestCase):
    def test_guide_is_a_read_only_tool(self):
        tools, _ = tool_index()
        guide = next(t for t in tools if t["name"] == "aidlc_guide")
        self.assertEqual(guide["annotations"], {"readOnlyHint": True})
        self.assertIn("developer", guide["inputSchema"]["properties"]["topic"]["enum"])

    def test_teach_prompt(self):
        replies = Protocol.converse(self,
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "prompts/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "prompts/get", "params": {"name": "teach", "arguments": {"role": "po"}}},
            {"jsonrpc": "2.0", "id": 4, "method": "prompts/get", "params": {"name": "nope"}})
        self.assertIn("prompts", replies[0]["result"]["capabilities"])
        self.assertEqual([p["name"] for p in replies[1]["result"]["prompts"]], ["teach"])
        text = replies[2]["result"]["messages"][0]["content"]["text"]
        self.assertIn("aidlc_guide", text)
        self.assertIn("My role: po", text)
        self.assertEqual(replies[3]["error"]["code"], -32602)
        self.assertIn("aidlc_guide", replies[0]["result"]["instructions"])
