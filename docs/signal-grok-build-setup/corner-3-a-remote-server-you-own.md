## Corner 3 — a remote server you own

You do not stand a second chain up on this PC. You are
handed, out of band, two things, and neither is written
into a repo:

- The endpoint base URL that reaches the serve. If the
  serve binds to loopback on that host, the URL is the
  transport in front of it. This page does not choose
  the transport.
- The deployment's publish token, the same one every
  surface on that host uses. Store it in a file on this
  machine, outside the repo, and pass it as `--token` the
  way corner 1 does. The URL in the command is the handed
  URL, not `127.0.0.1`, unless that is in fact the URL
  that reaches the serve.

Publish the same pair as corner 1, with that URL.

GitHub, only if the chain on that host reads GitHub
outward (the setup, catch-up, and direct-through-host
reads). Then that host gets its own fine-grained token,
scoped to the watched repos, installed into that host's
own `gh` credential store. Verify there with
`gameright signal gh-access`. If the chain does not read
GitHub outward, it gets no GitHub token at all.

Never copy this machine's full `gh` login onto that host,
and never copy that host's login back. A fine-grained
token for the watched repos is the whole credential when
one is needed. The publish token and the GitHub token are
different things. The publish does not use the GitHub
token.

Verify: each publish answers — a `seq` from a journal
serve, or the writes from a domain serve.
`GET <endpoint>/state?initial=1` (no token; the route is
public) shows desk Grok Build and worker
`grok-build-enroll`. On the host, if you installed the
fine-grained token, `gameright signal gh-access` names the
account and the watched repos, and does not print a token.
On this PC, `gh auth status` is the account that was
already here.
