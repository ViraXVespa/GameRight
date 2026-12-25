## Retire-act and retire-restore: the verified-dead actuator

```console
$ gameright sweep retire-act ~/worktrees/repo/done-branch
$ gameright sweep retire-act ~/worktrees/repo/done-branch --trash-root ~/trash-store
$ gameright sweep retire-restore 20261217-205521-9acfc3ca8cf94c7a8f32de2efca41549
```

`retire-act` is the actuation half of the pair, gated on
the verifier's conjunction. It gathers the same evidence
set and renders the same disposition as `retire-verify`,
then hands the verdict — never a bare path — to the
actuator, which re-renders the disposition from the
evidence the verdict carries before it moves anything:
an act on anything the conjunction has not passed is
impossible by construction, and a stale or hand-altered
verdict cannot act either. A directory that passes is
removed RECOVERABLY into a trash store (`--trash-root`,
else `$GAMERIGHT_TRASH_ROOT`, else the house trash store
the standard trash tooling reads): one entry per act,
`<trash_id>/files/<name>` beside a `.trashinfo` record
naming the id, the original path, the deletion date and
the expiry (`--expiry-days`, default 30 — the house
convention). Anything else stands, held with its reason
as the only output a human or agent needs to judge.

`retire-restore` returns one entry whole to its original
path by its recorded trash id, and refuses in plain words
— recording the refusal — when the id names no standing
record, the record is already spent, the expiry has
passed, the payload is gone, or the original path stands
occupied. Nothing in the mechanism ever permanently
deletes: expiry ends restorability, not the entry, and an
expired entry stands in the store until some other act
outside this tool decides its fate.

Every act and every hold appends one record to the
store's audit log (`retire-audit.jsonl`): what (the
path), which evidence (the disposition, the reason, and
the evidence set whole), and which id. The append is part
of the act itself, so no caller — a scheduled sweep or a
one-off cleanup alike, both of which call the same core —
can act without recording.
