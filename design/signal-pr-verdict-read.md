# The pr-verdict read (GR #1698)

Status: current plan
Read when: signal — The pr-verdict read (GR #1698)

The Author's ruling: "PR watchers shouldn't be polling
at all... That's not how a signal system works." The
verdict a seat used to poll GitHub for, per PR per
round, already stands in the domain layer's record —
so the serve
composes it: `GET /pr-verdict?repo=OWNER/REPO&pr=N
[&issue=M]` answers one PR's verdict in `gameright
status pr-verify`'s standing output form, and the
command's serve form (`--serve`, see the status
manual) asks it, spending no GitHub API. The
composition (`prverdict/`) is a read of the domain
layer at request time, over the read layer's standing
views: it composes the PR's movements — the latest PR
movement's
refs lifted into a PR payload, the latest settlement
standing on the current head lifted into a check-runs
payload — and judges them through the one judge
(`gameright.core.statusprjudge`), so the serve's
verdict cannot differ from the handed-read form's by
door. The landing half rides the same composition: a
merged movement dispatches to the judge's landing
verdict, and a named closing issue's state reads from
the layer's issue movements.

The read is bounded by the head's own establishment:
gathering scans backward from the record's head and
stops at the movement that established the head under
judgement (or at the PR's opening), since no
settlement for that head can stand earlier. Two
states are the composition's own, because the layer
states them positively: a head with no settlement in
the record reads **unsettled** — the wait is the
verdict — and a PR the layer carries no movement
for reads **unknown**, never a silent green; the
unknown is the read's one unbounded case, since
saying nothing stands requires reading to the
record's start. A movement derived before the refs
carried the verdict's facts reads as no record, never
as a fabricated one. The route is public like the
feed; a repo standing under the deployment's privacy
marks is refused whole, the verdict's lines being the
repo's content in derived form. Two remainders stand
named on the card's face, not built: the poll path's
`ci.green` carries the rollup word only and no run
set, so the composition does not read it; and a
same-verdict re-settlement on one head collapses to
the first recorded settlement under the layer's
dedupe discipline, as `ci.red`'s does — a re-run flip
lands, a same-colour re-run does not re-record.
