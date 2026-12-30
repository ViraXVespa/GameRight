## The judging install: every verdict names its install

A check verdict is only as good as the install that produced it,
and installs differ — a prescribed venv, a working install, CI's
latest-always can stand on different versions with different
registries. So every prove-group verdict carries its judging
install on its RESULT line — `judged_by` (the distribution that
provides the check's handler module), `judge_version`, and
`judge_via` (`installed`: the distribution's recorded files carry
the module; `editable`: its `direct_url` names the source checkout
the module was imported from) — derived at run time from the
running interpreter's installed distribution metadata, never from
a string the caller supplies. The floor is nameability plus
coverage, not a minimum version: an older install that names
itself and carries the surface judges legitimately, beside CI's
latest-always. Code no installed distribution carries — a bare
source tree on `PYTHONPATH`, a broken install — issues no verdict
at all: the gate refuses in plain words before the check runs
(`RESULT FAIL error=judge-unnamed`), so no PASS can be minted by
code nobody can name. The doc roadmap check — the verdict
DepthDriver's `tools/roadmap_check.py` wrapper locates an install
to consume — carries the same gate in its handler. The group's
`about` listing judges nothing and is not gated. The machinery is
`gameright.core.judge` (issue #515).

A named judge can still stand behind the tree it judges: an
install built from a checkout (the land-and-review form records
the checkout as the distribution's `direct_url` source) judges a
newer tree with yesterday's readers, and a reader-format landing
— a new ruleset setting, a new baseline form — turns that lag
into a misjudgement that reads as a defect in the tree. So the
baselines read weighs its judge's currency and carries it on its
RESULT line (issue #1761): `judge_currency` — `current` (the
source head is the tree's head, or ahead of it; the readers read
older declarations by design), `stale` (the source head stands
behind the tree's head on the tree's own line), or `unknown`
(either head unreadable, or the two on lines neither contains —
provenance the read cannot establish is named, never silently
weighed as current) — with `judge_source_head` and `tree_head`
carried where the heads can be read. Where the tree stands in
another repo than the judge's source — the composition's
chaining step judging a DepthDriver tree with the deployment's
GameRight install is the standing case — the tree's history
cannot weigh the judge at all, and the currency is weighed on
the judge's own line instead (issue #2876): `foreign-current`
(the source head stands at its own repo's standing head, or
ahead of it) or `foreign-stale` (behind it), the standing head
read from the source checkout's remote-tracking refs — the
upstream of the branch the checkout stands on, else its
`origin/HEAD` — and carried as `judge_standing_head`. The read
reaches no network: the standing head stands at the checkout's
last fetch, which for a deployment checkout is its updater's
cycle and for any checkout is its own refresh act's standing.
A foreign weighing whose standing head cannot be read, or whose
checkout has diverged from its own line, stands `unknown` as
before. A stale read's member verdicts stand exactly as
measured, and the line after them names the finding the
instrument's, not the tree's: a consumer weighing the read —
the size-sweep trigger is the standing one — treats a stale
verdict as an instrument finding and never fires a baseline
defect on a stale judge's word. A foreign-stale read's line
names the same finding in the foreign form's own words. The
cure for a stale judge is the refresh: reinstall the judge from
its source checkout at that checkout's current head.
