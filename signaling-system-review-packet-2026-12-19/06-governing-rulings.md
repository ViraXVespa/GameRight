---
id: governing-rulings
date: 2026-12-19
kind: rulings
sources:
  - the house's memory and operations records (the Author's words, verbatim where quoted)
  - GitHub issue GR #1377 (the livestream feature's commission)
---

# The Author's governing rulings for this system

Her words are quoted verbatim where the record carries
them; glosses are labelled as the house's record, not her
words. Times are America/Chicago (CST).

## What the system is for

- **2026-12-16 02:01** — she names the signaling system
  the missing piece: workers report movement to an
  append-only journal; the orchestrator is signaled by
  events, not attention. The goal, in the house's record
  of her framing: "remove the constant reminders that
  you're fucking up by having you not fuck up in the
  first place" — prevention, not patrols.
- **Her design inputs (2026-12-16, as recorded):** a
  subscription server workers plug into to report
  movement and receive triggers; a dashboard split by
  ingress point, sub-contacts, and workers, showing what
  each works on and for how long; claiming already
  covered by claim acts and labels; orchestration is the
  orchestrator's role, not a tool feature.
- **2026-12-16 12:21** — "Can we scrap the UI part of
  that plan and make everything else in it now? Is it a
  functional and rigorous plan?" The overview was
  scrapped in that act; everything else was built. (The
  page that stands today descends from her later phone
  writeup and rulings, not from the scrapped sketch —
  01 carries both.)
- **It ships inside GameRight, modular and excludeable**
  (her ruling, 2026-12-16): "Guess it's being included
  in GameRight." Much of it is unnecessary for solo devs
  in single desktop sessions; it must be excludable.
- **2026-12-17 05:46–05:50** — the build commissioned:
  the core first, as GameRight's opening component; a
  simple mobile UI as a demo on Pages showing live
  movements across the three repos; and Grok to know the
  set-up, two ingress points included (05).
- **2026-12-18 07:35** — the page's purpose, verbatim:
  "The point of the signal page is to see every signal
  as it happens so I can diagnose issues visually."
  Consequence, filed as GR #1173: every signal trigger,
  under either backend, stands represented on the page
  with its firings.

## The standing rules the build answers to

- **Freshness is the bar** (2026-12-17 06:23, as
  recorded): 20+ minutes behind is not live or useful;
  even 1 minute behind does not leverage the system.
- **Surfaces show current state only** — never their
  change history (her standing rule, 2026-12-16: "the
  page itself should be a representation of the current
  state, not all of its changes. I was here for those.").
- **Finished workers do not appear** (2026-12-17 11:42):
  a worker dissolves into the work it did; counts are
  the open set only.
- **The journal stores events only, never current
  state** (the plan's core guardrail, 2026-12-16);
  signals live-resolve from their sources.
- **Event names must not be person-specific for a
  public project** (2026-12-17 06:54, on the principal's
  comment kind).
- **Screen target: 720×1600** (2026-12-18): "Screen
  target should be 720x1600, btw." Device resolution at
  a device pixel ratio of 2; the CSS viewport is
  360×800.
- **No waiting to move over** (2026-12-17 10:55): "I'm
  not in favor of waiting. The current system has
  already proven itself unreliable."
- **Actuators are evidence-gated one by one**,
  notify-only standing; and **her release rule
  (2026-12-18 17:03, verbatim): "Anything that passes
  without issue can be ungated without needing my
  approval."** A clean pass ungates in the act and is
  reported as a status line; cases reach her only
  carrying a decision. The assigner's terms were
  corrected to this rule on her word (2026-12-19
  06:57): the shadow proves itself on a few tests, then
  goes live without her approval unless the testing
  proved it unreliable.
- **The shadow run is removed** (2026-12-18 19:50,
  verbatim): "And remove that shadow run thing. The
  system works." Timed prods were removed the same
  evening; what remains on a clock is machinery and
  feeds only.
- **Boot-time relaunch** (2026-12-17 15:56): "Boot time
  relaunch, obvs." Supervisors relaunch at boot after a
  machine replacement.
- **The 🤦 livestream feature** (GR #1377, 2026-12-19):
  her post (07:12, verbatim): "I'mma incorporate this
  into a live signal chain so you can watch my
  disappointment in the clankers happen in real time."
  Her ask (07:14): "Fun feature for the livestream mode
  in the signal page. We still need to test that, btw.
  Can we turn that on?" Filed in three parts: the
  livestream mode on; the 🤦 carried in the chain as a
  visible firing in that mode, in real time; the mode's
  own test as part of the ask. Staged behind the
  freshness chain (07).
