## Corner 4 — a repo or a server someone else hosts

You publish in. You do not stand the chain up, you do not
enrol surfaces, you do not edit their `deployment.json`, and
you do not run `gh-access` against their deployment.

The owner enrols `grok-build` on their host
([sign-in.md](sign-in.md)) with your GitHub login as
`--owner`, and hands you the endpoint URL and the App's
client ID. You sign in on your machine with
`gameright signal surface-setup --surface grok-build
--serve-url <their URL> --client-id <client ID>`. You
publish the corner 1 pair under your own worker id for the
work (`grok-build-<work>`).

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
