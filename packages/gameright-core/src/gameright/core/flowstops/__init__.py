"""The flow declaration's stop half: the routing table
(issue #749).

The declaration (the flow check's module) names the steps;
this module names what happens when a step stops. A run
stops when a step returns an outcome the pipeline cannot
simply proceed past, and before this build the routing of
those stops lived in prose and in one hand-built loop: the
corrective re-entry (issue #611) is exactly one row of the
table this module makes data — prove's FAIL verdict routes
to one re-entry of implement — built by hand inside the
runner because the table did not exist.

The table stands beside the steps in the same declaration,
a top-level stops mapping of step name to outcome rows:

    stops:
      gather:
        failed: retry
      prove:
        fail:
          route: re-enter
          step: implement
        unproved:
          route: park
          question: ...
          recommendation: ...
          default: ...
          deadline: ...

**The outcome vocabulary is the run record's.** Every step
can return ``failed`` — the step could not complete, and
its product does not stand. The prove step (the step named
prove carrying a prove implementation, the one the prove
binding runs) can additionally return a verdict: ``fail``
(the step stands done and its verdict is FAIL — a harness
state is not a verdict, and the table keeps the two words
distinct) and ``unproved`` (done, and nothing was judged).
The remaining record states are not stops: done proceeds,
a prove PASS proceeds, skipped is a recorded absence the
plan already accounts for, and awaiting is the assignment
state mid-contract, completed by the same command's
deposit — none of them routes anywhere.

**The dispositions are three.** ``retry`` — run the step
once more; it carries no payload, because its bound is its
meaning. ``re-enter`` — re-enter a named step, declared
earlier than the row's own step (re-entry enters a step
that has already run; the corrective edit's row is prove
routing to implement). ``park`` — stop the run and put the
stop to a person, carrying all four of its parts: a
question, a recommendation, a default, and a deadline. A
park missing any part is not a park but a hang with better
manners, and the read refuses it.

**One row is built in and no declaration writes it: the
same stop twice parks.** A stop that returns after its
row's disposition is spent — the retry used, the re-entry
answered and the verdict still FAIL — parks, with the
stop itself as the question. The scar reading from the
prior art is heeded whole: a model never loops on its own
mistake.

**Coverage is the check's, and it is total over a declared
table.** When a declaration carries a table, every outcome
every enabled step can return must carry a row — an
unrouted stop is a defect the flow check names, not a hang
a run discovers. Rows drift the other way too, and drift
is named the same way: a row for a step the declaration
does not declare, or for an outcome the step cannot
return, refuses. A disabled step owes no rows (it returns
its recorded absence, not a stop); rows written for one
stand ready for its return. A declaration with no table
stands as it always has — the check names the absence on
its face, and the stops route by no table.

Prior art: Atlas ADE's conductor routes every stop its
board walk returns through a route file, rows matched
most-specific first, and its land and graph checks refuse
a route that has drifted from the stops the driver can
return. GameRight's improvements on the form: the rows
name steps and outcomes from the declaration's own
vocabulary rather than command strings, the coverage is
proved against the outcomes the steps can return by
construction, and the recurrence rule is a stated row of
the table rather than a property of the walker. ADE is
thanked in the credits page.

MCP classification: no command of its own — the table is
read by the flow check and the flow steps view, both
already classified read.
"""
from __future__ import annotations
from .dispositions import (
    DISPOSITIONS,  # noqa: F401
    PARK_KEYS,  # noqa: F401
    STEP_OUTCOME,  # noqa: F401
    VERDICT_IMPLS,  # noqa: F401
    VERDICT_OUTCOMES,  # noqa: F401
    VERDICT_STEP,  # noqa: F401
    step_outcomes,  # noqa: F401
)
from .stops_read import (
    absence_lines,  # noqa: F401
    route_lines,  # noqa: F401
    stops_read,  # noqa: F401
)
