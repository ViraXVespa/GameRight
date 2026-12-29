import io
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli
from gameright.core.registry import (
    GROUP_NAMES,
    GROUPS,
    Arg,
    Command,
    Registry,
    load_registry,
)






def run_cli(argv, log_root):
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=Path(log_root))
    return code, stream.getvalue().splitlines()


def _full_surface() -> bool:
    """Every built-in toolset installed (the full-install CI job).

    A single-package install is a supported configuration with a
    smaller registry (the step-7 independence legs run each
    package's suite alone); tests that assert against the whole
    federated surface skip there and run in the full-install job.
    """
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


def _fake_provider(group, *names):
    """A registrar standing in for an installed toolset's provider."""

    def register(registry: Registry) -> None:
        for name in names:
            registry.register(
                Command(
                    name=name,
                    group=group,
                    help=f"A {group} command from a fake toolset.",
                    handler="fake_toolset:handler",
                )
            )

    return register


# The three documented install shapes, as provider sets over core's
# own commands: nothing extra (core-only), the generic toolsets'
# groups (doc/look/prove providers), and every group served (full).
GENERIC_PROVIDERS = [
    _fake_provider("doc", "about", "roadmap"),
    _fake_provider("look", "about", "context"),
    _fake_provider("prove", "about", "contracts"),
]


FULL_PROVIDERS = GENERIC_PROVIDERS + [
    _fake_provider("lint", "about", "split"),
    _fake_provider("shot", "about", "inspect"),
    _fake_provider("media", "about", "clip"),
    _fake_provider("img", "about", "info"),
    _fake_provider("ship", "about", "export"),
    _fake_provider("bench", "about", "frame"),
    _fake_provider("signal", "about", "setup"),
    _fake_provider("look", "scenes"),  # a second provider in one group
]
