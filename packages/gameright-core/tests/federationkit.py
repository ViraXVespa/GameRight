import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.registry import (
    ENTRY_POINT_GROUP,
    GROUP_NAMES,
    GROUP_PROVIDERS,
    Command,
    Registry,
    load_registry,
)




def _fake_provider(registry: Registry) -> None:
    registry.register(
        Command(
            name="frobnicate",
            group="look",
            help="A third-party toolset's command.",
            handler="fake_toolset:frobnicate",
        )
    )
