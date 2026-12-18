"""The movement suite's runtime leg against the adapter of record
(Tranche 3, #968) — plan §9 items 1, 4 and 8 re-run with the
runtime adapter seated in #966, plus the two item-4 cases the
interim adapter could not derive, denominated on #968's face
before they were written.

The adapter of record is ``runtimeadapter.py``. This file landed
with it under issue #1018, from PR #972's preserved branch: the
interim deriver in ``adapters.py`` retired onto the module in
the same landing, so the two interim-gap tests the branch
carried — the interim's silence on the vanished worker and on
the observed finish, measured while the interim stood — stand
recorded on #968's face and are not re-run here; their subject
no longer exists to measure. What stands is the acceptance
shape the transfer denominated: the of-record column, run
unchanged — the cure is proved when those worlds are no longer
silent.

Expectations are the suite's own, unchanged: every expected
signal fires exactly once, critical signals within budget, zero
false "done", zero duplicate dispatches (``suitekit.check_bar``
and the item tests' own assertions).
"""

from __future__ import annotations

import suitekit  # noqa: E402
import test_movement_suite as suite  # noqa: E402
from gameright.signal import runtimeadapter  # noqa: E402
from gameright.signal.sources import WorkerRecord  # noqa: E402
from suitekit import R, T0, World  # noqa: E402

OfRecordRuntimeAdapter = runtimeadapter.RuntimeAdapter


# ---------------------------------------------------------------
# The substitution run — items 1, 4, 8 (forged finish) re-run
# against the adapter of record, expectations unchanged. The
# suite stands in unittest form on the spine now (it stood in
# module functions on #972's branch): each item runs as the
# suite's own test case, with suitekit's binding set to the
# adapter of record — the binding the retirement makes the
# standing one, named here so the substitution is explicit.
# ---------------------------------------------------------------


def _run_item(name: str, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(suitekit, "RuntimeAdapter", OfRecordRuntimeAdapter)
    case = suite.MovementSuiteTests(name)
    case.tmp_path = tmp_path
    getattr(case, name)()


def test_item1_golden_path_ofrecord_runtime(tmp_path, monkeypatch):
    _run_item("test_item1_golden_path", tmp_path, monkeypatch)


def test_item4_worker_dies_silently_ofrecord_runtime(tmp_path, monkeypatch):
    _run_item("test_item4_worker_dies_silently", tmp_path, monkeypatch)


def test_item8_forged_finish_refused_ofrecord_runtime(tmp_path, monkeypatch):
    _run_item("test_item8_forged_finish_refused", tmp_path, monkeypatch)


# ---------------------------------------------------------------
# Item 4, the vanished worker — one death derivation, two
# triggers (#966's denomination). The worker's record is removed
# from the runtime's list entirely; past its declared interval
# the retained last-seen record fires the one heartbeat-missed,
# with refs["absent"] true.
# ---------------------------------------------------------------


def _vanished_world(tmp_path, adapter_cls):
    world = World(tmp_path)
    world.a_runtime = adapter_cls(world.runtime)
    world.gh.add_issue(suite.issue(40, body="", labels=("claimed",)))
    world.gh.add_comment(R, 40, "gameright-desk", suite.CLAIM)
    world.baseline()
    worker = WorkerRecord(worker_id="w-9", sub_contact="GameRight desk",
                          issue_ref=f"{R}#40", started_at=T0, last_heartbeat=T0,
                          heartbeat_interval=60)
    world.runtime.add(worker)
    world.ingest([world.a_runtime.report_started(worker, T0)])
    world.process()
    world.poll("runtime")  # a poll while the worker stands in the list
    # The worker vanishes from the runtime's list — the record is
    # simply gone, as a dead process's record is.
    world.runtime._workers.pop("w-9")
    world.advance(90)  # past the declared interval, no heartbeat
    world.poll("runtime")
    return world


def test_item4_vanished_worker_dies_ofrecord(tmp_path):
    world = _vanished_world(tmp_path, OfRecordRuntimeAdapter)
    died = world.find("worker.died")
    assert len(died) == 1 and died[0].critical
    assert "#40" in died[0].refs.get("handover_brief", "")
    missed = [ev for _seq, ev in world.journal.read().events
              if ev.type == "worker.heartbeat_missed"]
    assert len(missed) == 1 and missed[0].refs.get("absent") is True
    # Exactly once across further polls: the derivation is spent.
    world.advance(120)
    world.poll("runtime")
    assert len(world.find("worker.died")) == 1
    world.close()


# ---------------------------------------------------------------
# Item 4's sibling — the observed finish. A worker flips
# running→finished in the list with no wrapper report: the
# observed finish derives once and is journaled; the router
# live-resolves the face, finds no proof packet, and the finish
# does not exist as a finish — the proofless signal fires, the
# finished signal does not (zero false "done").
# ---------------------------------------------------------------


def _observed_finish_world(tmp_path, adapter_cls):
    world = World(tmp_path)
    world.a_runtime = adapter_cls(world.runtime)
    world.gh.add_issue(suite.issue(41))  # no proof packet on its face
    world.baseline()
    worker = WorkerRecord(worker_id="w-5", sub_contact="GameRight desk",
                          issue_ref=f"{R}#41", started_at=T0, last_heartbeat=T0,
                          heartbeat_interval=60)
    world.runtime.add(worker)
    world.advance(30)
    world.poll("runtime")  # the observed start derives here
    world.runtime.set("w-5", state="finished", finished_at=world.now)
    world.advance(30)
    world.poll("runtime")  # the flip stands in the list; no wrapper fired
    return world


def test_item4_observed_finish_ofrecord(tmp_path):
    world = _observed_finish_world(tmp_path, OfRecordRuntimeAdapter)
    finishes = [ev for _seq, ev in world.journal.read().events
                if ev.type == "worker.finished"]
    assert len(finishes) == 1 and finishes[0].provenance == "observed"
    assert world.find("worker.finished") == []  # zero false "done"
    proofless = world.find("proofless")
    assert len(proofless) == 1 and proofless[0].critical
    world.close()
