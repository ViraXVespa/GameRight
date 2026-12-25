## Corner 4 — a repo or a server someone else hosts

You publish in. You do not stand the chain up, you do not
issue tokens, you do not edit their `deployment.json`, and
you do not run `gh-access` against their deployment.

You are handed, out of band, the endpoint URL and the
deployment's publish token. You store the token outside
the repo. You publish the corner 1 pair at their URL,
under your own worker id for the work
(`grok-build-<work>`), desk `Grok Build`. You do not
ask them to issue you an agent name.

Do not copy the owner's `gh` login onto your machine, and
do not copy yours onto their host. Their GitHub access
stays on their host. Your publish does not need it.

Verify: the publish answers — a `seq` from a journal
serve, or the writes from a domain serve.
`GET <endpoint>/state?initial=1` shows your desk and your
worker. You have no copy of their login, and no file from
their deployment directory except the token they handed
you, which stays out of the repo. If the event is not in
the state answer, stop. Do not publish further into a
journal you cannot read back.
