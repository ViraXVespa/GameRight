bump: minor
ship: yes
kind: fixed

The signal layer's verdict-lag cure now stands in a
cycle that runs (GR #2926). GR #2535's cure for a
settled-green pull-request row standing open past
the lag bound — re-read the pull request live once
and land the board's record through the guarded
upsert — hung on the serve's verdict composition
alone, and a pull request whose landing is the last
thing that happens to it gets no further verdict
read: PR #2916 merged four seconds after its prove
check completed, its row stood open for fifty-two
minutes behind a lost delivery, and a
pr-green-unlanded wake fired at a desk for a record
the layer could have cured itself. The landing
consumer's cycle now carries the cure at the point
the serve's cure judges it: a judged-green row past
the read layer's lag bound is re-read live once in
the cycle's execution phase and the record landed
through the same guarded write, in the cure's own
transaction; a row the cured record no longer
stands open is counted in the cycle's result as a
cured standing and is never cranked, a deduped row
past the bound is cured the same way, and a failed
live read or a refused landing leaves the row
exactly as it stood — the cure degrades to the
record's own word, never a fabricated one. The
serve's verdict-path cure stands as it was, beside
this one.
