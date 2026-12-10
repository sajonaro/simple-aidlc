# aidlc

A small delivery process for teams that build with AI assistants. Everyone
works as **one project**: one board on GitHub, GitLab or Azure DevOps, one
`docs/knowledge/` folder as the product's memory, and the Product Owner takes part
from the browser alone.

![How work moves: the PO and the team hand work across six board stages, with Definition of Ready and Definition of Done as gates](docs/img/aidlc-flow.svg)

## Start

You need Docker. In the root of your repo:

```bash
curl -fsSLO https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/install.sh
sh install.sh
```

Two knobs, both optional:

| Knob | Values | Default |
|---|---|---|
| `--ai-harness` | `claude`, `cursor`, `claude,cursor` | `claude` |
| `--source-control` | `github`, `gitlab`, `ado` (Azure DevOps) | read from your git remote |

For example `sh install.sh --ai-harness cursor --source-control github`. More
examples: `sh install.sh --help` or [setup.md](docs/setup.md#1-install).

What you get: the product's memory in `docs/knowledge/` and `docs/inbox/` (commit
these), and aidlc's tooling in `.aidlc/` and `.claude/`, which never enter git.
Then open the repo in your AI assistant and say **"teach me aidlc"**.

**Joining a team that uses aidlc?** Its tooling isn't in git, so run the same
two lines (with your own `--ai-harness`), then `.aidlc/bin/aidlc setup` to
connect to the team's board. The Product Owner installs nothing.

## Read

| | |
|---|---|
| [setup.md](docs/setup.md) | add aidlc to a project, the knobs, upgrade, uninstall |
| [po-guide.md](docs/po-guide.md) | for the Product Owner |
| [developer-guide.md](docs/developer-guide.md) | for developers and reviewers |
| [process.md](docs/process.md) | the rules everyone shares |
| [reference.md](docs/reference.md) | commands, settings, files |

In a product repo these are in `.aidlc/docs/`. Working on aidlc itself? See
[AGENTS.md](AGENTS.md).
