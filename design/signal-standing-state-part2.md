# The standing state, journal form (the prior generation) (Part 2)

Status: record
Read when: signal — The standing state, journal form (the prior generation) (continued)

The legacy whole-feed life remains as the
page's read of an endpoint that does not yet serve the
state form, in Batch A's staged/delta form (#1223); the
state life takes effect on the live page when the
deployment next upgrades onto a release carrying it.

The Postgres store supervises its own connection (#1535).
The journal's main connection is a process-lifetime object,
and a server-side loss — the database restarted, the
backend terminated — is a recoverable state the store
treats as one: an operation that meets the lost connection
hands it to a recovery standing inside a stated bound
(120 seconds), which retries the re-establishment on a
bounded backoff until a fresh connection answers a probe,
and the operation retries on it. While a recovery stands
in flight the health answer names the state — `store:
recovering`, with the bound and the outage's elapsed span,
the count stated as the last the store answered — instead
of a bare refusal. The bound exhausted, the store latches
the connection lost and refuses every operation with the
reason named, and the serve ends on the same word: its
own watch reads the store's state and stops the server,
so the deployment's restart-on-failure supervision fires
— where before the cure a serve whose connection died
stood live and silent indefinitely, answering a refusal
no supervisor could see as a failure. No second
supervisor stands in the cure; the serve reads its own
store, beside the pumps that already do.
