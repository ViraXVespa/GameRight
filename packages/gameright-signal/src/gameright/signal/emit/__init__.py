"""The dispatch/finish wrapper (plan §3.3; issue #1018): the
shipped producer of the house's worker emissions.

One act, run by a desk at the moment of movement — the same act
that dispatches a worker or closes one out builds one record,
in the adapter's contract shape:

    {"act": "started" | "finished",
     "worker": {the WorkerRecord the wrapper reports},
     "proof_ref": "the finish's proof (finished only)"}

and carries it into the layer in the act itself (GR #2820):
the record derives through the shipped deriver — the intake's
single conversion point — and the derived event publishes
through the serve's signed ``/events`` route under the
emitting surface's credential, the carriage the deliveries
ride. No file and no poller stands in the path: the act
reports the serve's answer, or fails in plain words having
written nothing. The layer's dedupe on the derived key is
the backstop if an act is ever fired twice. (The retired
carriage — an append to a deployment's emissions file, a
poller tailing it into the layer — stands in git history
and on GR #2820's face; the adapter's emissions intake
stands for the stores that carry that shape, a surface's
own local store among them.)

The worker's own viewer line is part of the act, as the
deployment form stated it under #951: required on both
acts, at most the envelope's limit, refused over it and never
trimmed — an emission without its line is incomplete, and the
refusal names what is missing or the count it carries.

The worker's GUIP phase (#1079) is the act's optional half:
stated with ``--phase`` where the worker knows the step it
stands in — the started states the step it takes the work up
in, a finished the step the work ended in — and refused in
plain words where the named step is not one of the loop's
four. An emission without one is complete as it stands; the
wrapper states nothing on a silent worker's behalf.

The worker's door (#1157, re-derived by #1229) is the act's
other optional half: a door of the carried map
(``design/routes.yaml``) — the door the work's address
resolves to — stated with ``--door`` by the dispatching
desk on both acts, as the door's name or as the
``door.job`` address the work was dispatched under. The
wrapper resolves the statement against the standing tree's
map (``doorresolve``): a statement that resolves rides the
record as the door alone; a statement a standing map does
not declare is refused in plain words and nothing is
written; where no map stands, the statement cannot
resolve, the emission lands carrying no door, and the
act's own lines say so. The name's form stands under the
envelope's grammar (``door_refusal``) before any of it.
An emission without one is complete as it stands; the
wrapper names no door on a silent desk's behalf.

The worker's read-only standing (#1453) is stated with
``--readonly`` on the started act where the dispatching
desk dispatches a read/measure/report-only worker: the
record carries the standing, the runtime adapter carries
it into the started event's refs, and the pool-staffing
comparison excludes the worker from its counted set. A
finished act states nothing — the class stands from the
start that stated it.

The flag acts (#1693) are the wrapper's other two: the
surface that sees a worker stopped by an execution-risk
flag emits ``flag-stopped`` in the act — the flag's
species (``--species``: review-checkpoint or approval),
the act the flag blocked (``--act-blocked``, in plain
words), and the tree the seat stood in (``--tree``) — and
the surface that clears the stop emits ``flag-cleared``
with the clearance's form (``--clearance``: re-seat, or
review-pass) — and, where the stop's species is approval,
the record that the owner's word was given
(``--owner-word``: given): her word is the authority the
clearance answers to, not a third form beside the two.
The record's shape carries the act's own moment beside
the worker record:

    {"act": "flag-stopped" | "flag-cleared",
     "worker": {the WorkerRecord the wrapper reports},
     "flag": {the stop's species, act and tree, or the
              clearance's form},
     "at": the act's epoch moment}

No field of either record can carry the flag notice's
text or the flagged content: the form states that a flag
stood, what kind it was, and what it stopped — nothing it
was about. A flag act missing its form's fields is
refused in plain words and nothing is written, on the
standing acts' own terms.
"""
from __future__ import annotations
from .run import run_emit  # noqa: F401
