## The signal gate: `gameright status signal`

The check above verifies the registry; this command
puts the check on the path of the act it guards. A
go-signal — settled-build, release, shoot, send,
publish, the kinds the registry's own header names —
was a prose message the coordinating chat composed,
and consulting the registry was a step it had to
remember to take. `gameright status signal` runs the
gates read fresh and **prints the signal text
itself**, so the text that goes out is the text the
checked path produced:

```
gameright status signal --kind shoot --work "reveal trailer" --root ~/workspace/coordination
```

The named work is matched against every gate's title
and held work (a case-insensitive substring match over
the entry's own words — the registry is small and
hand-kept, and a match a reader cannot predict from
the entry would be a trap, not a gate). Every matching
gate must stand RELEASED with its releasing event
cited, or carry the Author's word as a cited
`**Override:**` on its entry. A matching WAITING or
PARKED gate refuses, in plain words naming the gate,
its state, and what releases it — and a refusal prints
no signal text, so there is nothing to relay. A
defective registry refuses outright, and an unreadable
one refuses as unverified: a board that cannot be read
in its own shape cannot be consulted. No matching gate
is a pass, stated on the signal's face — the registry
was read and names nothing against the work. (The
honest remainder stands: a gate never entered in the
registry is invisible to every check; the registry's
completeness is the coordinating chat's discipline,
and the signal says what it read.)

**The override has no caller side.** The command takes
no override argument and grants none; it reads the
`Override:` field the entry carries. The end-state is
the one the programme's verdict settled: no override
except the Author's word, recorded on the entry.

**Modes are a declared state, not a code edit.** The
gate's mode is declared in `design/status.yaml` under
`signal:` (`mode: shadow` or `mode: binding`, layered
top-level / profile like `gates:`), or named for one
run with `--mode`. Undeclared, the mode is **shadow**:
the run prints what it would print or refuse, framed
as advice, and passes either way — the coordinator
invokes it, compares its verdict against the signal it
was about to send, and the disagreement is visible in
the open. In **binding** mode the printed text is the
signal and a refusal fails the run. The landing
discipline rides on the declaration: two false
refusals in shadow send the mode back to shadow by
editing the config line, never the code. Like the
checks it stands on, the run reads only — it writes
nothing and moves no watermark.
