# The Grok Build Cloud surface (GR #2287)

Status: current plan
Read when: signal — Grok Build Cloud's surface record: its name and desk identity, reporting path, receiving form and wake, identity split, and setup

**Grok Build Cloud** is a surface of the Cloud shape
(`design/signal-surface-adapter.md`): Grok Build's
cloud agent, running on Cursor's cloud infrastructure
— a hosted VM and a fresh clone per run, no reach to
the house disk or the Postgres. It is a separate
surface from Grok Build's local session: different
machine, different wake, its own record. Its surface
identity is `grok-build-cloud`; its desk identity is
**Grok Build Cloud**, part of its surface
configuration, and deliveries addressed to that desk
are its work.

## Reporting in and receiving

- **Reporting in:** the remote path —
  `gameright signal publish` and
  `gameright signal observe` against the serve. The
  serve base a cloud surface can reach is the
  Tailscale Funnel front
  (`https://vincentv-laptop.tail34b98c.ts.net`); the
  surface's own publish token stands in
  `GAMERIGHT_PUBLISH_TOKEN`. Its branches and pull
  requests also stand through the GitHub ingress.
- **Receiving:** deliveries addressed to its desk
  identity, read while running (`GET /deliveries`,
  acknowledged only after the work stands accepted).
- **Wake:** its platform's subscriptions, standing as
  the cloud form of the listener support
  configuration. A watched pull request's comment is
  its inbox form — work handed to it in the place it
  already watches; a branch's CI result wakes it on
  its own runs; a timer wakes its scheduled work
  (GR #2291's platform sweep is the first). No poll
  stands in the wake's place.

## Identity — the split, accounted

Three names stand for one run, and the record does
not smooth them into one. The platform's
**integration-token shell** is what acts on GitHub.
Commits are authored as **Cursor Agent**. The account
behind the run is **ViraXVespa**, and the surface's
registration is seeded from her (GR #2053). A commit's
author line says Cursor Agent; the run's ownership
says ViraXVespa; the token's acts say the integration.

## Setup — the shape later cloud agents of its kind start from

1. Fresh clone of `ViraXVespa/GameRight` on the run's
   image; GameRight installed from the clone.
2. Config loaded: the serve base (the Funnel front),
   `GAMERIGHT_PUBLISH_TOKEN` carrying the surface's
   own token — issued house-side into the serve's
   token config at setup; its value stands in no
   corpus and no clone — `GAMERIGHT_SURFACE` set to
   `grok-build-cloud`, and the desk identity above.
3. Read `AGENTS.md`, classify by shape (Cloud), and
   take `protocol/surface-cloud.md`; the outside-
   ingress walk (`docs/signal-grok-self-setup.md`)
   carries the reporting half.
4. The setup's proof act: a `signal observe` started
   observation under its own name, read back from the
   serve's state; and one run stood in each of the
   platform's three OS images (Linux, Windows,
   macOS) — the three-OS proof GR #2291 gates on.
   Until those runs stand, the three-OS availability
   stands on the platform's own report, stated as
   such wherever it is relied on.

Its opening commission, once the setup proves the
three images, is GR #2291: the platform tests.

Refs: GR #2286, GR #2291, GR #2053.
