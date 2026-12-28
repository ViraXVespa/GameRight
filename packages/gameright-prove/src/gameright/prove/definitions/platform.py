"""The prove command definition: platform."""
from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, read_form, value


def register_platform(registry: Registry) -> None:
    registry.register(
        Command(
            name="platform",
            group="prove",
            help="Run a tree's platform sweep (issue #2291): the cases design/platform_cases.yaml declares for the running platform (linux, windows or macos), each a command line or a list of test modules moved out of the per-change suites. A failing case whose known issue is still open reports KNOWN; once the issue is closed the case must pass. The prove umbrella never runs these cases.",
            handler="gameright.prove.platformcases:platform_cmd",
            args=(
                Arg("root", help="Tree to sweep (default: the project tree the working directory is in)."),
                Arg("case", help="Run only this case."),
                Arg("list", kind="flag", help="List the declared cases without running them."),
                Arg("python", help="Interpreter for test modules and {python} (default: this one)."),
                Arg("timeout", type="int", default=900, help="Seconds allowed per case (default 900)."),
                Arg("jobs", type="int", default=1, help="Cases run at once (default 1)."),
                Arg("out", help="Also write the sweep's report as JSON to this path."),
            ),
            access=lambda a: bool(value(a, "out")),
            posture=read_form(
                (("out", None),), "the sweep, without the report file",
                specimens=({"out": "platform.json"}, {})),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_platform
