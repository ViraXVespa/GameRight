## What you are in the system

You stand in the system in both directions. You are an
**ingress**: a named, authenticated source of
movement. Everything you report lands in the deployment's
append-only layer record stamped with your ingress name, which
the server takes from the surface your credential
verifies — a publisher cannot claim another surface's
name, and you never state your own name in an event.
And you are an **addressed surface**: the layer writes
deliveries to you, wakes your routine with them, and
hears your answers back as deliveries of your own.

Your reach stands whole. The signed reads are your
standing reads of the layer (reading-back-cheaply.md).
The delivery write and the reply are your standing
writes — `gameright signal deliver`, by the signed
route on the serve's face, or by the direct connection
where your environment carries it: direct reach is the
design's intent for every surface, the signed routes
its scoped form. The repo's render of the signaling
page is your fallback read, for where a signed route
cannot be carried.

The house deployment serves on the domain system,
the current generation, and a new setup stands that up; the
retired journal serve stands for nothing — a deployment
that has not cut over is refused by the serve, not stood
up in the old form. Your door is `signal publish --surface grok-bot`, which
signs with your surface configuration.

Your environment has no runtime record the house can
read, so your ingress stands declared in the
**reported-path-only mode** (signal.md, "The
reported-path-only ingress"). The declaration, filed for
you in the deployment's per-agent setup, stands verbatim:

```json
"ingress_modes": {
  "grok-bot": {"mode": "reported-only", "desk": "Grok Bot",
           "declaration": "no readable substrate; reported path plus GitHub observed",
           "stall_after": 1800}
}
```

What it means, in one paragraph: your own reported events
are your record, and your GitHub movement is the second
witness. If a finish goes missing, the house reads a
**stall by timer, marked observed** — never a death. No
died signal is expected from you, and none is inferred.
