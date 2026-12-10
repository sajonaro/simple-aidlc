"""Provider adapters. Each one maps the neutral Item/PullRequest model onto a host."""

from __future__ import annotations

from ..core import AidlcError


class Provider:
    """The contract every host adapter implements."""

    name = "base"
    cli = ""                         # the host CLI the adapter shells out to
    login_hint = ""                  # the command that fixes a missing login, shown by `doctor`

    def __init__(self, cfg: dict):
        self.cfg = cfg

    # identity
    def me(self) -> str: raise NotImplementedError
    def closes_ref(self, number: int) -> str: raise NotImplementedError

    # backlog
    def get(self, number: int, comments: bool = False): raise NotImplementedError
    def list(self, include_closed: bool = False): raise NotImplementedError
    def untracked(self):
        """Open items on the host that are not on the aidlc board yet (an existing backlog)."""
        raise NotImplementedError
    def create(self, type_: str, title: str, body: str, labels: list[str]): raise NotImplementedError
    def update(self, number: int, *, title: str | None = None, body: str | None = None,
               add_labels: tuple = (), remove_labels: tuple = (), assign_me: bool = False,
               close: bool = False) -> None: raise NotImplementedError
    def comment(self, number: int, body: str) -> None: raise NotImplementedError
    def set_stage(self, number: int, stage: str) -> None: raise NotImplementedError

    # pull / merge requests
    def pr_create(self, number: int, title: str, body: str, branch: str, base: str | None): raise NotImplementedError
    def pr_find(self, number: int): raise NotImplementedError
    def pr_view(self, pr_id: int, comments: bool = False): raise NotImplementedError
    def pr_comment(self, pr_id: int, body: str) -> None: raise NotImplementedError

    # one-time
    def setup(self, args) -> list[str]:
        """Create labels/board/fields. Returns manual steps left for a human."""
        raise NotImplementedError

    def check(self) -> None:
        """Raise AidlcError if the host is not reachable with current login."""
        raise NotImplementedError

    def check_login(self) -> None:
        """Raise AidlcError if the host CLI is not logged in. Needs no board, so setup runs it first."""
        self.check()


def get_provider(cfg: dict) -> Provider:
    name = cfg.get("provider")
    if name == "github":
        from .github import GitHub
        return GitHub(cfg)
    if name == "gitlab":
        from .gitlab import GitLab
        return GitLab(cfg)
    if name == "azure":
        from .azure import AzureDevOps
        return AzureDevOps(cfg)
    raise AidlcError(f"unknown provider '{name}'. Use github, gitlab or azure.")
