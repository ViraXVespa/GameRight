## The flow's step languages

The store also carries the GUIP flow's step languages
([the flow](../flow.md)): `flow-gather-assembly` and
`flow-gather-agent` (the gather step's two arms),
`flow-understand`, `flow-implement` and `flow-prove`, plus
the terse variants `flow-gather-agent-terse` and
`flow-understand-terse`. They are skills in the same format
and budgets: a step's language is the text that tells the
step what it is, and a flow declaration references it by name
(`gameright doc skills flow-understand` prints one whole).
Variants are how the flow's wording is experimented on — a
declaration or an experiment descriptor selects one per step,
and because a step's contract lives in its declaration, a
variant changes wording only. The agent steps' languages
declare the routes they serve (`Routes: local, cloud`): the
routes whose agents can work a tree.

`flow-gather-assembly` stands reduced (version 2, #723):
its version-1 text stated the assembly arm's discipline
as prose for a step no model runs, and the text now states
the registered implementation's contract instead — targets
derived from the task's own naming, one look-context
packet per target, missing sources named on the packet's
face. The flow corpus's rows stand as history: they
measured pipelines carrying the version-1 text, and the
version is the stated form that keeps the two texts from
pooling.

Another states a contract rather than a procedure:
`flow-prove`. The prove step is a harness step — its
verdicts come from the judging harness — so its language
names the contract of the command that runs it,
`gameright flow prove` (selection by the change, the
verdicts artefact read back from the ledger, the interim
binding's composition with the landing check), and the
one judgement in its loop: the corrective edit a FAIL
verdict admits, which is the implement step's judgement,
not the prove step's. The prose was reduced to that
contract under the shape audit's mechanization programme
(issue #724): the step's operations were always the
command's, and the language now says so.
