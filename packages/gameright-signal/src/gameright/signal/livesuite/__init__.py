"""The live suite (GR #3028): one continuous real-world
scenario run from a single surface on the live db through
the standing routes, one leg per NOTIFY channel, each leg
fired through its real sender and verified at its outcome.

The suite is a setup act and, after setup, the diagnostic:
a surface type runs it at its initial setup to prove it can
perform the entire signal chain live through its own
ingress and egress drivers, and a lost message is tracked
down by re-running its legs against the live state. The
legs are the scoping unit on a failure, never the run's
shape: the run is one scenario from start to finish, its
specimens are ordinary workers stood through the ordinary
seating write, and its assertions read the standing
records — the suite writes nothing by hand that a sender
would not write.

On a leg's failure the run scopes (`--legs`), files its
own mechanically written repro carrying the required
command line, and enrolls in its own notify for that
issue's closure through the wiring form; the `wait` act
stands on the delivery. A full clean run is the suite's
done condition.
"""
from __future__ import annotations

from .runner import LEG_ORDER, Run, run_suite, wait_for_issue

__all__ = ["LEG_ORDER", "Run", "run_suite", "wait_for_issue"]
