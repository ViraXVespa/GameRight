"""The worker runtime adapter (issues #966, #1018): the reported
seam, the emission-log intake, and the observed cross-check —
including the two derivations the spine's interim adapter did
not carry (the observed finish and the vanished worker), which
the adapter of record in ``runtimeadapter.py`` states.

This file landed with the adapter under #1018, from PR #967's
preserved branch, conformed to the spine as it now stands (the
record's viewer line, work label, and parent ride the derivers).
"""
from __future__ import annotations

import json
import sys

from gameright.signal.journal import open_journal
from gameright.signal.runtimeadapter import CommandRuntimeSource, RuntimeAdapter
from gameright.signal.sources import FixtureRuntime, WorkerRecord


def rec(worker_id="w-1", **kw):
    base = dict(sub_contact="main", issue_ref="#966", started_at=100.0, last_heartbeat=100.0)
    base.update(kw)
    return WorkerRecord(worker_id, **base)


def fixture(*workers):
    source = FixtureRuntime()
    for worker in workers:
        source.add(worker)
    return source


def vanish(source, worker_id):
    source._workers.pop(worker_id)


# -- the reported seam -------------------------------------------------

def test_reported_derivers_carry_the_stated_keys():
    adapter = RuntimeAdapter()
    started = adapter.report_started(rec(), now=110.0)
    assert started.type == "worker.started" and started.provenance == "reported"
    assert started.ingress == "runtime"
    assert started.dedupe_key == "worker.started|runtime:w-1:started:100.000"
    finished = adapter.report_finished(
        rec(state="finished", finished_at=200.0), now=210.0, proof_ref="PR #1")
    assert finished.type == "worker.finished"
    assert finished.dedupe_key == "worker.finished|runtime:w-1:finished:200.000"
    assert finished.refs["proof_ref"] == "PR #1"


def test_reported_derivers_carry_line_label_and_parent():
    adapter = RuntimeAdapter()
    worker = rec(line="Building the runtime source", label="Runtime source build",
                 parent="w-parent")
    started = adapter.report_started(worker, now=110.0)
    assert started.line == "Building the runtime source"
    assert started.label == "Runtime source build"
    assert started.refs["parent"] == "w-parent"
    finished = adapter.report_finished(
        rec(state="finished", finished_at=200.0, line="Runtime source landed",
            parent="w-parent"),
        now=210.0, proof_ref="PR #1")
    assert finished.line == "Runtime source landed"
    assert finished.refs["parent"] == "w-parent"


def test_readonly_standing_rides_the_started_refs():
    # The #1453 carriage: a record stating the read-only
    # standing derives a started event carrying it in refs,
    # on both paths; a record stating nothing derives none.
    adapter = RuntimeAdapter()
    started = adapter.report_started(rec(readonly=True), now=110.0)
    assert started.refs["readonly"] is True
    plain = adapter.report_started(rec(worker_id="w-2"), now=110.0)
    assert "readonly" not in plain.refs
    source = fixture(rec(worker_id="w-3", readonly=True))
    adapter = RuntimeAdapter(source=source)
    adapter.poll(now=110.0)  # baseline
    source.add(rec(worker_id="w-4", readonly=True, started_at=120.0,
                   last_heartbeat=120.0))
    events = adapter.poll(now=130.0)
    observed = [e for e in events if e.type == "worker.started"]
    assert len(observed) == 1 and observed[0].refs["readonly"] is True


def test_cross_path_identity_reported_key_equals_observed_key():
    # The same movement, derived by the wrapper and by the poll,
    # keys identically — the journal fires it once.
    reported = RuntimeAdapter().report_started(rec(), now=110.0)
    source = fixture()
    observed_adapter = RuntimeAdapter(source)
    observed_adapter.poll(now=105.0)  # baseline: empty
    source.add(rec())
    (observed,) = observed_adapter.poll(now=110.0)
    assert observed.provenance == "observed"
    assert observed.dedupe_key == reported.dedupe_key


def test_both_paths_into_one_journal_fire_once(tmp_path):
    journal = open_journal(str(tmp_path / "j.sqlite"))
    reported = RuntimeAdapter().report_started(rec(), now=110.0)
    assert journal.append(reported).inserted
    source = fixture()
    observed_adapter = RuntimeAdapter(source)
    observed_adapter.poll(now=105.0)
    source.add(rec())
    (observed,) = observed_adapter.poll(now=110.0)
    assert not journal.append(observed).inserted
    assert journal.count() == 1


# -- the observed cross-check ------------------------------------------

def test_baseline_is_silent():
    adapter = RuntimeAdapter(fixture(
        rec(), rec("w-2", state="finished", finished_at=150.0)))
    assert adapter.poll(now=120.0) == []


def test_observed_finish_on_the_flip():
    source = fixture(rec())
    adapter = RuntimeAdapter(source)
    adapter.poll(now=110.0)  # baseline: w-1 running
    source.set("w-1", state="finished", finished_at=200.0, last_heartbeat=200.0)
    (finished,) = adapter.poll(now=210.0)
    assert finished.type == "worker.finished" and finished.provenance == "observed"
    assert finished.dedupe_key == "worker.finished|runtime:w-1:finished:200.000"
    assert finished.refs["proof_ref"] == ""  # the packet lives on the issue face
    assert adapter.poll(now=220.0) == []  # derives once


def test_observed_started_carries_the_records_label_and_parent():
    source = fixture()
    adapter = RuntimeAdapter(source)
    adapter.poll(now=90.0)  # baseline: empty
    source.add(rec(label="Runtime source build", parent="w-parent"))
    (started,) = adapter.poll(now=110.0)
    assert started.label == "Runtime source build"
    assert started.refs["parent"] == "w-parent"


def test_catch_up_chain_for_a_worker_first_seen_finished():
    source = fixture()
    adapter = RuntimeAdapter(source)
    adapter.poll(now=90.0)  # baseline: empty
    source.add(rec(state="finished", finished_at=200.0, last_heartbeat=200.0))
    events = adapter.poll(now=210.0)
    assert [e.type for e in events] == ["worker.started", "worker.finished"]
    assert all(e.provenance == "observed" for e in events)
    assert events[0].occurred_at < events[1].occurred_at


def test_reported_start_suppresses_the_observed_start_not_the_finish():
    source = fixture()
    adapter = RuntimeAdapter(source)
    adapter.poll(now=90.0)
    adapter.report_started(rec(), now=105.0)  # the wrapper's word
    source.add(rec(state="finished", finished_at=200.0, last_heartbeat=200.0))
    events = adapter.poll(now=210.0)
    assert [e.type for e in events] == ["worker.finished"]


def test_heartbeat_missed_once_per_last_heartbeat_and_rearming():
    source = fixture(rec(heartbeat_interval=10.0))
    adapter = RuntimeAdapter(source)
    adapter.poll(now=105.0)  # baseline
    (missed,) = adapter.poll(now=111.0)
    assert missed.type == "worker.heartbeat_missed"
    assert missed.dedupe_key == "worker.heartbeat_missed|runtime:w-1:heartbeat_missed:100.000"
    assert missed.occurred_at == 110.0
    assert adapter.poll(now=130.0) == []  # same last_heartbeat: no re-fire
    source.set("w-1", last_heartbeat=140.0)
    assert adapter.poll(now=145.0) == []  # a fresh beat re-arms
    (missed2,) = adapter.poll(now=151.0)
    assert missed2.dedupe_key.endswith("heartbeat_missed:140.000")


def test_vanished_worker_derives_the_miss_from_the_retained_record():
    source = fixture(rec(heartbeat_interval=10.0))
    adapter = RuntimeAdapter(source)
    adapter.poll(now=105.0)  # baseline: w-1 seen running
    vanish(source, "w-1")  # the worker disappears from the list
    assert adapter.poll(now=108.0) == []  # interval not yet passed
    (missed,) = adapter.poll(now=111.0)
    assert missed.type == "worker.heartbeat_missed"
    assert missed.refs["absent"] is True
    assert missed.dedupe_key == "worker.heartbeat_missed|runtime:w-1:heartbeat_missed:100.000"
    assert adapter.poll(now=200.0) == []  # once


def test_vanished_finished_worker_derives_nothing():
    source = fixture(rec())
    adapter = RuntimeAdapter(source)
    adapter.poll(now=105.0)
    source.set("w-1", state="finished", finished_at=150.0, last_heartbeat=150.0)
    adapter.poll(now=160.0)  # the finish derives here
    vanish(source, "w-1")
    assert adapter.poll(now=500.0) == []


def test_sink_receives_what_poll_returns():
    class Sink:
        def __init__(self):
            self.events = []

        def append(self, event):
            self.events.append(event)

    sink = Sink()
    source = fixture()
    adapter = RuntimeAdapter(source, sink=sink)
    adapter.poll(now=90.0)
    source.add(rec())
    events = adapter.poll(now=110.0)
    assert sink.events == events and len(events) == 1


# -- the emission-log intake --------------------------------------------

def emission(worker, act="started", **extra):
    line = {"act": act, "worker": worker.record_dict(), **extra}
    return json.dumps(line) + "\n"


def test_emission_intake_baseline_then_new_lines(tmp_path):
    path = tmp_path / "emissions.jsonl"
    path.write_text(emission(rec()))  # standing history at first poll
    adapter = RuntimeAdapter(emissions_path=str(path))
    assert adapter.poll(now=105.0) == []  # baseline: not re-reported
    with path.open("a") as fh:
        fh.write(emission(rec("w-2", started_at=120.0)))
        fh.write(emission(rec(state="finished", finished_at=200.0), act="finished", proof_ref="PR #2"))
    events = adapter.poll(now=210.0)
    assert [e.type for e in events] == ["worker.started", "worker.finished"]
    assert all(e.provenance == "reported" for e in events)
    assert events[1].refs["proof_ref"] == "PR #2"
    assert adapter.poll(now=220.0) == []


def test_emission_carries_line_label_and_parent(tmp_path):
    path = tmp_path / "emissions.jsonl"
    path.write_text("")
    adapter = RuntimeAdapter(emissions_path=str(path))
    adapter.poll(now=100.0)  # baseline at EOF (empty)
    with path.open("a") as fh:
        fh.write(emission(rec(line="Building the runtime source",
                              label="Runtime source build", parent="w-parent")))
    (started,) = adapter.poll(now=110.0)
    assert started.line == "Building the runtime source"
    assert started.label == "Runtime source build"
    assert started.refs["parent"] == "w-parent"


def test_emission_partial_line_waits_for_its_newline(tmp_path):
    path = tmp_path / "emissions.jsonl"
    path.write_text("")
    adapter = RuntimeAdapter(emissions_path=str(path))
    adapter.poll(now=100.0)  # baseline at EOF (empty)
    line = emission(rec())
    with path.open("a") as fh:
        fh.write(line[: len(line) // 2])  # a writer mid-append
    assert adapter.poll(now=110.0) == []
    with path.open("a") as fh:
        fh.write(line[len(line) // 2:])
    (started,) = adapter.poll(now=120.0)
    assert started.type == "worker.started"


def test_emission_malformed_and_underived_acts_are_counted_never_events(tmp_path):
    path = tmp_path / "emissions.jsonl"
    path.write_text("")
    adapter = RuntimeAdapter(emissions_path=str(path))
    adapter.poll(now=100.0)
    with path.open("a") as fh:
        fh.write("{not json\n")
        fh.write(emission(rec(), act="heartbeat"))  # well-formed, underived by stated form
        fh.write(emission(rec(state="finished", finished_at=None), act="finished"))  # no identity
    assert adapter.poll(now=110.0) == []
    assert adapter.intake_errors == 2
    assert adapter.intake_ignored == 1


def test_emission_reported_finish_still_yields_the_catch_up_start(tmp_path):
    path = tmp_path / "emissions.jsonl"
    path.write_text("")
    source = fixture()
    adapter = RuntimeAdapter(source, emissions_path=str(path))
    adapter.poll(now=90.0)  # baselines, both paths
    with path.open("a") as fh:
        fh.write(emission(rec(state="finished", finished_at=200.0, last_heartbeat=200.0),
                          act="finished"))
    source.add(rec(state="finished", finished_at=200.0, last_heartbeat=200.0))
    events = adapter.poll(now=210.0)
    # The reported finish fires; the observed path derives only the
    # catch-up start the wrapper never announced.
    assert [e.type for e in events] == ["worker.started", "worker.finished"]
    assert events[0].provenance == "observed"
    assert events[1].provenance == "reported"


# -- the live source ------------------------------------------------------

def test_command_runtime_source_reads_the_configured_command():
    payload = {"workers": [rec().record_dict(), rec("w-2", started_at=50.0).record_dict()]}
    source = CommandRuntimeSource(
        [sys.executable, "-c", f"import json; print(json.dumps({payload!r}))"])
    workers = source.workers()
    assert [w.worker_id for w in workers] == ["w-1", "w-2"]
    assert workers[1].started_at == 50.0
