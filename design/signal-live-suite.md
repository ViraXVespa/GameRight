# The live suite

Status: current plan
Read when: signal — The live suite (GR #3028)

The live suite is the signal system's verification act:
one continuous real-world scenario, run from a single
Surface on the live db through the standing routes,
exercising every NOTIFY interaction the chain carries —
each leg fired through the act that fires it in
production and verified at its outcome, where the
outcome lives. It is not a series of separate tests.
The legs are the scoping unit on a failure, never the
run's shape: a message dropped anywhere in the run is
the run's failure, and the run's account is its legs'
accounts, nothing vaguer.

**Its purposes are two, in the Author's order.** At a
surface type's initial setup, the suite is the setup
act: the surface runs the whole chain live through its
own ingress and egress drivers — the serve's signed
publish route under its own credential, its GitHub
egress and the ingress derivations that answer it, the
standing commands — and a surface type that cannot run
the chain through its own drivers is not set up. After
setup, the suite is the diagnostic: when a message gets
lost, the same legs re-run against the live db state
the loss at the leg that fails, in plain words. No
second diagnostic instrument stands beside it.

**The run's shape.** The run opens by censusing the
channels from the notices record itself — the layer's
standing set, read at the run, never hard-coded, so a
channel that joins the census joins the suite. Its
specimens are workers named in the suite's own form,
stood up through the ordinary seating write with their
assignment notation stated (GR #3026), so the signal
page shows them standing, moving, and finishing as the
legs run; the legs pace seconds apart, at a watchable
rate — the page's real-time motion is the suite's
report while it runs, and the printed account is its
record after. The suite writes nothing by hand that a
sender would not write; its assertions read the
standing records and the page's own /state. A failed
leg leaves its specimen standing with the failure
stated on it — the suite never sweeps its own
evidence. The cleanup leg is a leg: every specimen the
run stood is finished by the run's end, and the closing
account states the layer as it stood before the run,
or names what it could not close, in the open.

**The queue leg** carries the commission's hardest
shape: a specimen course taken under one protocol
instruction configuration exits at its phase boundary
stating the routing's next phase, and the worktree
queue's own cycle destroys the standing worker and
recreates the tree cut to the new role's declared set —
the finish and the fresh start both landing on the
page, the recreated worker's record carrying the new
configuration's assignment notation, the row stating
the new role, the cut equalling the role's declared
set. The change is read at its faces, never inferred
from the sequence.

**On a drop, the doctrine's cycle.** The run scopes —
in number and shape — to the problem area until the
drop reproduces (`--legs`); it files its own
mechanically written repro, carrying the suite's
required command line for reproduction, and enrolls in
its own notify for that issue's closure through the
wiring form, the suite's `wait` act standing on the
delivery. When the hole's card closes, the suite
re-runs scoped — the dropped step sequentially, the
real-use steps an actual scenario needs to reach it,
and every step the initial run left untested — then
whole. Any further drop repeats the cycle. A full
clean run is the suite's done condition: every usage
scenario covered, and through the suite every dropped
message findable.

**The run itself is watched work.** A run enrolls as
the worker it is named with — its started at its open,
its finished at its close — so a run that stops without
finishing stands as a silent worker the detection
reads, never as an instance of the hole the suite
exists to catch (GR #3031's class). Its record stands
in three places, each the standing form's own: the
printed account, the run log the wiring leg's PR lands
(the suite's runs.md, beside the suite), and the
statements its design and protocol legs leave on the
corpus's own pieces — this piece among them.

**Uniformity is the suite's subject.** The relays and
signals stand in one form across surface types — the
same chain, the same outcomes, whichever surface type
runs it — and the suite is the instrument that checks
the uniformity, surface type by surface type. A leg
that passes for one surface type and fails for another
has found a non-uniformity, a hole of the class the
suite files and repairs in its course.
