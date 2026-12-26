from __future__ import annotations
import threading
from gameright.signal import publish
from gameright.signal.domainwrite import DomainWriter
from gameright.signal.envelope import make_event
from grokdriverkit import (  # noqa: E402
    CHILD, PARENT, T0, grok_iso, tool_call, write_meta, write_session,
)


DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


#: The forms the final writer lands, read back from
#: the domain tables by this leg.
LANDING = {"worker.started", "worker.finished"}


#: The check's named remainder set: the forms the
#: audit found homeless in the final schemas, exactly
#: these, no more and no fewer.
REMAINDERS = {"worker.activity", "worker.screen", "surface.record"}


class RoutingSink:
    """A journal-shaped sink that is not a journal:
    every event the Monitor or the Adapter appends is
    routed through the domain serve, and the routing's
    answer recorded by type — (writes, unmapped) per
    event, in arrival order."""

    def __init__(self, serve):
        self.serve = serve
        self.outcomes: dict[str, list[tuple[list, list]]] = {}

    def append(self, event):
        writes, unmapped = self.serve.route_event(event.to_dict())
        self.outcomes.setdefault(event.type, []).append(
            (writes, unmapped))


def conformance_verdict(outcomes) -> list[str]:
    """The check's judgment over one run's routing
    outcomes, as a list of named problems — empty is
    conforming. Every form the two paths derived is
    judged against the classification: a landing form
    must have landed on every event, a remainder must
    stand unmapped on every event, an unnamed form is
    a problem in itself, and a classified form that
    derived nothing is a problem — the check does not
    pass vacuously over a form that went missing."""
    problems: list[str] = []
    for etype in sorted(set(outcomes) | LANDING | REMAINDERS):
        seen = outcomes.get(etype)
        if etype not in LANDING and etype not in REMAINDERS:
            problems.append(
                f"{etype}: a form the classification does not "
                "name derived, with no home judged for it")
            continue
        if not seen:
            problems.append(
                f"{etype}: a classified form derived nothing "
                "in this run — the check does not pass over "
                "a missing form")
            continue
        for writes, unmapped in seen:
            if etype in LANDING and (not writes or unmapped):
                problems.append(
                    f"{etype}: a landing form did not land "
                    f"(writes={writes}, unmapped={unmapped})")
            if etype in REMAINDERS and (writes or unmapped != [etype]):
                problems.append(
                    f"{etype}: a remainder form no longer "
                    f"stands homeless (writes={writes}, "
                    f"unmapped={unmapped})")
    return problems


def _domain_serve(db):
    """The domain serve's routing over the real writer,
    in the domain serve suite's bare form: route_event
    is the routing, and it is the routing this leg
    drives — no HTTP stands in its path."""
    serve = object.__new__(publish.DomainServe)
    serve._write_lock = threading.Lock()
    serve._writer = DomainWriter(db)
    serve.document_fetcher = None
    return serve


class _StubServe:
    """A routing in the serve's shape, with one
    disposition bent per specimen: the teeth's stage."""

    def __init__(self, bend):
        self.bend = bend

    def route_event(self, event):
        etype = event["type"]
        if etype == self.bend.get("unmap"):
            return [], [etype]
        if etype == self.bend.get("land"):
            return ["worker.stubbed"], []
        if etype in LANDING:
            return ["worker.stubbed"], []
        return [], [etype]


def _full_outcomes(serve) -> dict:
    """Every classified form driven once through a
    routing, in the sink's outcome shape."""
    sink = RoutingSink(serve)
    for etype in sorted(LANDING | REMAINDERS):
        sink.append(make_event(
            etype, occurred_at=T0, observed_at=T0,
            provenance="observed", source_key=f"teeth:{etype}",
            worker=CHILD))
    return sink.outcomes
