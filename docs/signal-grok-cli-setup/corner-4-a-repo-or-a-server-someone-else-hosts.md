## Corner 4 — a repo or a server someone else hosts

You publish in. You do not stand the chain up, you do not
enrol surfaces, you do not edit their `deployment.json`, and
you do not run `gh-access` against their deployment.

The owner hands you the endpoint URL and the
`gameright-signal` App's client ID. You run
`gameright signal surface-setup --surface grok-cli
--serve-url <their URL> --client-id <client ID>` on your
machine, the owner approves the device code, and the
owner enrols the verifier hash it prints
([sign-in.md](sign-in.md)). You
publish the corner 1 pair under your own worker id for the
work (`grok-cli-<work>`).

Do not copy the owner's `gh` login onto your machine, and
do not copy yours onto their host. Their GitHub access
stays on their host. Your publish does not need it.

Verify: the publish answers — a `seq` from a journal
serve, or the writes from a domain serve.
`GET <endpoint>/state?initial=1` shows your desk and your
worker. You have no copy of their login, and no file from
their deployment directory. If the event is not in
the state answer, stop. Do not publish further into a
journal you cannot read back.
