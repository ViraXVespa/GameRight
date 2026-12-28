## Step 3 — The GitHub access token

One component stands apart from the lay-down, with its
own step: the deployment's **GitHub access token** — the
credential the chain reads GitHub *out* through, for the
reads that are a setup's and a catch-up's business
(deriving board state your local record has not seen).
It is a separate thing from the surface sign-ins of step 5:
those authenticate surfaces reporting *in*; this one is the
deployment's own access *out*.

- **Where it lives:** on this machine, in the `gh` CLI's
  authenticated session — the deployment's credential,
  held by the host, never written into the deployment
  directory, a repo, or this guide.
- **Provisioning** is your act on this host, once:
  `gh auth login`, signed in as the account whose repos
  the deployment watches (step 2's repo is the first).
  Its scope is the watched repos: what it may read there
  is what the chain's GitHub reads may read.
- **What reads through it:** the setup-time and catch-up
  derivations, and any hook you later configure to run
  directly through this host. The publish path your Muse
  walks in step 5 does not use it — that is the surface
  sign-in's door.
- **Its failure face:** if the token is absent, expired,
  or scoped under a watched repo, the machinery that
  needs it says so in those words — the access is the
  named problem, never a silent gap in the chain.
- **Rotation and revocation** are the same act reversed:
  `gh auth login` again to rotate, `gh auth logout` to
  revoke — on this host, followed by the same standing
  read to verify the new state.

Verify: `gameright signal gh-access` (the token
component's standing read, GR #1586) names the access's
state — standing, with the watched repos read back — and
names the account, never the token's value.
