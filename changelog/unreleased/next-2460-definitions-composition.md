bump: patch
ship: yes
kind: changed

The definitions entry chains take the discovery form (issue #2460,
stage 8 of the rendezvous census, #2207): every definitions module
now exposes its own `register`, and each package's definitions entry
composes its folder's modules in module-name order at register time
— core's, doc's, and prove's `definitions/__init__`, the shot
group's and the Godot prove `register.py`, signal's `entry.py`, and
media's `definitions_*` siblings. A landing that adds a definitions
module edits no other file; the hand-kept import-and-call chains
retired. The composed registry is unchanged: the same 246 commands
across the twelve providers, judged by the standing package suites.
