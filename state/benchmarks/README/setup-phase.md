## The setup phase (a measured cost, per tier)

Adoption is real work, so the benchmark charges for it. For each tier, a
**setup agent** configures one pristine clone, and that session's token
usage (same source, summed by its `agent_id`) is recorded as the tier's
**setup cost** — a one-time cost per project. One setup session
per tier is the measurement; a campaign may decide a replicate
set for a line — the guard's 0.1.6 line ran three sessions per
tier (#190) — in which case every tier of that line runs the
same count, and the summary reports the median of the sessions
recorded.

**A setup stands.** A tier's setup is run once per subject per
GameRight version line, and the golden it produces is the starting
state for every later cell on that line: a campaign that finds a
subject's goldens already standing for the line it measures does
not re-run the setup — it runs its cells from the standing goldens,
and the setup rows already recorded are the setup costs it reports.
The results summary's per-subject setup lines name the versions
each subject's standing setups were recorded at. A re-setup — a new
line, or a yardstick correction — is a new measurement, decided and
recorded as one, never a silent preliminary to running cells. The
same rule covers the attrs battery's adopted tree: the adoption is
a standing starting state, not a step a campaign re-performs.
Standing is a property of the machine whose work area holds the
state (state/benchmarks/work/README.md): on any other machine every
golden reads as not standing, and the fresh-setup branch below
is the procedure — for attrs, whose adopted tree is standing
state with no re-performance, the battery simply does not run
on a machine where the tree does not stand.

**The install when a setup stands.** A campaign that does not
re-run a setup still needs its run's install, and the session
that would have made it is not in this run. The hub makes it, as
environment preparation: before the cells of a tier whose golden
stands, the hub installs into the run environment, from PyPI,
the version that produced that golden — the version the golden's
setup row records (the results summary's per-subject setup lines
name them). It is not a setup session: no setup cost is charged
and no setup row is recorded for it, and the recorded setup rows
remain the run's setup costs. If a run's tiers stand on different
versions — the guard's simple golden was produced at 0.1.6 and
its full golden at 0.2.5 — the hub installs the matching version
before each tier's cells; at any moment the run environment
holds the install of the tier being run. The same act covers a
battery with no setup of its own (a boot battery): the hub
installs the version the subject's record pins for the run.
Job cells still never install, whichever way the install was
made.

The setup agent receives **exactly the canonical copy/paste "Try it in
your game!" prompt** published with GameRight's adoption guide (README +
`docs/adopting` page) at the pinned GameRight version, plus the target repo
path — nothing more. No hub-side coaching, no extra instructions: the
measured setup is the one a real user gets. The tier (simple/full) is the
choice the canonical prompt itself offers, selected for the tier being
measured.

The session runs in the run's own environment, created for the run
(The install topology): the install the prompt has the session make
is the run's install, and the job cells inherit it on PATH — they
never make one of their own.

**The dispatch, exactly.** A setup dispatch is a composite, and its
form is prescribed so the measured input is determinate: the
canonical prompt text verbatim, then one final line of the form
`Target repo: <path>` carrying the target repo path, then — for a
full-tier setup only — one further final line containing only the
word `full`, the say-so the prompt's own step 3 requires. A
simple-tier dispatch has no third part. Nothing else is added,
prepended, or substituted. The hash recorded on the setup row
(`--prompt-sha256`) is the SHA-256 of the canonical prompt text
alone — the published text exactly as taken at the pinned version
— not of the composite dispatch: the path is this machine's
preparation and the say-so is the tier, and both are recorded in
their own fields (the tier as `--tier`), so two runs of the same
published prompt record the same hash on any machine. A subject's
setup document records its pinned version's prompt hash where it
is known, so a copy taken from any source (the release tag, the
current checkout) can be verified against the record before it is
dispatched: a copy that does not hash to the recorded value is not
the pinned text, and the release tag's text governs. A version's
text is obtained from that version's release tag in this repo —
the tag's `README.md` and `docs/adopting.md` (`git show
<tag>:README.md`, or the tag's tree where the repo is hosted).
For the first setup on a new line no recorded hash exists yet:
the copy is taken from the release tag itself, which needs no
verification against a record; its hash is computed from the
tag's text and recorded with the first setup row and in the
subject's setup-prompt document, and every later copy on that
line verifies against it. (In the results summary, "(current)"
labels the newest version the record holds for a subject or
arm — a statement about the record, not about which line is
published now.)
