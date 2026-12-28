## The merge verdict: the file form

The reads are the connector's, saved as files — the
connector call is the caller's, and the command judges
what it is handed. Check state is one read: the GitHub
connector's `pull_request_read` method `get_check_runs`
for the PR (`--check-runs <file>`), beside the same
connector's read of the pull request itself
(`--pr-read <file>`). A read saved straight from the
connector's CLI judges the same as the bare payload —
the envelope is unwrapped one level. The legacy
combined-status route stands refused on this surface,
as it stood in the skill: its payload shape (a `state`
and a `statuses` list, no `check_runs`) is refused on
its face, with the artifact named — total_count 0 /
"pending" forever is an instrument artifact, never
evidence about a PR. An unreadable or misshapen read
refuses in plain words; no verdict is fabricated over
a read the command cannot parse.

The derivation is the skill's fixed rules, unchanged.
Runs repeat across pushes: dedupe by name keeping the
latest `started_at`, and read every run standing in
the newest cluster — two workflow families can carry
one name in the same second. Only settled runs count
as verdicts; a run in progress, including the glitch
shape (a conclusion standing on an uncompleted
status), is a wait, not a colour. An empty read is not
a state: it concludes nothing — unless the PR read
explains it, zero runs beside a conflicting PR being
the conflict's own shape, named as one. Mergeability
is stated as its own half, never folded into the
check colour: the verdict is the conjunction, settled
green AND mergeable, or NOT MERGEABLE with every
reason named — red (the failing runs named),
unsettled, conflicting, draft, or an unread half,
which certifies nothing.

On a red verdict the console also names why (issue
#1842), on its own line beside the per-check table.
For each failing judged check — a settled run whose
conclusion is not success, skipped, or neutral — the
line carries the check's name, its conclusion, and
the fail reason the source read states. The file
form reads that reason from the handed check-runs
payload and does not fetch another page: the run's
output title and summary, then its failure and
warning annotations, and where those are absent a
short tail of the run's output text. A run whose
payload carries none of those states an explicit
reason-unavailable line. The lines print only when
the verdict's state is red. A green verdict, an
unsettled read, an empty read, a partial read, a
conflict, and a draft print none, and the verdict's
own rules are unchanged.

Every run in the payload is accounted for (issue
#898). The lift from the raw payload is an explicit
projection, and a run it cannot attribute is named
on the verdict as a loss, with its reason: a record
that is not a check-run object, or carries no name,
is misshapen; a run carrying a head that is not the
PR read's head is a head mismatch — evidence about
another head, neither judged as this one's nor
dropped in silence (the lifted `head_sha` is spent
on this attribution); a run with no readable
`started_at` the cluster rule cannot place beside
the stamped runs of its name is unseparable. A
superseded run is no loss — its cluster's standing
run represents it, by the dedupe rule above. A
verdict computed over losses states the partial
read on its face and does not certify: the state
reads `partial-read`, NOT MERGEABLE, with the
remedy (re-read the check state for the PR's head
and re-run) — the read never reads cleaner than
its evidence. The sweep's per-head read inherits
the accounting: a head whose runs could not be
attributed reads `partial`, never `empty`, so no
cure is named over an unattributed read.

The verdict also carries a body scan (issue #787)
over the PR read's own text — the body, and the
comments where the read carries them. Twice on the
pack programme a body stating an issue's
non-closure in prose closed that issue on merge:
GitHub's auto-close parser reads a closing keyword
beside an issue reference and cannot read the
negation around it. The scan applies the parser's
own grammar — a closing keyword (close, closes,
closed, fix, fixes, fixed, resolve, resolves,
resolved) beside a `#N` reference, in either order,
with nothing but whitespace between — and flags any
hit on the verdict as a named section, naming the
matched text and the issue it would close. The scan
flags; it does not block: a deliberate close is
legitimate, and the flag is its record. Where the
close is not intended, the convention's form is the
remedy — the standalone Refs line carries the
reference, and the prose states that the programme
continues with no closing keyword beside any issue
number. Where the read carries no body, the scan
states itself unrun rather than passing
silently. The scan never moves the verdict's state.

After the merge — which stays a `gh` act, the
connector's surface not covering it — the same
command judges the landing from fresh reads: a PR
read standing closed with a merge instant is the PR
merged, and with `--issue-read <file>` the closing
issue's state is judged beside it (standing open, it
names the remedy: auto-close can miss; close it by
hand, with the landing note). The remote branch's
deletion is no connector read's field; the verdict
names it as the one remaining read, taken through
`gh`. The command reads only; over MCP it classifies
as a **read**.

The refused-route guard moved with the payload
(issue #672, amended by #729): the skills store still
refuses any bundled skill that names the legacy read
except to refuse it, and now judges the new shape —
verify-and-merge must stand bundled, naming the
command and the canonical read, and the refusal with
its symptom must stand on the command's own surface,
so neither surface can retire it by deletion.
