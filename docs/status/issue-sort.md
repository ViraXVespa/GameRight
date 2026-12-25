## The board-organization actors: `gameright status issue-sort`, `gameright status issue-event` and `gameright status issue-route`

GameRight verifies board organization and renders
briefs; the actors APPLY the organization the checks
verify (issue #841) — the coupled successors to
DepthDriver's local `tools/issue_sort.py` and
`tools/route.py`. Every act is judged through the
shipped checks' own reads, so an actor can never
disagree with the gate about what an issue needs: an
act is taken only where a check would pass it, and
every act is named on the issue it touches. The
settings stand in `.github/issue-sort.yml` — `desks:`
(the board's desk vocabulary), `default_desk:`
(optional; there is no built-in default), and
`template_rows:` (a standing label → a row slug) — and
a malformed file refuses in plain words. A tree
carrying the settings file earns the generated
workflow from `setup ci`
(`.github/workflows/gameright-issue-sort.yml`: an
event job and an hourly sweep job under one
concurrency group). This tree does not carry it: its
board runs no `desk:` labels and its issues are born
organized by the desks' filing, so the surface stands
absent here.

`issue-sort` walks the repo's open issues and performs
the mechanical half of the birth rule, judging each
issue through rows-check's own read
(`statusrows.issue_entry`):

- **Row-cache reconciliation** — rows-check's
  mechanical remedies, applied on sight: a record
  standing without its label gets `row:<slug>`
  applied; a label disagreeing with the record is
  relabelled to the record (dropped where the record
  says `Row: none`); a multi-label issue is trimmed
  to the record's row. Only where the record's slug
  is declared in the board's own code-map vocabulary
  — an undeclared row is named on the issue, never
  labelled, since the check would still fail it. A
  board whose code-map cannot be read earns no row
  acts at all: the pass names the board unverified,
  as the check does.
- **Desk default** — where the settings declare a
  `default_desk` and no `desk:` label stands, it is
  applied and named as a default in the sort comment.
  Fill-only: the sorter never moves a standing desk
  label; routing moves those.
- **Namings** — one marker-carrying sort comment per
  sorted state names what only a person cures (a
  label with no record under it; an undeclared row; a
  multi-label issue with no record to trim to) and
  the **suggested row** where one derives — from the
  settings' template defaults keyed by a standing
  label, else from the code-map ownership of the files
  the body names. A suggestion, never the record.

`issue-event` is the same per-issue pass aimed by one
runner event: an issue opened or edited, or a comment
created (a comment can carry the record), gets the
pass; a bot's comment, a pull-request event and an
unhandled event perform no act, and the run's outcome
names the reason.

`issue-route` is the router — a desk-run act, not a
workflow actor. It selects a batch on the derived
axes: row (the record first, the cache label second;
a disagreement named as a stale cache, the derivation
winning), door (the tree's `design/routes.yaml`
join), state (the consolidated vocabulary derived
from the labels — buildable derived, never a label),
desk, needs. The membership prints first; only under
`--execute` does the route perform: the `/route`
statement in the claims grammar's form (marker
`gr-issue-route`) and the `desk:` label moved to the
destination, in the same act, the destination
validated against the settings' desk vocabulary where
one is declared. Exceptions and underived records
under a row selection are named, never silently
routed.

State lives on the board: the labels, and hidden
`gr-issue-sort` markers in the sorter's own comments
— only its own (bot) comments count as state. A
repeat pass over an unchanged issue posts nothing,
and `--dry-run` changes nothing at all. The commands
read and act through the GitHub API with the run's
token (`GITHUB_TOKEN`, else `GH_TOKEN`); the repo is
`--repo` or `GITHUB_REPOSITORY`. All three are
writes, and MCP classifies them so.
