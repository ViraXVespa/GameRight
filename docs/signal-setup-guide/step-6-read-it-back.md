## Step 6 — Read it back

```console
$ curl "http://127.0.0.1:8790/state?initial=1"
```

You should see three events in order: the deployment's
start, and your Muse's started and finished, stamped
with its ingress. The record the page reads is the same
record seen whole — the domain serve's state answer is
the read-back (the journal read path is retired,
GR #2212; the domain layer is the store).

Verify: the state answer — its record stands under the
answer's `state` key — counts all three events in its
total and carries your desk, `muse`, with your worker
standing in it. If a publish is not in the record, stop
here: a chain you cannot read back is not stood up, and
the reference's read forms (signal.md) are where its
absence is diagnosed.
