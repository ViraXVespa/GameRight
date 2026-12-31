"""The GitHub access token, as its own component (GR #1586).

The Author's word (2026-12-20): the GitHub access token
offloaded to the server host stands as **its own component
with its own record** — not folded into general configuration.
This module is that component's home in the shipped tree, in
the form figcheck and mergeregen already stand in: the record
in this docstring, the machinery below it.

The component's record:

- **Placement.** The token is held on the journal's host, in
  that host's own `gh` credential keeping. It is the
  deployment's credential, not a seat's: it is never carried
  in a repo, a chat, or a seat's environment, and nothing in
  this component ever reads its value — the standing read
  names the account login, and that is the most it names.
- **Scope.** The watched repos a deployment declares: read
  and write on their boards, at the scope the owner's
  provisioning grants. A repo outside that scope is not a
  silent empty to the legs that read through the token — it
  is the standing read's *cannot-read*, naming the repo.
- **What reads through it.** Every live GitHub read in this
  package derives its access here, through the one runner
  (:func:`run_gh`): the adapter's poll source
  (``github_live.GhCliSource``), the reconciler/census live
  source (``sources_live.GhGitHubSource``, with
  ``dependents`` and the board hand's parent read riding
  it), the corpus/catch-up fetcher
  (``domaininit.GhCorpusFetcher``), and the privacy
  derivation (``privacy.derive_marks``). The closure stands
  by the census of rebuild Step 6c (GR #2989): two readers
  stand as named exceptions on their own grounds — the
  verification assignment's read, which its record names
  as the desks' own ``gh`` because the act it verifies is
  a desk's filing, and the attestation leg
  (``surfaceauth``), which presents a candidate token and
  so cannot ride the house credential this component
  holds. The board hand's two writes stand named as board
  acts: this component's scope is the deployment's read
  access, and a component's scope widens by a design act
  or not at all. The deployment's own acts ride the same
  access: initial setup and catch-up after shutdowns (the
  near-zero standard's two named exceptions, GR #1565),
  and the hooks' direct-through-host form when a server
  host is configured.
- **Lifecycle.** Provisioning, rotation, and revocation are
  the owner's stated acts on the host — never a line inside
  another component's setup. Each is verified the same way:
  the standing read (``gameright signal gh-access``) re-run
  against the host, its classification standing in the open.
- **Failure face.** A token absent, expired, or over-scoped
  is a named state, announced by the machinery that needs
  it, never a silent degradation of the legs that route
  through it. :func:`run_gh` classifies a failed call's own
  output: the not-logged-in markers name the access *absent*,
  the bad-credentials markers name it *rejected*, and either
  raises :class:`GitHubAccessRefused` naming this component
  and the state in plain words. Any other failure — a rate
  limit is the standing specimen — is not the access's own
  state and passes through as the `CalledProcessError` the
  callers already read, unchanged.

The partial-store weighing (GR #1643) stands in this
component's own terms: the typed tables are a partial
picture of the board — rows for a fraction of the open set,
no body column, no joins — and nothing here derives from
them. The registry row names the component as a deployment
fact, and the standing read verifies the access against
GitHub itself, never against the store's picture of the
board; the component's record and its classification
therefore stand correct at any store coverage, and claim
nothing about what the store cannot see.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field

#: The component's registry name — the name the refusal and
#: the standing read carry, beside journal-store and
#: signal-serve in the typed store's component seed.
COMPONENT = "github-access-token"

#: The access's named states, in the standing read's words.
STANDING = "standing"
ABSENT = "absent"
REJECTED = "rejected"
CANNOT_READ = "cannot-read"

#: The failure-output markers that are the access's own
#: states. A failed call whose output carries none of these
#: did not fail on the access, and this component does not
#: name it.
_ABSENT_MARKERS = (
    "not logged in",
    "not logged into",
    "gh auth login",
)
_REJECTED_MARKERS = (
    "bad credentials",
    "http 401",
    "401 unauthorized",
)

_STATE_WORDS = {
    ABSENT: (
        "the deployment's GitHub access is absent — no GitHub "
        "authentication stands on this host; the token is "
        "provisioned on the host by its owner, and "
        "`gameright signal gh-access` names the standing"
    ),
    REJECTED: (
        "the deployment's GitHub access stands rejected — "
        "GitHub refused the read (bad credentials); the token "
        "on this host is expired or revoked, and its owner "
        "re-provisions it on the host"
    ),
}


class GitHubAccessRefused(Exception):
    """The access's own refusal: a live read failed on the
    token itself, and the failure names the component and
    its state in plain words — never a raw subprocess error
    standing in for a state the deployment's record names."""

    def __init__(self, state: str):
        self.component = COMPONENT
        self.state = state
        super().__init__(f"{COMPONENT}: {_STATE_WORDS[state]}")


def _classify_failure(*outputs: str) -> str | None:
    """The access state a failed call's own output names, or
    None when the failure is not the access's own."""
    text = "\n".join(outputs).lower()
    if any(marker in text for marker in _ABSENT_MARKERS):
        return ABSENT
    if any(marker in text for marker in _REJECTED_MARKERS):
        return REJECTED
    return None


def _subprocess_call(argv: list[str]) -> tuple[int, str, str] | None:
    """One real call: (returncode, stdout, stderr), or None
    when the binary does not stand on the host at all. The
    decoding is UTF-8, named at the boundary, never the
    host's: a text-mode read left unnamed decodes by the
    host's default code page, and on the Windows deployment
    host that page is cp1252, which cannot decode bytes the
    corpus's UTF-8 carries — the wall GR #1769's gate run
    met from the laptop (GR #1805). The pin stood at the
    corpus fetcher's own calls before the closure
    (GR #2989); it stands here, once, for every reader
    behind the boundary."""
    try:
        proc = subprocess.run(
            argv, capture_output=True, text=True,
            encoding="utf-8")
    except FileNotFoundError:
        return None
    return proc.returncode, proc.stdout, proc.stderr


def run_gh(argv: list[str], *, call=None) -> str:
    """The one runner: a live `gh` call's stdout, through the
    component's boundary. A failure on the access itself
    raises :class:`GitHubAccessRefused`; any other failure
    raises the `CalledProcessError` the callers already
    read, with the call's own output carried as it was."""
    invoke = call or _subprocess_call
    result = invoke(argv)
    if result is None:
        raise GitHubAccessRefused(ABSENT)
    returncode, stdout, stderr = result
    if returncode == 0:
        return stdout
    state = _classify_failure(stderr, stdout)
    if state is not None:
        raise GitHubAccessRefused(state)
    raise subprocess.CalledProcessError(
        returncode, list(argv), output=stdout, stderr=stderr)


@dataclass
class AccessRead:
    """The standing read's record: the access's named state,
    the account it stands under (the most the read names —
    never the token's value), and the watched repos' own
    readings."""

    state: str
    account: str = ""
    read_back: tuple[str, ...] = ()
    unreadable: tuple[str, ...] = field(default_factory=tuple)


_ACCOUNT = re.compile(r"account\s+([A-Za-z0-9][A-Za-z0-9-]*)")


def read_access(repos=(), *, call=None) -> AccessRead:
    """The host's access, classified: `gh auth status`, then
    one bounded read per watched repo. The classifications
    are the component's failure face in its standing form —
    `standing` (account named, watched repos read back),
    `absent` (no gh, or no authentication standing),
    `rejected` (GitHub refuses the read), and `cannot-read`
    naming the repo (absent there, or scoped under the
    watched set)."""
    invoke = call or _subprocess_call
    auth = invoke(["gh", "auth", "status"])
    if auth is None:
        return AccessRead(state=ABSENT)
    returncode, stdout, stderr = auth
    if returncode != 0:
        return AccessRead(state=_classify_failure(stderr, stdout) or ABSENT)
    match = _ACCOUNT.search(f"{stdout}\n{stderr}")
    account = match.group(1) if match else ""
    read_back: list[str] = []
    unreadable: list[str] = []
    for repo in repos:
        result = invoke(["gh", "api", f"repos/{repo}"])
        if result is None:
            return AccessRead(state=ABSENT, account=account)
        rc, out, err = result
        if rc == 0:
            read_back.append(repo)
            continue
        state = _classify_failure(err, out)
        if state is not None:
            return AccessRead(
                state=state, account=account,
                read_back=tuple(read_back))
        unreadable.append(repo)
    if unreadable:
        return AccessRead(
            state=CANNOT_READ, account=account,
            read_back=tuple(read_back),
            unreadable=tuple(unreadable))
    return AccessRead(
        state=STANDING, account=account, read_back=tuple(read_back))


def render_access(read: AccessRead) -> list[str]:
    """The standing read in plain words, one line: the
    component, its named state, and the readings it stands
    on."""
    if read.state == STANDING:
        line = f"{COMPONENT}: standing — account {read.account}" \
            if read.account else f"{COMPONENT}: standing"
        if read.read_back:
            line += "; watched repos read back: " + ", ".join(read.read_back)
        else:
            line += "; no watched repos named — the auth standing alone was read"
        return [line]
    if read.state == ABSENT:
        return [
            f"{COMPONENT}: absent — no GitHub authentication "
            "stands on this host (no gh, or no login standing); "
            "the token is provisioned on the host by its owner"
        ]
    if read.state == REJECTED:
        return [
            f"{COMPONENT}: rejected — GitHub refused the read "
            "(bad credentials); the token on this host is "
            "expired or revoked"
        ]
    return [
        f"{COMPONENT}: cannot-read — the access stands"
        + (f" (account {read.account})" if read.account else "")
        + " but cannot read: " + ", ".join(read.unreadable)
        + " — absent there, or scoped under the watched set"
    ]
