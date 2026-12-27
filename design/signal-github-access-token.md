# The GitHub access token (GR #1586)

Status: current plan
Read when: signal — The GitHub access token (GR #1586)

The chain reads out to GitHub through one access, and the
access is a part of the deployment form in its own
right — the deployment's credential, held on the
deployment's host in that host's own `gh` credential
keeping (the Placement below), its machinery in
`gameright.signal.ghaccess`. No registry shelves it:
the components registry does not stand in the recreated
design (the Author's ruling, 2026-12-27, recorded on
GR #1760's face).

**Placement.** The token is held on the deployment's host,
in that host's own `gh` credential keeping. It is the
deployment's credential, not a seat's: it is never carried
in a repo, a chat, or a seat's environment, and no part of
the machinery ever reads its value — the standing read
names the account login, and that is the most it names.

**Scope.** The watched repos the deployment declares: read
and write on their boards, at the scope the owner's
provisioning grants. A repo outside that scope is not a
silent empty to the legs reading through the token; it is
a named state in the standing read.

**What reads through it.** Every live GitHub read in the
signal package derives its access through the component's
one runner (`ghaccess.run_gh`): the adapter's poll source,
the reconciler/census live source, the merge trigger's
live PR resolution, and the privacy derivation. The
deployment's own acts ride the same access: initial setup
and catch-up after shutdowns — the near-zero standard's
two named exceptions — and the hooks' direct-through-host
form when a server host is configured.

**Lifecycle.** Provisioning, rotation, and revocation are
the owner's stated acts on the host, each verified the
same way: the standing read re-run. **Failure face.** A
token absent, expired, or over-scoped is a named state,
announced by the machinery that needs it: a failed live
read whose own output names the access — the not-logged-in
markers, the bad-credentials markers — raises
`GitHubAccessRefused` naming the component and the state
in plain words, and the standing read
(`gameright signal gh-access`) classifies the host's
access from `gh auth status` plus one bounded read per
watched repo: `standing` (account named, watched repos
read back), `absent` (no gh, or no authentication
standing), `rejected` (GitHub refuses the read), or
`cannot-read` naming the repo (absent there, or scoped
under the watched set). Any other failure — a rate limit
is the standing specimen — is not the access's own state
and passes through as the error the callers already read.

The component derives nothing from the typed tables
(GR #1643's weighing, in its own terms): the tables are a
partial picture of the board, and the standing read
verifies the access against GitHub itself, never against
the store's picture — so the component's record and its
classification stand correct at any store coverage, and
claim nothing about what the store cannot see.
