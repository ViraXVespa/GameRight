"""The dispatch-time approval-gate check (issue #1043).

``status gates-check`` verifies the approval-gates
registry's own shape; ``status dispatch-check`` compares
a dispatch entry's *named* gates against it. Neither
answers the question a dispatcher actually stands on
before an entry exists: **does a registered gate cover
the act I am about to dispatch?** This check is that
consultation, mechanized — the harness form of the
house's dispatch habit (read the registry before a
dispatch; a covering gate blocks and names itself; no
gate, the dispatch proceeds), for any GameRight consumer
with gates of their own. It reads the same registry
``gates-check`` verifies, in the same grammar, through
the same parser — one registry, two consultations.

**The act is described in stated terms.** The
caller states the act's scope terms (``--term``,
repeatable) and may name the act itself (``--act``) for
the record. A gate states its scope the same way,
with an optional ``**Scope:**`` field on its registry
entry: a comma-separated list of terms. Terms normalize
identically on both sides — case-folded, whitespace
squeezed — and matching is **exact equality over the
normalized terms**: no substring, no stemming, no
synonyms. A gate that means wider coverage states more
terms. An act stating no terms cannot be checked and
the check refuses it: coverage stated from nothing
would be a vacuous clearance, the family's founding
failure in a new coat.

**The verdict's states are four.** ``blocked`` — a
standing gate (WAITING or PARKED) whose Scope terms
meet the act's terms covers the act: the run fails,
naming each covering gate with its release condition
(its ``Releases on:`` field where the entry carries
one, else its ``Gate:`` text). ``clear`` — no standing
gate covers the act on the stated terms and no
residue stands: the dispatch proceeds. ``residue`` —
no gate covers the act deterministically, but a
candidate stands whose coverage the deterministic rule
cannot settle, named for a person's call; the run
reports INFO with ``state=residue``, neither a block
nor a clearance. ``unverified`` — the registry could
not be read, or parsed to no entries at all: never a
pass, on the same principle as gates-check.

**The residue is stated, not hidden.** Scope-
matching a novel act to a gate's prose is the judgment
residue the determinism census named; this mechanism
states where it sits instead of automating it
away. A standing gate is a residue candidate when:

- it carries **no Scope field** (or one naming no
  terms) — its coverage is its prose, and prose is a
  person's read;
- it covers the act by its terms but carries a
  **cited Override** — the Author's word releasing that
  gate for one signal stands on the entry, and whether
  this act is that signal is a person's call against
  the override's text;
- its **state cannot be consulted** — a state word
  outside the registry's vocabulary, or shape defects
  on the entry (gates-check names the same defects);
- it reads RELEASED over the act's ground but its
  State line **cites no releasing event** — a release
  standing on no record does not clear an act.

A gate whose Scope terms settle the question the other
way — stated scope, no term in common — is settled
out whatever its state: the deterministic half is
allowed to finish. A RELEASED gate with its citation
standing whose scope covers the act is named as a fact
and blocks nothing. An *uncited* override does not
stand (gates-check's own words), so a covering gate
carrying one still blocks, with the fact named.

**The check's boundaries are the point.** It never
releases a gate, never edits the registry, and never
dispatches anything itself: it reads the registry fresh
and returns a verdict a dispatcher gates on. The
registry path resolves exactly as gates-check's does —
``--registry`` (the config is then not loaded at all),
then the ``gates:`` path in design/status.yaml, then
``gates.md`` at the watching tree's root.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status gate-check`` is a **read** — it writes nothing
and moves no watermark.
"""
from __future__ import annotations
from .terms import (
    REGISTRY_REL,  # noqa: F401
    STANDING,  # noqa: F401
    act_terms,  # noqa: F401
    classify,  # noqa: F401
    normalize_term,  # noqa: F401
    scope_terms,  # noqa: F401
)
from .verdict import (
    PROVENANCE,  # noqa: F401
    compute_verdict,  # noqa: F401
    gate_check,  # noqa: F401
    run_gate_check,  # noqa: F401
    unverified_verdict,  # noqa: F401
    verdict_lines,  # noqa: F401
)
