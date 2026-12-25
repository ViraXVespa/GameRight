import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))







NOW = datetime(2026, 12, 13, 22, 0, 0, tzinfo=timezone.utc)


QUOTE = "Use new verbs. The campaign is inconsequential."


COMMENT_URL = (
    "https://github.com/ViraXVespa/GameRight/issues/524"
    "#issuecomment-7682283269"
)


COMMENT_PATH = "repos/ViraXVespa/GameRight/issues/comments/7682283269"


COMMENT_BODY = (
    "## The Author's verdict\n\n"
    f'Verbatim: "{QUOTE}"\n\nSettled by her words.\n'
)


REGISTRY = """\
# Approval Gates — fixture

## G-1 · The standing gate
- **Held work:** the held thing.
- **Gate:** the Author's certification.
- **State:** WAITING.

## G-2 · The released gate
- **Held work:** the sent thing.
- **Gate:** the Author's word.
- **State:** RELEASED — her ruling, 2026-12-13, on #524.
"""


def entry_text(
    *,
    authority=COMMENT_URL,
    quote=QUOTE,
    target="GameRight desk",
    date="2026-12-13",
    gates="none",
    scope="Build the thing the verdict names.",
    title="Dispatch — the build",
):
    lines = [f"# {title}", ""]
    if authority is not None:
        lines.append(f"- **Authority:** {authority}")
    if quote is not None:
        lines.append(f"> {quote}")
    if target is not None:
        lines.append(f"- **Target:** {target}")
    if date is not None:
        lines.append(f"- **Date:** {date}")
    if gates is not None:
        lines.append(f"- **Gates:** {gates}")
    lines.append("")
    if scope is not None:
        lines.append("## Scope — main's gloss (not her words)")
        lines.append("")
        lines.append(scope)
    return "\n".join(lines) + "\n"


def fake_gh(bodies):
    def _fake(*args):
        # args: ("api", "repos/owner/repo/issues/comments/1")
        return bodies.get(args[-1])

    return _fake


SOUND_GH = fake_gh({COMMENT_PATH: {"body": COMMENT_BODY}})


def write_store(root: Path, entries: dict[str, str], *, readme=True):
    store = root / "dispatch.d"
    store.mkdir(parents=True, exist_ok=True)
    if readme:
        (store / "README.md").write_text(
            "# The dispatch store\n\nOne entry per dispatch.\n",
            encoding="utf-8",
        )
    for name, text in entries.items():
        (store / f"{name}.md").write_text(text, encoding="utf-8")
    return store


def write_registry(root: Path, text=REGISTRY):
    path = root / "gates.md"
    path.write_text(text, encoding="utf-8")
    return path
