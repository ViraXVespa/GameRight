from __future__ import annotations
from dataclasses import dataclass, field
from .records import JobRecord, PRODUCTIVE, UNCLASSIFIED, VERIFICATION


SECTIONS = ("pending", "running", "done", "staged",
            "pending_cpu", "running_cpu", "chain_routes", "watch")


@dataclass
class QueueSnapshot:
    """The queue's state at one read, in the adapter's read model."""

    taken_at: float                                # our clock (epoch)
    pending: dict = field(default_factory=dict)   # job id -> JobRecord
    running: dict = field(default_factory=dict)   # job id -> JobRecord
    done: dict = field(default_factory=dict)      # job id -> ResultRecord
    staged: dict = field(default_factory=dict)    # entry id -> StagedEntry
    jobs: dict = field(default_factory=dict)      # job id -> JobRecord (any set)
    # The CPU lane's folders and the chain-route declaration
    # record (GameRight #1326): read for the chain-stall
    # derivation — a chain entry's running set is both lanes',
    # and its claim stands only under a standing declaration.
    pending_cpu: dict = field(default_factory=dict)  # job id -> JobRecord
    running_cpu: dict = field(default_factory=dict)  # job id -> JobRecord
    chain_routes: dict = field(default_factory=dict)  # route -> declaration
    # The resident verification watcher's own record (issue
    # #1251): the watch lock document the deployment's declared
    # watch surface reads, judged live host-side by the source —
    # {"live": bool, "pid": ..., "started": ..., "activity":
    # {...} | None} — or None when no watch surface is declared
    # or read. The queue's folders never carry the watcher's
    # tenancy; this record is where it stands.
    watch: dict | None = None
    # Per-section read integrity: False names a section this read
    # could not read whole (never silently an empty section).
    sections_ok: dict = field(
        default_factory=lambda: {name: True for name in SECTIONS})


@dataclass(frozen=True)
class QueueConfig:
    """The deployment's declared facts about its queue.

    Everything here names a fact of one deployment — its queue
    host, its queue directory, which coordinator owns which
    repo's queue work, which run shapes mean verification — so
    the shipped defaults carry none of it: an unconfigured
    deployment gets the mechanism with no deployment's facts
    baked in, and declares its own in this shape.

    host / queue_dir / ssh_config: where the live source reads
    (the queue machine's SSH host, the queue directory on it,
    and the reading machine's ssh client config; empty
    ssh_config means ssh's own default). A live source with no
    host or queue_dir declared cannot read and fails as a read
    error — the queue's state is UNKNOWN, never idle.

    queue_repo / sub_contacts: the repo this queue's tenant
    events belong to, and the repo -> coordinator mapping the
    envelope's sub_contact field carries. A repo absent from
    the map carries no sub_contact.

    staged_surface: the name the events give the queue's staged
    registry (their queue_surface ref). The default names the
    mechanism — the dispatch registry; a deployment whose
    staging component has its own name declares it.

    verification_markers: (kind, opening-arg) pairs naming the
    run shapes this deployment counts as verification work, for
    the class fallback in classify_job. Empty ships: no run
    shape is verification by convention until a deployment
    declares its markers.

    staging_owner: the desk that owns staging the next job for
    this queue's channel, as the deployment declares it (this
    house derives it from its standing staffing record — the
    desk holding the channel's pool). The tenant-idle event and
    the job terminal events carry it in their refs, so the
    critical none-staged signal names its owner from the
    record, never from a hardcoded name. Empty ships: no
    deployment's owner is baked in, and the events carry none.

    watch_lock_path: the queue host's path of the resident
    verification watcher's lock record — the record the
    watcher's own status read judges: the holder's pid, its
    process start, and its present activity. The watcher's
    tenancy never enters the queue's folders (it runs beside
    the queue), so this record is the surface the adapter's
    verification-only condition reads the watcher from. The
    live source reads it in its own read, apart from the
    queue read: the queue read's script stands at the host's
    command-line budget, and the watch block that first rode
    inside it crossed that budget and failed the read whole
    (GR #1251's deployment act, 2026-12-19). Empty ships: no
    watcher surface is read.
    """

    host: str = ""
    queue_dir: str = ""
    ssh_config: str = ""
    queue_repo: str = ""
    sub_contacts: dict = field(default_factory=dict)
    staged_surface: str = "dispatch-registry"
    verification_markers: tuple = ()
    staging_owner: str = ""
    watch_lock_path: str = ""

    @property
    def staged_surface_prose(self) -> str:
        """The staged surface's name in summary prose."""
        return self.staged_surface.replace("-", " ")


def classify_job(job: JobRecord, config: QueueConfig | None = None) -> str:
    """A job's purpose class: productive / verification / unclassified.

    The derivation stated in the adapter's docstring
    (queue_adapter.py): an explicit ``job_class`` field on the
    record wins; a run matching one of the deployment's declared
    verification markers (config.verification_markers — a job
    kind and the arg its args open with) is verification; an
    issue-linked job is productive; anything else is
    unclassified, never silently productive.
    """
    declared = job.raw.get("job_class")
    if declared in (PRODUCTIVE, VERIFICATION):
        return declared
    markers = (config or QueueConfig()).verification_markers
    if job.args:
        for kind, opening in markers:
            if job.kind == kind and job.args[0] == opening:
                return VERIFICATION
    if job.issue:
        return PRODUCTIVE
    return UNCLASSIFIED
