from __future__ import annotations
from runtimeadapterkit import *  # noqa: F401,F403
from gameright.signal.journal import open_journal
from gameright.signal.runtimeadapter import CommandRuntimeSource, RuntimeAdapter
from runtimeadapterkit import fixture, rec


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
