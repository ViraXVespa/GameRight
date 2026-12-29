"""The reporting-chain probes (issue #963): the
status tool's logical test suite — scripted probes
with known answers injected at the chain's sources,
every downstream read surface checked against the
injected truth, each divergence filed against the
hop that produced it.

The probe form settled on the issue's face
(2026-12-17, with DD #2354's joint form): a probe is
a five-part record — injection, known answer,
read-back set, tolerance, cleanup — written in the
probe ledger before the injection exists. The probe
set stands re-derived against the domain-layer
chain (the issue's re-derivation record, 2026-12-28):
the journal-era ledger hops retired with the journal
read, and the set named in the standing hops —
the §3 grammar parse on comment-form boards, the
domain claim derivation and the serve's composed
claims read on assignment-form boards, the packet's
db read of the layer's records, the report's
composition in its flow form, and the checks' own
reads in their two forms of one verdict.

``probe ledger`` writes the set's records to a
ledger file; ``probe run`` executes a named subset
against a scratch watch root, appending each probe's
acts and readings to the ledger and printing the
divergence ledger as its exit. The suite's exit is
the divergence ledger, never a pass claim; a probe
whose own machinery malfunctioned is invalid — it
files nothing and re-runs.
"""
from __future__ import annotations

from .run import probe  # noqa: F401
