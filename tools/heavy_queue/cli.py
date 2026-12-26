import argparse
from .home import configure_home, resolve_home
from .jobs import consume, hands, status, submit, wait_for
from .runner import run_one, runner
from .settings import settings_cmd


def main():
    ap = argparse.ArgumentParser(prog="heavy-queue.py")
    ap.add_argument(
        "--home",
        help="the queue home (default: GAMERIGHT_HEAVY_QUEUE_HOME, "
             "else ~/.gameright/heavy-queue)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("submit")
    p.add_argument("--by", required=True)
    p.add_argument("--worker", default="",
                   help="the worker id the queue tracks this job by")
    p.add_argument(
        "--door", required=True,
        help="the door the job is submitted under: a name "
             "in design/routes.yaml, not a task-group label. "
             "The queue records the name; it does not read "
             "the map")
    p.add_argument("--desk", default="",
                   help="the desk the wait signal names; the door, "
                        "when a submission does not name one")
    p.add_argument("--need", default="",
                   help="the PR or issue a suite's result feeds")
    p.add_argument("--class", dest="job_class", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--command")
    p.add_argument("--wait", action="store_true")
    p.add_argument("--wait-timeout", type=int, default=0)
    p.add_argument("--tail", type=int, default=20)
    p.add_argument("rest", nargs=argparse.REMAINDER)
    p.set_defaults(fn=submit)

    p = sub.add_parser("wait")
    p.add_argument("job_id")
    p.add_argument("--timeout", type=int, default=0)
    p.add_argument("--tail", type=int, default=20)
    p.set_defaults(fn=lambda a: wait_for(a.job_id, a.timeout, a.tail))

    p = sub.add_parser("status")
    p.add_argument("job_id", nargs="?")
    p.set_defaults(fn=status)

    p = sub.add_parser("settings")
    p.add_argument("--enforcement", choices=("on", "off"))
    p.add_argument("--cap", type=int)
    p.add_argument("--wait-bound", dest="wait_bound", type=int)
    p.set_defaults(fn=settings_cmd)

    p = sub.add_parser("consume")
    p.add_argument("--event", required=True,
                   help="one landing journal event as JSON "
                        "(a path, or - for stdin)")
    p.set_defaults(fn=consume)

    p = sub.add_parser("hands")
    p.add_argument("--worker", required=True)
    p.set_defaults(fn=hands)

    p = sub.add_parser("_runner")
    p.set_defaults(fn=lambda a: runner())

    p = sub.add_parser("_run-one")
    p.add_argument("job_id")
    p.set_defaults(fn=lambda a: run_one(a.job_id))

    args = ap.parse_args()
    configure_home(resolve_home(args.home))
    rest = getattr(args, "rest", None)
    if rest and rest[0] == "--":
        args.rest = rest[1:]
    return args.fn(args)
