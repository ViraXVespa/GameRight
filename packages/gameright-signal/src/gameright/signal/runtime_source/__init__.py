"""The live file-backed runtime source (plan §3.3; issue #1018).

The runtime writes the same record it keeps in its store as
plain files: one folder per agent under a root the deployment
configures, each holding ``sessions/<session>.jsonl`` — one
transcript per session, appended live. This source reads those
files and returns the runtime's workers in ``sources.py``
records, so the runtime adapter's observed poll cross-checks
the reported path against the runtime's own writing, with no
store connection and no agent in the read path. The house
deployment's worker reader (stated on #951) is this
source's specimen; the stated forms below are its, carried
into product form.

- **Folders state workers.** A worker is a session joined
  to a spawner by a spawn record: a parent's transcript carries
  its own ``subagent.spawn`` outputs as JSON carrying the
  child's ``agent_id``, whole — the same id that names the
  child's folder, its session, and its journal ``worker``
  field. Parentage is therefore file-native at any depth, and
  the record's ``parent`` is the spawning session's id.
- **A session's own items state its lifecycle.** A
  transcript opens with items inherited from its parent,
  re-stamped (``created_at`` becomes the forking session's
  birth) while ``row_created_at`` stays invariant. An item is
  the session's own iff ``row_created_at`` >= the session's
  ``created_at`` (−2 s). A forked spawn record can never
  mis-join; a forked call can never stand as the child's
  heartbeat. The last own item's moment is the record's
  ``last_heartbeat``.
- **Finishes state from the parents' handoffs.** The
  runtime writes a completion handoff into the parent's
  transcript at the child's true finish; the source extracts
  the header's three fields (worker id, status word,
  completed-at) and nothing else — the report body is never
  read into a record. The header's status words are looser
  than the store's ("complete" for "completed") and are
  normalized onto the store's vocabulary. A worker with no
  handoff reads ``running``: its death, when it comes, is the
  adapter's heartbeat-missed derivation over the standing
  ``last_heartbeat`` — the one derivation path for death
  (§5 #4), not a second one here.
- **Per-file cursors state the frontier.** Each file is
  read incrementally: the cursor is (byte offset, high-water
  seq), only complete lines are consumed, and ``frontier()``
  exposes where every file's read stands. A fresh process
  re-reads from each file's start and rebuilds the same
  records — the read is a pure function of the files; the
  cursors are its efficiency, never its meaning.
- **The label derives at the join.** A worker's work label is
  derived from its own task brief, which rides the same spawn
  record that joins it (the call's ``items`` text over its
  ``message``): the brief's first heading or substantive line
  (a leading ``TASK:`` / ``[Subagent Task]`` dispatch prefix
  is scaffolding and is stripped), cut at the first clause
  boundary at parenthesis depth zero that leaves a phrase of
  at least three words — a colon flanked by digits is a time,
  not a clause — and passed through reader-screen-v1: a first
  line carrying anything credential-shaped yields NO label,
  and a cut label over the screen's 120-character cap yields
  none either. A name is refused, never trimmed; no label is
  stated where the brief yields no clean first line.
- **Presence is automatic; the declared map only names.**
  Which desk a worker belongs to is read from its lineage
  root. The ``sub_contacts`` map the deployment declares
  (root agent id → desk name) names the desk where it
  speaks — but a lineage the map does not name still stands
  present, under the presence key the lineage itself
  carries: the root's own agent id (``presence_key``).
  Presence never waits on a declaration (GR #1323: the
  Author's correction — it is automatic whenever an agent
  is in the signal chain; configuration names and scopes,
  it never gates). Transcripts state no issue ref, and
  the record carries none.

What this source does not state: the ``worker.activity``
event form. The transcripts carry the calls, and the deployment
reader relays them as activity today; that stream is an event
vocabulary of its own whose product adoption is a separate
stated form (recorded on #1018), not a lifecycle record's
side effect.
"""
from __future__ import annotations
from .handoff import (
    OWN_EPSILON,  # noqa: F401
    STATUS_WORDS,  # noqa: F401
    _parse_handoff,  # noqa: F401
)
from .labels import (
    _KEY_PREFIX,  # noqa: F401
    _LONG_RUN,  # noqa: F401
    _SECRET_VALUE,  # noqa: F401
    _brief_text_of,  # noqa: F401
    derive_label,  # noqa: F401
)
from .sessions import (
    SessionFilesSource,  # noqa: F401
    presence_key,  # noqa: F401
)
