"""The GitHub access token: the deployment's own component
(GR #1586).

The chain's live GitHub reads ride the ``gh`` CLI's standing
authentication on the host that runs them. Until this component
stood named, that credential was invisible in the product: no
registry carried it, no setup step named it, and a read that
failed on it surfaced as a raw subprocess error — a silent
degradation of exactly the legs that route through it. This
module is the component's boundary and its record.

**Placement.** The token is the deployment's, held on the
server host — the journal's host — in that host's own
credential keeping (the ``gh`` CLI's auth store, provisioned
by the deployment's owner). It is never carried in a repo, a
chat, a seat's environment, or a file this package writes,
and nothing in the package reads its value: the component
names the access, classifies its standing, and routes reads
through it. The value itself is never printed, logged, or
returned by any surface here.

**Scope.** The deployment's watched repos: reads of issues,
pull requests, comments, labels and checks, and the board
writes the chain's own acts perform (the claims' board half,
the reconciler's applies) ride this one access. Nothing else
reads through it — the staffing derivation reads the typed
store at zero GitHub calls, and the webhook intake is GitHub
calling in, authenticated by the webhook secret, which is a
different credential with its own record in the setup steps.

**What reads through it.** The live sources (the adapter's
poll fallback; the reconciler's, the census's and live
resolution's board reads), the merge trigger's live PR
resolution, the privacy derivation's repo reads, and the
setup route's own verification — the near-zero standard's
two named exceptions, initial agent setup and catch-up after
shutdowns, run through the host's standing access rather
than a credential a seat carries.

**Lifecycle.** Provisioning is the owner's act on the host
(``gh auth login``, or the host's own credential
provisioning), verified by this component's standing read.
Rotation replaces the credential on the host and re-runs
the standing read; no consumer changes, because no consumer
holds a copy. Revocation removes it on the host, and the
legs that route through it announce the absent state at
their next read.

**Over a partial store.** The typed tables this component
stands beside are a partial picture of the board (GR #1643:
rows for a fraction of the open set, no body column, no
joins), and nothing here derives from them. The registry row
names the component as a deployment fact; the standing read
verifies the access against GitHub itself, never against
the store's picture of the board — so the component's
record and its classification stand correct at any store
coverage, and claim nothing about what the store cannot
see.

**Failure face.** A token absent, rejected, or unable to
read a watched repo is a named state, announced by the
machinery that needs it: a read through :func:`run_gh` that
fails on the access raises :class:`GitHubAccessRefused`
naming the component and the state in plain words, and the
standing read (``gameright signal gh-access``) classifies
the host's access on demand — ``standing``, ``absent``,
``rejected``, or ``cannot-read`` naming the repo. A failure
that is not the access's (a rate limit, a missing record)
passes through in the caller's own form, unchanged.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from typing import Callable

#: The component's registry name (typedstore's seed carries
#: it beside the store and the serve).
COMPONENT = "github-access-token"

#: The low-level runner: one argv, answered with (exit code,
#: stdout, stderr). Injectable so the classification is
#: testable without a host or a network.
RawRunner = Callable[[list[str]], "tuple[int, str, str]"]


def _subprocess_raw(argv: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(argv, capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


class GitHubAccessRefused(Exception):
    """The GitHub access token does not stand for the read
    attempted: the state (absent, or rejected) stands in the
    message in plain words, so the leg that needed the access
    announces the component's failure face instead of
    degrading silently on a raw subprocess error."""


_ABSENT_MARKERS = (
    "not logged into any github hosts",
    "gh auth login",
    "no oauth token",
)

_REJECTED_MARKERS = (
    "bad credentials",
    "http 401",
    "authentication required",
    "invalid authentication",
)


def _failure_state(text: str) -> str | None:
    """Classify a gh failure's output as the access's state,
    or None when the failure is not the access's to name."""
    low = (text or "").lower()
    if any(marker in low for marker in _ABSENT_MARKERS):
        return "absent"
    if any(marker in low for marker in _REJECTED_MARKERS):
        return "rejected"
    return None


def _gist(text: str) -> str:
    """The first non-empty line of a gh answer, trimmed —
    the answer's own words, carried into the refusal."""
    for line in (text or "").splitlines():
        if line.strip():
            return line.strip()[:200]
    return ""


def _refusal(state: str, gist: str) -> GitHubAccessRefused:
    if state == "absent":
        line = ("the GitHub access token (component "
                "github-access-token) is absent on this host: "
                "no GitHub authentication stands here for the "
                "chain's live reads")
    else:
        line = ("the GitHub access token (component "
                "github-access-token) stands rejected on this "
                "host: GitHub refuses the authentication the "
                "chain's live reads ride")
    if gist:
        line = f"{line} — gh answered: {gist}"
    return GitHubAccessRefused(line)


def run_gh(argv: list[str], *, raw: RawRunner = _subprocess_raw) -> str:
    """One ``gh`` call through the component: the standing
    form every live reader in the package shares. Returns the
    call's stdout. A failure on the access raises
    :class:`GitHubAccessRefused`; any other failure raises
    the ``CalledProcessError`` the callers already read."""
    try:
        rc, out, err = raw(list(argv))
    except FileNotFoundError:
        raise GitHubAccessRefused(
            "the GitHub access token (component "
            "github-access-token) is absent on this host: "
            "no gh stands here for the chain's live reads"
        ) from None
    if rc == 0:
        return out
    state = _failure_state(f"{err}\n{out}")
    if state is not None:
        raise _refusal(state, _gist(err) or _gist(out))
    raise subprocess.CalledProcessError(rc, list(argv), output=out, stderr=err)


@dataclass
class Standing:
    """The component's standing, classified: the state word,
    the account the access stands as (a login name — never
    the token), the watched repos the read verified, and the
    report's lines in plain words."""

    state: str
    account: str = ""
    repos_read: list[str] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.state == "standing"


_ACCOUNT_RE = re.compile(r"Logged in to github\.com account (\S+)")


def standing(repos: tuple[str, ...] | list[str] = (), *,
             raw: RawRunner = _subprocess_raw) -> Standing:
    """The standing read: classify the host's GitHub access
    without ever reading the token's value. The probe is
    ``gh auth status`` (which names accounts, never tokens)
    plus, for each watched repo named, one bounded repo read
    — the scope check, since an access that cannot read a
    watched repo does not stand for this deployment."""
    try:
        rc, out, err = raw(["gh", "auth", "status"])
    except FileNotFoundError:
        return Standing(
            state="absent",
            lines=["github-access-token: absent — no gh stands "
                   "on this host, so no GitHub authentication "
                   "stands here for the chain's live reads. "
                   "Provisioning is the deployment owner's act "
                   "on the server host (gh auth login)."],
        )
    if rc != 0:
        gist = _gist(err) or _gist(out)
        lines = ["github-access-token: absent — gh auth status "
                 "reports no standing authentication on this "
                 "host for the chain's live reads."]
        if gist:
            lines.append(f"gh answered: {gist}")
        return Standing(state="absent", lines=lines)
    match = _ACCOUNT_RE.search(f"{out}\n{err}")
    account = match.group(1) if match else ""
    read: list[str] = []
    for repo in repos:
        try:
            rrc, rout, rerr = raw(["gh", "api", f"repos/{repo}"])
        except FileNotFoundError:
            rrc, rout, rerr = 1, "", ""
        if rrc != 0:
            state = _failure_state(f"{rerr}\n{rout}") or "cannot-read"
            gist = _gist(rerr) or _gist(rout)
            if state == "rejected":
                lines = ["github-access-token: rejected — the "
                         "host's authentication stands, and "
                         f"GitHub refuses it on the read of "
                         f"{repo}."]
            else:
                lines = ["github-access-token: cannot-read — "
                         "the host's authentication stands, and "
                         f"it cannot read the watched repo "
                         f"{repo}: the access is absent there, "
                         "or scoped under the deployment's "
                         "watched set."]
            if gist:
                lines.append(f"gh answered: {gist}")
            return Standing(state=state, account=account,
                            repos_read=read, lines=lines)
        read.append(repo)
    lines = ["github-access-token: standing — the deployment's "
             "GitHub access stands on this host, held in the "
             "host's own credential keeping; its value was "
             "not read or shown."]
    if account:
        lines.append(f"account: {account}")
    if read:
        lines.append(f"watched repos read back: {', '.join(read)}")
    return Standing(state="standing", account=account,
                    repos_read=read, lines=lines)
