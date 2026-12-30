"""The Muse surface's standing store, read by observation
(GR #2009): the agents folder the current runtime writes,
and the derivation the Surface Monitor states over it.

The store the Muse driver was built on — session
transcripts under ``agent-<agent_id>/sessions/`` — is the
previous runtime generation's: the current runtime writes
no transcripts to any folder on this machine (the proof
record stands on GR #2009's face). What it writes is the
agents folder: one directory per agent, named by the
agent's own id, holding the artifacts of the agent's acts
as they happen —

- ``exec-logs/proc_<id>.log``: a backgrounded exec
  session's output, appended live while its process runs.
  The file's birth is the exec's start; its text is the
  output and nothing else — no tool name, no stamp inside.
- ``tool-output/<tool>-call_<id>.<ext>``: a tool result's
  snapshot, written when the result overflows its inline
  bound. The tool's qualified name and the call's id stand
  in the filename; the file's mtime is the call's
  completion.

The derivation over this store states what those records
carry, and no more. It is the Monitor's second derivation
(the first, ``surfacemonitor``, stands for stores that
carry session transcripts, Grok CLI's among them), and
it lands through the same domain sink, so a movement
either derivation states lands as the same
``surface_observations`` row.

Derived, on the feed's own ground:

- **activity** — each artifact write is an observed act
  of its worker: a proc log's growth (the worker ran an
  exec; the new bytes are its output), a tool-output
  snapshot's arrival (the named tool's call completed).
  The summary is the reader screen's discipline over what
  the feed carries — the tool's name, and a screened
  digest of the first substantive line, the withholding
  stated where the screen withholds. The stamp is the
  write's mtime, the moment the act landed in the record.
  The supply is partial by the feed's nature: a call that
  neither backgrounds an exec nor overflows writes
  nothing here, and the design statement says so.
- **screen** — the worker's newest artifact write states
  its current act, as the transcript derivation's newest
  own call states its screen.

Derived beside them, on the feed's own ground, since
GR #2168 — the lifecycle this store states no event
for, derived and named as derivation (the envelope's
third provenance, ``derived``, beside ``observed`` and
``reported``):

- **started** — a worker's first recorded act: the
  earliest artifact write the reader states for it.
  This feed states acts, not births — a directory's
  first artifact postdates its worker's birth by an
  unbounded gap, and the movement claims the act, not
  the birth: its stamp is the write's own, its ground
  stated in its record. It carries no label, no
  lineage, no issue reference — the feed states none —
  and a worker the feed never states (a seat that
  neither backgrounds an exec nor overflows a result,
  start to end) carries no started here at all: the
  supply is partial by the feed's nature, as the
  activity supply already states.
- **finished** — the design's own death-detection
  terms (GR #1365's weighing, the domain layer's stale
  age) applied over the feed: a worker whose last
  recorded act stands more than the stale age behind
  the feed's head — the newest write the census
  states, the record's own head, never the wall
  clock — shows no sign of life, and derives a finish
  at its last act's moment, its ground stated in its
  record. The species of end is not stated: the feed
  cannot tell a completion from a silence from a
  lapse, and the movement claims none. A write landing
  after a derived finish derives a fresh started —
  the worker stands again — so the record carries the
  inference and its correction both, named, exactly
  as the domain's stale mark un-ages on a new
  movement. Finishes derive on whole-root reads, where
  the head stands known; a still house ages nothing,
  by the same construction. The one finish-adjacent
  trace the feed carries — a child's report file in
  its parent's ``subagent-output/``, in a handful of
  directories, with no status and no stamp of its
  own — stands refused: a finish read from a worker's
  own report is the reported path, not this
  derivation's ground.

A worker this derivation observes stands ``observed``
in the standing view until a lifecycle row stands for
it; with one, the view reads its lifecycle off the
newest such row, as it does for the transcript
derivation's workers.

Since GR #2785 the derivation reads a second leg beside
this store — the runtime leg (``runtimeleg``): the
runtime's own agent records, joined by agent id. A row
is created with its lifecycle binding — the agent id,
and the process anchor the creation read states (the
seat's newest exec instance, refreshed at each movement
read) — and on whole-root cycles a worker whose session
stands terminal in the runtime's record closes on that
record, with its moment, ahead of the stale-age
derivation. The leg's schema check is
deployment-triggered and its failure is the leg's named
silence, carried on the monitor as it is read; while
the leg stands down it closes nothing.

The cycle carries a second derivation beside the
feed's own (GR #2883): the enrolment pass — the
registry baseline and the standing stores' moments
(``domainenrolment``), run through the monitor's sink
at each cycle's close, its failure stated in the
runner's log with the cycle standing.

The wake is GR #1723's settled form: the watchdog
package's filesystem events as the accelerator (the
``watch`` extra), the kept cursor as the truth, a slow
backstop cycle covering event loss and restart, and the
first cycle a silent baseline, as every adapter's is.
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from .envelope import make_event
from .runtime_source import presence_key
from .statevocabulary import STALE_AGE_SECONDS
from .surfacemonitor.digests import _TYPE_ORDER, _screen_digest

__all__ = [
    "AgentFeedMonitor",
    "AgentFeedReader",
    "FeedMonitorRunner",
    "accelerator_standing",
    "find_anchor_pid",
    "run_feed_monitor",
]


def find_anchor_pid(log_path) -> int | None:
    """The standing process behind one exec session, read
    from the process table (GR #2785's anchor leg): the
    exec's own process holds its proc log open, so the
    log's path among a process's open files is the join
    from the table to the seat's newest exec instance.
    None where no process holds it — the anchor's tree
    stands empty."""
    target = str(log_path)
    try:
        entries = os.listdir("/proc")
    except OSError:
        return None
    for entry in entries:
        if not entry.isdigit():
            continue
        fd_dir = Path("/proc") / entry / "fd"
        try:
            fds = os.listdir(fd_dir)
        except OSError:
            continue
        for fd in fds:
            try:
                if os.readlink(fd_dir / fd) == target:
                    return int(entry)
            except OSError:
                continue
    return None

#: The tool name a proc log's activity states: the surface
#: a backgrounded exec session's output is an act of.
EXEC_TOOL = "muse.exec"

#: The digest reads a write's head: the reader screen
#: takes the first substantive line, and no digest needs
#: the ground past this cap to find it.
_DIGEST_CAP_BYTES = 65536

_LOG_DIR = "exec-logs"
_OUTPUT_DIR = "tool-output"


def _first_substantive_line(text: str) -> str:
    for raw in text.splitlines():
        line = raw.strip()
        if line:
            return line
    return ""


def _write_summary(name: str, text: str) -> str:
    """The readable line one artifact write states, in the
    reader screen's sentence shapes (the transcript
    derivation's own): the tool's name and its screened
    digest; the withholding stated where the screen trips
    on a line that stands; the name alone where the write
    carries no substantive line to digest."""
    if not _first_substantive_line(text):
        return name
    digest = _screen_digest(text)
    if not digest:
        return f"{name} — detail withheld by the reader screen"
    return f"{name}: {digest}"


def _tool_of(filename: str) -> str:
    """The tool a tool-output snapshot's filename names:
    ``<tool>-call_<id>.<ext>`` — everything before the
    call marker; a filename without the marker states its
    whole stem."""
    stem = filename.rsplit(".", 1)[0] if "." in filename else filename
    marker = stem.rfind("-call_")
    if marker > 0:
        return stem[:marker]
    return stem


class AgentFeedReader:
    """The agents folder's incremental read: a census of
    the root's per-agent directories, tailing each proc
    log past a per-file byte cursor and taking each
    tool-output snapshot once. The cursor is
    ``{"logs": {relpath: byte offset}, "outputs":
    {relpath: mtime}}`` — JSON-shaped, the state a process
    persists beside its deployment and hands back at
    start, so a restart resumes where it stopped.

    A read may name the paths it answers for (the wake's
    paths, on an accelerated cycle): the census then
    covers those files alone. An unnamed read covers the
    whole root — the backstop's reconciliation, and the
    only read that discovers agents the events missed.
    """

    def __init__(self, root):
        self.root = Path(root)

    # -- the census --

    def _agent_dirs(self):
        if not self.root.is_dir():
            return []
        return sorted(
            entry for entry in self.root.iterdir() if entry.is_dir())

    def _files_of(self, agent_dir):
        """(form, path) for every record file standing in
        one agent's directory, in the feed's two forms."""
        found = []
        logs = agent_dir / _LOG_DIR
        if logs.is_dir():
            for path in sorted(logs.glob("*.log")):
                found.append(("exec", path))
        outputs = agent_dir / _OUTPUT_DIR
        if outputs.is_dir():
            for path in sorted(outputs.iterdir()):
                if path.is_file():
                    found.append(("output", path))
        return found

    def _read_log(self, agent, path, rel, offset, writes):
        try:
            size = path.stat().st_size
            mtime = path.stat().st_mtime
        except OSError:
            return offset
        if size < offset:
            offset = 0  # a replaced file: its ranges key
            # anew, and the sink's conflict rule lands each
            # once, as the transcript driver's shrink rule
            # states for its store
        if size == offset:
            return offset
        try:
            with path.open("rb") as handle:
                handle.seek(offset)
                head = handle.read(_DIGEST_CAP_BYTES)
        except OSError:
            return offset
        writes.append({
            "agent": agent, "form": "exec", "rel": rel,
            "seq": f"{rel}@{offset}-{size}",
            "at": mtime,
            "text": head.decode("utf-8", "replace"),
        })
        return size

    def _read_output(self, agent, path, rel, writes):
        try:
            mtime = path.stat().st_mtime
            with path.open("rb") as handle:
                head = handle.read(_DIGEST_CAP_BYTES)
        except OSError:
            return None
        writes.append({
            "agent": agent, "form": "output", "rel": rel,
            "seq": rel,
            "at": mtime,
            "tool": _tool_of(path.name),
            "text": head.decode("utf-8", "replace"),
        })
        return mtime

    def census(self):
        """Each standing agent's first and last stated
        write stamps, by stat alone: ``{agent: (first,
        last)}`` over the agent's record files, an agent
        with no record file absent. The lifecycle
        derivation's ground where the kept cursor has
        already consumed a worker's writes — the upgrade
        stand, a restart over standing ground: the
        stamps the feed states for the worker, read
        without consuming a byte of content."""
        found = {}
        for agent_dir in self._agent_dirs():
            stamps = []
            for _form, path in self._files_of(agent_dir):
                try:
                    stamps.append(path.stat().st_mtime)
                except OSError:
                    continue
            if stamps:
                found[agent_dir.name] = (min(stamps), max(stamps))
        return found

    def read(self, cursor, only=None):
        """The writes standing past the cursor. ``only``,
        where given, is a set of root-relative paths the
        read answers for; every other standing file waits
        for a fuller read, its cursor untouched."""
        cursor = {
            "logs": dict((cursor or {}).get("logs") or {}),
            "outputs": dict((cursor or {}).get("outputs") or {}),
        }
        writes = []
        if only is None:
            agents = [(d.name, d) for d in self._agent_dirs()]
        else:
            named = {}
            for rel in only:
                parts = Path(rel).parts
                if len(parts) >= 2:
                    named.setdefault(parts[0], None)
            agents = [(name, self.root / name) for name in sorted(named)]
        for agent, agent_dir in agents:
            if not agent_dir.is_dir():
                continue
            for form, path in self._files_of(agent_dir):
                rel = str(path.relative_to(self.root))
                if only is not None and rel not in only:
                    continue
                if form == "exec":
                    offset = int(cursor["logs"].get(rel, 0))
                    cursor["logs"][rel] = self._read_log(
                        agent, path, rel, offset, writes)
                else:
                    if rel in cursor["outputs"]:
                        continue
                    seen = self._read_output(agent, path, rel, writes)
                    if seen is not None:
                        cursor["outputs"][rel] = seen
        writes.sort(key=lambda w: (w["at"], w["rel"]))
        return writes, cursor


class AgentFeedMonitor:
    """The Monitor's derivation over the agents folder
    (GR #2009; the lifecycle since GR #2168): artifact
    writes in, activity and screen movements out, and
    the lifecycle the feed states no event for — a
    started at a worker's first recorded act, a finish
    derived under the design's death-detection terms —
    through any sink carrying ``append(event)``, the
    domain sink in the deployment form. The first poll
    is the silent baseline, as every adapter's is:
    standing writes mark derived and land nothing;
    movement is what changes after it. Within one
    process a movement derives once (the derived keys
    are the derivation's scaffolding); across processes
    the sink's idempotent landing on the source key is
    the backstop, so a restart re-deriving a standing
    screen lands it once. The lifecycle scaffolding —
    each worker's first and last stated writes, and
    the lifecycle derived over them — persists in the
    kept frontier beside the reader cursor, so a
    restart resumes it whole."""

    name = "agentfeed"

    def __init__(self, reader=None, *, root=None, sub_contacts=None,
                 sink=None, cursor=None, runtime_leg=None,
                 anchor_pid_of=None):
        if reader is None:
            reader = AgentFeedReader(root)
        self.reader = reader
        self.sub_contacts = dict(sub_contacts or {})
        self.sink = sink
        # The runtime leg (GR #2785): the second reader leg,
        # joined by agent id; None where a deployment has
        # not stood one, and the derivation then carries
        # the filesystem leg alone, as it stood before.
        self.runtime_leg = runtime_leg
        self._anchor_pid_of = anchor_pid_of or find_anchor_pid
        # The leg's named silence as the last cycle read
        # it — the picture's statement that the leg is
        # down, carried beside the derivation.
        self.last_leg_silence: str | None = None
        self._agents: dict[str, dict] = {}
        if cursor:
            cursor = dict(cursor)
            for agent, state in (cursor.pop("agents", None)
                                 or {}).items():
                self._agents[agent] = {
                    "first": float(state["first"]),
                    "last": float(state["last"]),
                    "opened": bool(state.get("opened")),
                    "finished": bool(state.get("finished")),
                    "anchor": state.get("anchor"),
                }
            self._cursor = cursor or None
        else:
            self._cursor = None
        self._baseline = False
        self._derived: set[str] = set()
        self._screens: dict[str, str] = {}
        # The lineage pairs last handed to the sink's
        # reconcile (GR #2825): the reconcile re-runs
        # when the resolution moves, not per cycle.
        self._lineage_handed: dict = {}
        # The cycle's lineage roots, read once per poll
        # (GR #2825): agent id to its chain's root, over
        # the runtime leg's verified population.
        self._roots: dict = {}

    def runtime_leg_standing(self) -> str | None:
        """The runtime leg's named silence where it stands
        down; None where it stands, or where no leg does."""
        if self.runtime_leg is None:
            return None
        self.last_leg_silence = self.runtime_leg.standing()
        return self.last_leg_silence

    # -- the kept frontier --

    def frontier(self):
        """The state this derivation keeps: the reader
        cursor, and beside it the lifecycle scaffolding
        (each worker's first and last stated writes and
        the lifecycle derived over them) — the whole of
        it persisted beside the deployment and handed
        back at start."""
        frontier = dict(self._cursor) if self._cursor else {
            "logs": {}, "outputs": {}}
        frontier["agents"] = {
            agent: dict(state)
            for agent, state in self._agents.items()}
        return frontier

    # -- the derivation --

    def _lineage_roots(self) -> dict:
        """The lineage's roots over the leg's verified
        population, read once for the cycle (GR #2825):
        agent id to the highest ancestor its record's
        chain names. An empty map where no leg stands,
        the leg stands down, or the population states
        no lineage — the derivation then keys on the
        agent itself, as it stood before the cure."""
        if self.runtime_leg is None:
            return {}
        records = self._runtime_records()
        if not records or self.last_leg_silence is not None:
            return {}
        return {
            agent: self.runtime_leg.root_of(agent, records)
            for agent in records}

    def _desk_of(self, agent: str) -> str:
        """The desk a worker's movements state (GR
        #2825): the deployment's declared name for the
        root of the agent's lineage — the runtime leg's
        walk over the records' parent fields — or the
        root's presence key where no declaration names
        it: the transcript source's standing form (GR
        #1323), carried by the feed that replaced it.
        Before this cure the map keyed on the agent
        itself and the fallback was the agent's own key,
        so a seat stated itself as its desk and stood
        parentless in the layer whatever dispatched it.
        Where no leg stands, or the leg states no record
        for the agent, the agent is its own root, as it
        stood before."""
        root = self._roots.get(agent) or agent
        return self.sub_contacts.get(root) or presence_key(root)

    def _lineage_pairs(self) -> dict:
        """The desk resolution the lineage states, as
        (agent id, declared desk name) pairs for the
        sink's reconcile (GR #2825): every agent the
        leg's verified population names whose root the
        deployment's declaration names a desk for.
        Undeclared roots state no pair — their workers
        resolve in the read layer from the record, or
        stand in the conditions as the defect."""
        pairs = {}
        for agent, root in self._roots.items():
            desk = self.sub_contacts.get(root) if root else None
            if desk:
                pairs[agent] = desk
        return pairs

    def _reconcile_lineage(self) -> None:
        """The runtime-records reconcile that feeds
        parentage (GR #2825): on a whole-root cycle,
        hand the sink the lineage's resolved pairs, so a
        standing row under an agent's name takes the
        parent the lineage names even where no movement
        of its own will land again. The hand runs only
        where the pairs have moved since the last cycle
        — the reconcile is a standing feed, not a
        per-cycle write — and only to a sink that
        carries the act; a unit double has no layer
        behind it and states none."""
        reconcile = getattr(self.sink, "reconcile_worker_desks",
                            None)
        if reconcile is None:
            return
        pairs = self._lineage_pairs()
        if pairs == self._lineage_handed:
            return
        self._lineage_handed = pairs
        if pairs:
            reconcile(pairs)

    def _activity_key(self, agent: str, seq: str) -> str:
        return f"worker.activity|runtime:{agent}:activity:{seq}"

    def _screen_key(self, agent: str, seq: str) -> str:
        return f"worker.screen|runtime:{agent}:screen:{seq}"

    def _activity_event(self, write, now: float):
        agent = write["agent"]
        name = EXEC_TOOL if write["form"] == "exec" else write["tool"]
        summary = _write_summary(name, write["text"])
        return make_event(
            "worker.activity", occurred_at=write["at"],
            observed_at=now, provenance="observed",
            source_key=f"runtime:{agent}:activity:{write['seq']}",
            source_record={"worker": agent, "seq": write["seq"],
                           "summary": summary},
            ingress=self.name,
            sub_contact=self._desk_of(agent), worker=agent,
            refs={"parent": ""},
            summary=summary,
        ), summary

    def _screen_event(self, agent: str, seq: str, occurred: float,
                      summary: str, now: float):
        return make_event(
            "worker.screen", occurred_at=occurred,
            observed_at=now, provenance="observed",
            source_key=f"runtime:{agent}:screen:{seq}",
            source_record={"worker": agent, "seq": seq,
                           "summary": summary},
            ingress=self.name,
            sub_contact=self._desk_of(agent), worker=agent,
            refs={"screen_status": "standing", "parent": ""},
            summary=summary,
        )

    # -- the lifecycle scaffolding (GR #2168) --

    def _note_writes(self, writes):
        """Fold every stated write into the lifecycle
        scaffolding: a worker's first and last stated
        writes, kept across cycles. Returns the openings
        the writes state — ``(agent, stamp, returned)``
        for a worker whose first write these are, and
        for a worker standing finished-derived whose
        write states its return."""
        openings = []
        for write in writes:
            agent, at = write["agent"], write["at"]
            state = self._agents.get(agent)
            if state is None:
                self._agents[agent] = {
                    "first": at, "last": at,
                    "opened": False, "finished": False,
                    "anchor": None}
                openings.append((agent, at, False))
                state = self._agents[agent]
            else:
                state["first"] = min(state["first"], at)
                state["last"] = max(state["last"], at)
                if state["finished"]:
                    state["finished"] = False
                    openings.append((agent, at, True))
            if write["form"] == "exec":
                state["anchor"] = self._anchor_of(write)
        return openings

    def _anchor_of(self, write) -> dict:
        """The process anchor a movement read states
        (GR #2785): the seat's newest exec instance — its
        session, named by its proc log's filename; the log
        itself; and the standing process the table joins
        to it, where one holds the log open. Recorded at
        the row's creation and refreshed at each movement
        read, as the design states."""
        name = Path(write["rel"]).name
        session = name.removeprefix("proc_").removesuffix(".log")
        log_path = self.reader.root / write["rel"]
        return {"session": session, "log": write["rel"],
                "pid": self._anchor_pid_of(log_path),
                "at": write["at"]}

    def _seed_census(self):
        """Widen the scaffolding with the reader's
        census: the workers whose writes the kept
        cursor already consumed before this scaffolding
        stood (the upgrade stand over standing ground)
        enter with the first and last stamps the feed
        states for them."""
        for agent, (first, last) in \
                self.reader.census().items():
            state = self._agents.get(agent)
            if state is None:
                self._agents[agent] = {
                    "first": first, "last": last,
                    "opened": False, "finished": False,
                    "anchor": None}
            else:
                state["first"] = min(state["first"], first)
                state["last"] = max(state["last"], last)

    def _head(self):
        """The feed's head: the newest write the
        scaffolding states — the record's own latest
        movement, never the wall clock, as the design's
        stale age is weighed."""
        lasts = [s["last"] for s in self._agents.values()]
        return max(lasts) if lasts else None

    def _mark_baseline_lifecycle(self):
        """The baseline's lifecycle half: every standing
        worker's lifecycle marks as it stands — opened,
        and finished where its silence already passes
        the stale age behind the head — and none of it
        lands. Movement is what changes after it."""
        head = self._head()
        records = self._runtime_records()
        for agent, state in self._agents.items():
            state["opened"] = True
            record = records.get(agent)
            if record is not None and record.terminal:
                # Not marked, and nothing lands: the
                # runtime closure is the next whole-root
                # cycle's to land, so the standing row
                # closes on the record through the
                # derivation's ordinary form, not the
                # baseline's silence.
                state["finished"] = False
                continue
            state["finished"] = bool(
                head is not None
                and head - state["last"] > STALE_AGE_SECONDS)

    def _runtime_records(self) -> dict:
        """The runtime leg's verified population, or none
        where no leg stands or the leg stands down — its
        named silence carried on the monitor as it is
        read."""
        if self.runtime_leg is None:
            return {}
        self.last_leg_silence = self.runtime_leg.standing()
        if self.last_leg_silence is not None:
            return {}
        return self.runtime_leg.records()

    def _started_event(self, agent: str, stamp: float,
                       returned: bool, now: float):
        ground = ("the worker stands again: a write "
                  "landing after its derived finish"
                  if returned else
                  "its first recorded act in the feed")
        return make_event(
            "worker.started", occurred_at=stamp,
            observed_at=now, provenance="derived",
            source_key=f"runtime:{agent}:started:{stamp:.3f}",
            source_record={"worker": agent, "state": "running",
                           "started_at": stamp,
                           # The row is created WITH its
                           # lifecycle binding (GR #2785):
                           # the agent id the runtime leg
                           # joins on, and the process anchor
                           # the creation read states — part
                           # of the row's standing, not an
                           # enrichment a later pass may add.
                           "agent_id": agent,
                           "anchor": self._agents.get(agent, {})
                           .get("anchor"),
                           "ground": ground},
            ingress=self.name,
            sub_contact=self._desk_of(agent), worker=agent,
            refs={"issue_ref": "", "parent": "",
                  "agent_id": agent},
            summary=f"Worker {agent} started (derived: "
                    f"{'its return' if returned else 'its first recorded act'})",
            label="",
        )

    def _finished_event(self, agent: str, stamp: float,
                        head: float, now: float):
        return make_event(
            "worker.finished", occurred_at=stamp,
            observed_at=now, provenance="derived",
            source_key=f"runtime:{agent}:finished:{stamp:.3f}",
            source_record={
                "worker": agent, "state": "finished",
                "finished_at": stamp,
                "ground": "death detection, the design's "
                          "terms: no sign of life — the "
                          "worker's last recorded act "
                          "stands more than the stale age "
                          "behind the feed's head",
                "head_at": head,
                "stale_age_seconds": STALE_AGE_SECONDS},
            ingress=self.name,
            sub_contact=self._desk_of(agent), worker=agent,
            refs={"issue_ref": "", "proof_ref": "",
                  "parent": ""},
            summary=f"Worker {agent} finished (derived: "
                    f"no sign of life past the stale age)",
        )

    def _runtime_finished_event(self, agent: str, record,
                                state: dict, now: float):
        anomaly = state["last"] > record.updated_at
        source_record = {
            "worker": agent, "state": "finished",
            "finished_at": record.updated_at,
            "agent_id": agent,
            "ground": "the runtime's own record: the "
                      "session stands terminal "
                      f"({record.status}) with its moment",
            "runtime_status": record.status,
            "runtime_created_at": record.created_at,
            "anchor": state.get("anchor")}
        if anomaly:
            # The disagreement stated, not assumed
            # (GR #2673): the ending is the lifecycle
            # leg's fact; movement after it stands as
            # the anomaly it is.
            source_record["anomaly"] = (
                "movement in the filesystem leg after the "
                "runtime record's terminal moment")
        refs = {"issue_ref": "", "proof_ref": "", "parent": ""}
        summary = (f"Worker {agent} finished (the runtime "
                   f"record: {record.status})")
        if anomaly:
            refs["anomaly"] = source_record["anomaly"]
            summary += (" — movement after the record's "
                        "terminal moment stands as an anomaly")
        return make_event(
            "worker.finished", occurred_at=record.updated_at,
            observed_at=now, provenance="observed",
            source_key=f"runtime:{agent}:finished:"
                       f"runtime:{record.updated_at:.3f}",
            source_record=source_record,
            ingress=self.name,
            sub_contact=self._desk_of(agent), worker=agent,
            refs=refs,
            summary=summary,
        )

    def _derive_runtime_finishes(self, now: float) -> list:
        """The runtime leg's closures, on a whole-root
        cycle: each opened worker, not already finished,
        whose session stands terminal in the runtime's
        record closes with its moment. A worker the leg
        states as still running closes nothing here — its
        stale filesystem silence derives the filesystem
        form's finish, species unstated, as it stands."""
        records = self._runtime_records()
        if not records:
            return []
        events = []
        for agent in sorted(self._agents):
            state = self._agents[agent]
            if state["finished"] or not state["opened"]:
                continue
            record = records.get(agent)
            if record is None or not record.terminal:
                continue
            state["finished"] = True
            events.append(self._runtime_finished_event(
                agent, record, state, now))
        return events

    def _derive_finishes(self, now: float) -> list:
        """The finishes a whole-root cycle derives: each
        opened worker, not already finished, whose last
        stated write stands more than the stale age
        behind the feed's head. Whole-root reads only —
        the head stands known there, and nowhere else."""
        head = self._head()
        if head is None:
            return []
        events = []
        for agent in sorted(self._agents):
            state = self._agents[agent]
            if state["finished"] or not state["opened"]:
                continue
            if head - state["last"] > STALE_AGE_SECONDS:
                state["finished"] = True
                events.append(self._finished_event(
                    agent, state["last"], head, now))
        return events

    def poll(self, now: float, only=None) -> list:
        """One derivation cycle: read the feed through its
        reader, and derive the movements that stand new
        since the baseline. ``only`` carries the wake's
        paths on an accelerated cycle; the backstop's
        cycle names none and reconciles the whole root."""
        writes, self._cursor = self.reader.read(self._cursor, only)
        self._roots = self._lineage_roots()
        first = not self._baseline
        self._baseline = True
        openings = self._note_writes(writes)
        if first and only is None:
            self._seed_census()
            self._mark_baseline_lifecycle()
        events = []
        newest: dict[str, dict] = {}
        summaries: dict[str, str] = {}
        for write in writes:
            key = self._activity_key(write["agent"], write["seq"])
            event, summary = self._activity_event(write, now)
            summaries[write["seq"]] = summary
            if key in self._derived:
                continue
            self._derived.add(key)
            if first:
                continue
            events.append(event)
            current = newest.get(write["agent"])
            if current is None or write["at"] >= current["at"]:
                newest[write["agent"]] = write
        if first:
            for agent, _stamp, _returned in openings:
                self._agents[agent]["opened"] = True
            for write in writes:
                self._screens[write["agent"]] = write["seq"]
            return []
        for agent, write in newest.items():
            screen_key = self._screen_key(agent, write["seq"])
            if self._screens.get(agent) == write["seq"]:
                continue
            self._screens[agent] = write["seq"]
            if screen_key in self._derived:
                continue
            self._derived.add(screen_key)
            events.append(self._screen_event(
                agent, write["seq"], write["at"],
                summaries[write["seq"]], now))
        for agent, stamp, returned in openings:
            self._agents[agent]["opened"] = True
            events.append(self._started_event(
                agent, stamp, returned, now))
        if only is None:
            # The runtime leg closes first: a session the
            # record states terminal closes on the record,
            # and the stale-age derivation then states its
            # finish only for the workers the leg leaves.
            events.extend(self._derive_runtime_finishes(now))
            events.extend(self._derive_finishes(now))
        events.sort(key=lambda e: (e.occurred_at,
                                   _TYPE_ORDER.get(e.type, 9)))
        if self.sink is not None:
            for event in events:
                self.sink.append(event)
        if only is None:
            # The lineage reconcile rides the whole-root
            # cycle, as the finishes do (GR #2825): the
            # population stands whole there, and the
            # parenting it feeds is a standing read of
            # it, not a movement's side effect.
            self._reconcile_lineage()
        return events


# -- the standing runner: GR #1723's wake form --


def _load_watchdog():
    """The accelerator's engine, or None where the
    ``watch`` extra does not stand in this install."""
    try:
        from watchdog.events import FileSystemEventHandler
        from watchdog.observers import Observer
    except ImportError:
        return None
    return Observer, FileSystemEventHandler


def accelerator_standing() -> str:
    """The wake's accelerator, stated for a runner's log:
    standing, or absent with the extra that carries it —
    named, never silent, in the house's engine form."""
    if _load_watchdog() is not None:
        return "the watchdog accelerator stands (the watch extra)"
    return ("the watchdog accelerator does not stand — the "
            "signal package's watch extra carries it; cycles "
            "run on the backstop alone until it stands")


class FeedMonitorRunner:
    """The Monitor's standing process over the agents
    folder: watchdog events fire the cycle the moment a
    write lands (a burst settles, then one cycle answers
    for its paths), the kept cursor is the truth the
    events advance, and a slow backstop cycle reconciles
    the whole root behind them — event loss, an
    unwatched corner, a restart. The cursor persists
    after every cycle that moves it, to the standing
    place the deployment names."""

    def __init__(self, monitor, *, cursor_path=None,
                 backstop_seconds=120.0, settle_seconds=1.0,
                 max_wait_seconds=5.0, log=print,
                 on_cycle_error=None):
        self.monitor = monitor
        self.cursor_path = Path(cursor_path) if cursor_path else None
        self.backstop_seconds = float(backstop_seconds)
        self.settle_seconds = float(settle_seconds)
        self.max_wait_seconds = float(max_wait_seconds)
        self.log = log
        # The deployment's recovery for a failed cycle (a
        # dropped database connection, re-made): called
        # with the failure, itself guarded — a recovery
        # that fails is the next cycle's to retry.
        self.on_cycle_error = on_cycle_error
        self._pending: set[str] = set()
        self._wake = None  # a threading.Event, while serving
        self.cycles = 0

    # -- one cycle --

    def cycle(self, only=None) -> int:
        """One derivation cycle over the named paths (the
        whole root where none are named): the movements
        land through the monitor's sink, the cycle's
        enrolment pass closes it (GR #2883), and the
        cursor persists. Returns the movements derived."""
        now = time.time()
        events = self.monitor.poll(now, only)
        self._enrolment_pass(now)
        self.cycles += 1
        self._persist()
        return len(events)

    def _enrolment_pass(self, now: float) -> None:
        """The cycle's enrolment leg (GR #2883): the
        enrolment derivation run through the monitor's
        sink, in the cycle's own act — the registry
        baseline and the standing stores' moments
        landing beside the movements, so the layer's
        enrolment record stands whole from the Monitor's
        own cycles and no hand-run carries it. A sink
        that carries no pass (a monitor standing
        sinkless, a unit double) skips it whole. The
        pass's failure states itself in the runner's log
        and the cycle stands: the movements the cycle
        derived are landed already, and the next cycle
        retries the pass — the leg never takes the
        cycle down with it."""
        sink = getattr(self.monitor, "sink", None)
        derive = getattr(sink, "derive_enrolments", None)
        if derive is None:
            return
        try:
            writes = derive(
                datetime.fromtimestamp(now, timezone.utc))
        except Exception as exc:
            self.log(f"monitor-runner: the enrolment pass "
                     f"failed: {exc} — the cycle's movements "
                     f"stand, and the next cycle retries "
                     f"the pass")
            return
        if writes:
            self.log(f"monitor-runner: the enrolment pass "
                     f"landed {len(writes)} row(s): "
                     f"{', '.join(writes)}")

    def _persist(self):
        if self.cursor_path is None:
            return
        try:
            tmp = self.cursor_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.monitor.frontier()))
            tmp.replace(self.cursor_path)
        except OSError as exc:
            self.log(f"monitor-runner: the cursor's standing "
                     f"place refused its write ({exc}) — the "
                     f"in-process cursor stands, and the next "
                     f"cycle retries the persist")

    # -- the wake --

    def _handler_class(self, base):
        runner = self

        class _Wake(base):
            def on_any_event(self, event):
                path = getattr(event, "dest_path", "") \
                    or getattr(event, "src_path", "")
                if path:
                    try:
                        rel = str(Path(path).relative_to(
                            runner.monitor.reader.root))
                    except (ValueError, AttributeError):
                        return
                    runner._pending.add(rel)
                if runner._wake is not None:
                    runner._wake.set()

        return _Wake

    def serve(self, *, stop_after_cycles=None):
        """Stand the loop: the baseline cycle, then
        event-fired cycles on the accelerator and backstop
        cycles on the interval, until stopped from outside
        (the deployment supervisor owns the process) or
        ``stop_after_cycles`` cycles have run (a test's
        bound). A cycle that fails is logged and the loop
        stands — the next wake or backstop retries it."""
        import threading

        self._wake = threading.Event()
        self.log(f"monitor-runner: {accelerator_standing()}")
        observer = None
        loaded = _load_watchdog()
        if loaded is not None:
            Observer, base = loaded
            observer = Observer()
            observer.schedule(
                self._handler_class(base)(),
                str(self.monitor.reader.root), recursive=True)
            observer.start()
        try:
            self.cycle()  # the baseline: silent, whole-root
            while stop_after_cycles is None \
                    or self.cycles < stop_after_cycles:
                fired = self._wake.wait(self.backstop_seconds)
                if fired:
                    # a burst settles before its cycle: writes
                    # landing inside the settle join the same
                    # cycle's paths, up to the wait's bound
                    deadline = time.time() + self.max_wait_seconds
                    while time.time() < deadline:
                        self._wake.clear()
                        if not self._wake.wait(self.settle_seconds):
                            break
                    paths = set(self._pending)
                    self._pending.clear()
                    self._wake.clear()
                    self._guarded_cycle(paths or None)
                else:
                    self._guarded_cycle(None)
        finally:
            if observer is not None:
                observer.stop()
                observer.join(timeout=5)

    def _guarded_cycle(self, only):
        try:
            landed = self.cycle(only)
            if landed:
                self.log(f"monitor-runner: cycle "
                         f"{self.cycles} landed {landed} "
                         f"movement(s)")
        except Exception as exc:
            self.log(f"monitor-runner: cycle failed: {exc} — "
                     f"the loop stands, the next wake retries")
            if self.on_cycle_error is not None:
                try:
                    self.on_cycle_error(exc)
                except Exception:
                    pass  # the failure stands logged above;
                    # a failed recovery is the next cycle's
                    # ground, not a second error to stack


def run_feed_monitor(db, root, *, sub_contacts=None,
                     runtime_leg=None, **runner_kw):
    """The deployment's standing form: the Monitor over
    the agents folder at ``root``, its movements landing
    through the domain sink on ``db``, served on
    GR #1723's wake. Blocks; the deployment supervisor
    owns the process."""
    from .domainmonitor import DomainSurfaceSink

    monitor = AgentFeedMonitor(
        AgentFeedReader(root), sub_contacts=sub_contacts,
        sink=DomainSurfaceSink(db), runtime_leg=runtime_leg,
        cursor=_kept_cursor(runner_kw.get("cursor_path")))
    runner = FeedMonitorRunner(monitor, **runner_kw)
    runner.serve()
    return runner


def _kept_cursor(cursor_path):
    """The cursor standing at the deployment's place, or
    None where none stands (a first stand baselines over
    the standing root)."""
    if not cursor_path:
        return None
    try:
        return json.loads(Path(cursor_path).read_text())
    except (OSError, ValueError):
        return None
