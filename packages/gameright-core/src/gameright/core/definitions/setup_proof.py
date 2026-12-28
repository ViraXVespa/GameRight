"""Core's setup command definitions, from ``setup proof`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, flag, read_form


def register_setup_proof(registry: Registry) -> None:
    registry.register(
        Command(
            name="proof",
            group="setup",
            help="The setup proof record in SETUP_NOTES.md (issue #539): the closing checks' verdicts stand while their inputs stand, so a returning session does not re-run what is already proved. --check recomputes each closing check's input fingerprint without running any check and renders per step PROVED (skip), STALE (naming the changed input group), FAILED (a recorded failure is never skipped), UNRECORDED, EXCLUDED (prove deps and the step-2 lookups, named in docs/adopting.md) or ABSENT (not in this install); --record runs only the STALE, FAILED and UNRECORDED steps and rewrites the machine-kept block between the gameright-proof markers. --run runs the closing set whole (issue #730): the owed recorded steps run and are recorded as --record runs them, PROVED steps stand on their recorded verdicts, and the EXCLUDED steps run with the set — prove deps, the two lookups on the session's --name/--keyword choices, and a shared tree's coordination steps — every verdict printed as rendered, closing PASS when every step that took part rendered healthy and FAIL naming the steps that did not. The installed gameright version is an input to every step: a version change invalidates the whole record. The closing set follows the scenario recorded in SETUP_NOTES.md (issue #556): a tree serving the shared profile adds the coordination verification steps (status claims-check, status decisions-check, status gates-check) as EXCLUDED steps — always re-run, never skipped — and a solo tree's set never carries them. The three modes do not combine. With no flag, the read (--check) runs.",
            handler="gameright.core.setupproof:proof",
            args=(
                Arg(
                    "root",
                    help="Repo tree whose SETUP_NOTES.md carries the record (default: the project tree the working directory is in).",
                ),
                Arg(
                    "check",
                    kind="flag",
                    help="Read only: recompute the fingerprints, render each step's state, run nothing (the default).",
                ),
                Arg(
                    "record",
                    kind="flag",
                    help="Run the steps that are STALE, FAILED or UNRECORDED — never a PROVED one — and rewrite the proof block with their fresh verdicts and fingerprints.",
                ),
                Arg(
                    "run",
                    kind="flag",
                    help="Run the closing set whole: the owed recorded steps (recorded as they run; PROVED steps stand) plus every never-skipped step this install carries, each verdict printed as rendered, closing with the set's verdict.",
                ),
                Arg(
                    "name",
                    help="The fresh name the closing run's look xref step looks up — a name from the tree's own code, the session's choice (--run only).",
                ),
                Arg(
                    "keyword",
                    help="The keyword the closing run's look context step assembles context for — the session's choice (--run only).",
                ),
            ),
            access=lambda a: flag(a, "record") or flag(a, "run"),
            posture=read_form(
        (("record", False), ("run", False)), "the proof read, unrecorded", specimens=({"record": True}, {})),
        )
    )
    registry.register(
        Command(
            name="install-check",
            group="setup",
            help="Read the installed GameRight distributions back and judge them against the expected version (issue #782): the install route's read-back, so a stale install is refused in plain words at install time instead of surfacing later as a gate that cannot pass. The expected version is --expect when named, else the version a GameRight checkout at --root carries, else the latest published release; when no source answers, the verdict is INFO naming the installed versions with the distance stated as unknown, never a fabricated pass. A distribution that is not installed is a stated fact (partial installs are the supported shape), and one ahead of the expected version is stated as ahead; what fails is an installed distribution behind the expected version — each refusal naming the installed version, the expected version, and the upgrade command (pip install --upgrade) that remedies it, because a plain pip install reports the installed version already satisfied and changes nothing. Writes nothing.",
            handler="gameright.core.setupinstall:install_check",
            args=(
                Arg(
                    "root",
                    help="Tree the expected version may be read from when it is a GameRight checkout (default: the project tree the working directory is in).",
                ),
                Arg(
                    "expect",
                    help="The version the route states as expected; wins over the checkout's version and the published line.",
                ),
            ),
            access="read",
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_setup_proof
