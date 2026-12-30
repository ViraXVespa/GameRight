# The Resource Monitor: one resource queue system (GR #1726)

Status: current plan
Read when: signal — The Resource Monitor: one resource queue system (GR #1726)

The third ingress of the design of record (GR #1721) is the
Resource Monitor: the configurable GameRight monitor for the
resources the signal chain tracks — in the Author's words,
"both the CPU and GPU queues should be the same general
design, so they should both be separate config entries in a
single resoure queue system in GameRight" ("resoure" as
transmitted). The system stands in `gameright.signal.resourcequeue`,
and it replaces the built state the series superseded: the
GPU queue journaled by an outside poller deriving its
lifecycle from its files after the fact, and the heavy-CPU
queue standing in a house system that wrote nothing to the
journal at all.

**One design, resources as entries.** A queue config (a JSON
document; the package ships the house's two entries in
`data/resource-queues.json`) declares each resource as an
entry: its name, its state directory, its cap (one by
default), its enforcement setting, the job classes it
accepts, and the layer its lifecycle is carried into.
The GPU resource and the heavy-CPU resource are two entries
of the one design; nothing in the engine knows either one's
name. The design itself is the two house queues' shared
shape, adopted: **submit / wait / status** over one JSON
record per job (the record is the cross-seat truth), job ids
of the form `YYYYMMDD-HHMMSS-slug-rand4`, a runner that
admits queued jobs under the cap while every job's execution
is a detached executor that writes its own record, and
wait's exit codes in the laptop queue's discipline (0
succeeded; the job's own code, or 1, on failure; 3 refused;
2 on a timed-out or unknown wait).

**Ready-to-run is the price of entry.** A submission carries
its whole payload — its command, its declared class, its
working directory — or the submit refuses it in plain words
naming the bad value or the missing piece; preparation is
not work that happens at the queue's head. Admission is by
explicit declaration only: a job names its class, the entry's
config names the classes it accepts, and whether each counts
against the cap stands in the config as data — the gate class
is the standing specimen, a class the config marks
non-counting, admitted the moment the runner sees it and
never waiting behind a capped tenant. Admission order is
priority, then submission order; at the default priority the
order is strict FIFO. Each entry's setting stands on its
status face in both positions: with enforcement off, a
submitted job is still recorded — its record stamps the
mode — and runs at once; an entry whose declared enforcement
is neither on nor off refuses submits, never silently
defaults.

**The carriage is the system's own.** A queue standing in
this system records its lifecycle in the layer as it moves — `resource.job_queued`,
`resource.job_started`, `resource.job_finished`, `resource.job_failed`,
`resource.job_refused`, ingress `resource-monitor` — instead of
an outside poller deriving the same movements later. The
queue's records remain its operational truth (a queue is its
resource's guard). The journal carriage that once carried
the lifecycle into a journal — stamped on the job's record
when it failed — is retired (GR #2212, 2026-12-27), with
the monitor's fold over the journal's events
(`gameright.signal.resourcemonitor`, the queue-monitor
command): the queue's reads stand on its own
records, through `queue-status` and the runner's status
face. The commands stand in the signal group:
`queue-resources`, `queue-submit`, `queue-status`, `queue-wait`,
and `queue-run` (one runner pass; `--serve` keeps it standing).

What this build does not do, named: the standing house
queues are not cut over — the laptop queue and the heavy-job
queue keep running their own machinery, and the GPU queue
adapter above remains the read path for the laptop queue's
movements until a cutover is commissioned as its own act.
The shipped entries declare no layer; a deployment's own
config names the layer its queues are carried into.

**The heavy-CPU leg (GR #2047).** The domain layer's
carriage of the queues' movements — `resource_queue`'s
rows, landed by the domain serve through
`resource_transition` — stood carrying the GPU
queue alone, because only the GPU queue had a reader. The
heavy-CPU queue's leg now stands in the GPU leg's form:
`gameright.signal.heavy_adapter` diffs the heavy queue's
own records (one JSON record per job in its state
directory) under the GPU adapter's discipline — the first
poll primes silently, a job first seen done completes its
chain, a failed read is unknown and never idle — and the
queue poller runs it in the same cycle, through the same
outbox, as the GPU adapter. The serve routes `heavy.job_*`
publications to the heavy-cpu queue's rows beside the GPU
queue's, each row carrying the class its record declares.
With both queues' rows standing, the heavy-job-overrun
standing condition's derivation — a started heavy-cpu row
past its class's bound — has the ground it was written
against. The heavy queue's submit refusals write no
record, so no refused row is derived from its records;
a spilled job stands non-terminal in the read until its
record reaches its terminal through the spill result,
exactly as its own queue reads it.

**The composition's one form (GR #2470, struck whole
GR #2482).** A queue publication carries its job in the
one nested form both queues publish — the job's declared
kind, its submitter, its submit's own stamp — and the
serve composes the row from the job alone. A publication
carrying no job is refused at composition, named in the
answer (`resource.no_job`), writing nothing: no row is
composed from an event's flat refs, and no empty kind is
carried into the checked table. The crossing form that
composed the job from a job-less event's worker and flat
refs stood for the held outbox's flat population (GR
#2470) and was struck when that population stood drained;
the rows it landed stand as written history, untouched.

**The sampling leg (GR #2788).** The Monitor also
samples the host it runs on — the leg its name always
implied and the queue system never carried. The CPU
Audit (GR #2711) found the layer holding no load
figure for any machine, so a change's effect on this
VM's CPU stood unanswerable; the leg is the priced
smallest form that makes the next change's effect
readable. A supervised runner in the VM deployment,
in the Surface Monitor runner's shape, samples every
sixty seconds into the sibling table `host_samples`:
the host's three load averages (the one line
`/proc/loadavg` carries) and the standing workers
count at the same moment, so each row prices its own
traffic. Every row carries the machine's boot stamp,
so a VM replacement bounds one machine's span inside
the series instead of silently mixing two machines'
loads into one day. The read is `gameright signal
host-load`: per working day, the fifteen-minute
load's median and p90, the shares of the day over
the saturation line (1.5 — this VM's shared CPUs)
and inside the crisis band (9.0 — where every crisis
spot read the house holds stood), against the
standing workers the same rows carry. The table's
retention stands under GR #1760's open history
question, as the samples series' does; at one row
a minute the table grows 1,440 rows a day.
