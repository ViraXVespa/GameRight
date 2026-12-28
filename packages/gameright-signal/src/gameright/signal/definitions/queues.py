from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry, stand_down
from .standup import _cmd


def _register_5(registry: Registry) -> None:
    registry.register(_cmd(
        "queue-wait",
        "Wait on one job in a resource's queue (issue #1726) and report its outcome; the fields carry the wait's exit code in the laptop queue's discipline (0 succeeded, the job's own code on failure, 3 refused, 2 timeout or unknown).",
        "queue_wait_cmd",
        args=(
            Arg("config", help="Queue config JSON (default: the packaged entries)."),
            Arg("resource", required=True, help="The resource entry's name."),
            Arg("job", required=True, help="The job id to wait on."),
            Arg("timeout", type="float", help="The wait's bound in seconds (default: no bound)."),
            Arg("tail", type="int", default=0, help="Lines of the job's log to print at the end (default 0)."),
        ), access="read",
    ))
    registry.register(_cmd(
        "queue-run",
        "One runner pass over a resource's queue (issue #1726): admit queued jobs while the entry's cap leaves room. --serve keeps the runner standing, passing on its interval.",
        "queue_run_cmd",
        args=(
            Arg("config", help="Queue config JSON (default: the packaged entries)."),
            Arg("resource", required=True, help="The resource entry's name."),
            Arg("serve", kind="flag", help="Keep passing until interrupted."),
            Arg("interval", type="float", default=2.0, help="Seconds between passes under --serve (default 2)."),
        ), access="write", posture=stand_down(
        "The signal queue-run surface", "its runner's admissions and job starts"
    ),
    ))

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_5
