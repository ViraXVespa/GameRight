"""The deployment page's read of ``/state`` (GR #2301).

The census is ``page.py``: the page fetches ``/state`` and
reads ``envelope.state`` only. The header figures are
``state.journal.total``, falling back to ``state.windowEvents``,
and ``state.counts.workers``. The worker tree is
``state.desks[name].workers`` and, on each worker, ``name``,
``open``, ``desk``, ``last``, ``face.line``, and ``openItem``.
A public read carries those fields and nothing else.
"""

from __future__ import annotations

_WORKER_FIELDS = ("name", "open", "desk", "last", "openItem")


def _project_worker(worker):
    if not isinstance(worker, dict):
        return worker
    projected = {key: worker[key] for key in _WORKER_FIELDS if key in worker}
    face = worker.get("face")
    if isinstance(face, dict):
        if "line" in face:
            projected["face"] = {"line": face["line"]}
    elif "face" in worker:
        projected["face"] = face
    return projected


def _project_workers(workers):
    if isinstance(workers, dict):
        return {key: _project_worker(value) for key, value in workers.items()}
    if isinstance(workers, list):
        return [_project_worker(item) for item in workers]
    return workers


def _project_desks(desks):
    if not isinstance(desks, dict):
        return desks
    projected = {}
    for name, desk in desks.items():
        if isinstance(desk, dict):
            if "workers" in desk:
                workers = desk["workers"]
                projected[name] = {
                    "workers": list(workers) if isinstance(workers, list) else workers,
                }
            else:
                projected[name] = {}
        else:
            projected[name] = desk
    return projected


def _project_journal(journal):
    if not isinstance(journal, dict):
        return journal
    if "total" in journal:
        return {"total": journal["total"]}
    return {}


def _project_counts(counts):
    if not isinstance(counts, dict):
        return counts
    if "workers" in counts:
        return {"workers": counts["workers"]}
    return {}


def project_page_state(state):
    """The page's shape, copied out of a composition's state."""
    if not isinstance(state, dict):
        return {}
    projected = {}
    if "journal" in state:
        projected["journal"] = _project_journal(state["journal"])
    if "windowEvents" in state:
        projected["windowEvents"] = state["windowEvents"]
    if "counts" in state:
        projected["counts"] = _project_counts(state["counts"])
    if "workers" in state:
        projected["workers"] = _project_workers(state["workers"])
    if "desks" in state:
        projected["desks"] = _project_desks(state["desks"])
    return projected
