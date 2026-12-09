"""Shared test plumbing: import the package from lib/ and stub the shell."""

import contextlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "lib"))

from aidlc_cli import cli, core  # noqa: E402


class FakeShell:
    """Records every command; answers from a list of (prefix, response) rules."""

    def __init__(self, rules=None):
        self.rules = list(rules or [])
        self.calls = []

    def on(self, prefix, response):
        self.rules.append((prefix, response))
        return self

    def __call__(self, cmd, cwd=None):
        self.calls.append(cmd)
        for prefix, response in self.rules:
            if cmd[:len(prefix)] == prefix:
                value = response(cmd) if callable(response) else response
                return value if isinstance(value, str) else json.dumps(value)
        return ""

    def ran(self, *prefix):
        return [c for c in self.calls if c[:len(prefix)] == list(prefix)]


def patch_run(testcase, shell):
    original = core.run
    core.run = shell
    testcase.addCleanup(setattr, core, "run", original)
    return shell


def call(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(list(argv))
    return code, out.getvalue(), err.getvalue()
