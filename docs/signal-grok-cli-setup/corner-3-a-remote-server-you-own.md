## Corner 3 — a remote server you own

You do not stand a second chain up on this PC. You are
handed two things:

- The endpoint base URL that reaches the serve. If the
  serve binds to loopback on that host, the URL is the
  transport in front of it. This page does not choose
  the transport.
- The client ID of the `gameright-signal` App. The App is
  configured on that host as [sign-in.md](sign-in.md)
  walks, and its client secret stays there.

Run `gameright signal surface-setup --surface grok-cli`
on this PC with the handed URL as `--serve-url` and that
client ID, then publish the same pair as corner 1. The
printed verifier hash needs no act on that host: it
enrols at this desk's first verified presentation, the
serve storing the hash from the presentation itself.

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
one is needed. This desk's sign-in and the GitHub access
token are different things. The publish does not use the
GitHub access token.

Verify: each publish answers — a `seq` from a journal
serve, or the writes from a domain serve.
`GET <endpoint>/state?initial=1` (no credential; the route is
public) shows desk Grok CLI and worker
`grok-cli-enroll`. On the host, if you installed the
fine-grained token, `gameright signal gh-access` names the
account and the watched repos, and does not print a token.
On this PC, `gh auth status` is the account that was
already here.
