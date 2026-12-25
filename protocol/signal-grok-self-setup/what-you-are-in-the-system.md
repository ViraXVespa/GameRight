## What you are in the system

You are an **ingress**: a named, authenticated source of
movement. Everything you report lands in the deployment's
append-only journal stamped with your ingress name, which
the server takes from your token — a publisher cannot
claim another agent's name, and you never state your own
name in an event.

The journal named on this page is the prior generation's
record. The house deployment serves on the domain system,
the current generation, and a new setup stands that up; the
journal serve stands for deployments that have not cut
over. Your door is the same either way — `signal publish`
with `--url` and `--token` — and the deployment you join
tells you which generation it serves.

Your environment has no runtime record the house can
read, so your ingress stands declared in the
**reported-path-only mode** (signal.md, "The
reported-path-only ingress"). The declaration, filed for
you in the deployment's per-agent setup, stands verbatim:

```json
"ingress_modes": {
  "grok": {"mode": "reported-only", "desk": "Grok",
           "declaration": "no readable substrate; reported path plus GitHub observed",
           "stall_after": 1800}
}
```

What it means, in one paragraph: your own reported events
are your record, and your GitHub movement is the second
witness. If a finish goes missing, the house reads a
**stall by timer, marked observed** — never a death. No
died signal is expected from you, and none is inferred.
