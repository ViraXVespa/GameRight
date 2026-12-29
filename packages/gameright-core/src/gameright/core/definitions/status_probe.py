"""Core's status probe definition (issue #963)."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, STAND_DOWN, handler_wired


def register_status_probe(registry: Registry) -> None:
    registry.register(
        Command(
            name="probe",
            group="status",
            help="The reporting-chain probe suite (issue #963): with no --run, write the probe set's five-part records to the ledger (--ledger) before any injection exists; with --run, execute a named subset against a scratch watch root — known-answer injections at the chain's sources, every downstream read surface checked against the injected truth, the divergence ledger as the exit. A probe whose machinery malfunctioned is invalid and files nothing.",
            handler="gameright.core.statusprobe:probe",
            args=(
                Arg(
                    "ledger",
                    help="The probe ledger file: the set's records, the runs, and the divergences stand in it.",
                ),
                Arg(
                    "run",
                    kind="flag",
                    help="Execute the probe set (a named subset with --probe) instead of only writing the ledger.",
                ),
                Arg(
                    "root",
                    help="The scratch watching tree for a run: holds its own design/status.yaml and state, so no live requester's packet or watermarks move (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="The scratch requester whose profile the run reads (default: 'probe963').",
                ),
                Arg(
                    "deployment",
                    help="The standing signal deployment directory: the emissions' route and the db read's source (default: GAMERIGHT_SIGNAL_DEPLOYMENT).",
                ),
                Arg(
                    "probe",
                    many=True,
                    help="Run only this probe id (P1, P2, P3, P4, P5); repeatable. P5 also needs --pr.",
                ),
                Arg(
                    "pr",
                    type="int",
                    help="The PR P5 judges: the course's own build PR, a real PR with a known head.",
                ),
                Arg(
                    "agent",
                    help="The claiming agent name P1 posts in the §3 grammar (default: 'probe-963').",
                ),
                Arg(
                    "worker",
                    help="The worker name P2's emissions carry (default: 'gr-963-probe').",
                ),
            ),
            access="write",
            posture=handler_wired(STAND_DOWN),
        )
    )


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_status_probe
