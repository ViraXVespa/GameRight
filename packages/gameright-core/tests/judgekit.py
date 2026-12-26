import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import __version__, cli, judge
from gameright.core.registry import Command, Registry






def _record(name, version="1.2.3", files=(), editable_root=None):
    return judge.DistRecord(
        name=name,
        version=version,
        files=frozenset(files),
        editable_root=editable_root,
    )


class _StubDist:
    """A distribution reduced to its direct_url.json text."""

    def __init__(self, text):
        self._text = text

    def read_text(self, name):
        if name != "direct_url.json" or self._text is None:
            raise OSError("no such metadata")
        return self._text


HANDLER_SOURCE = """
RAN = []

def handler(ctx):
    RAN.append(True)
    ctx.out.line("the check ran")
    return "PASS", {"checked": 1}
"""


def _fake_prove_provider():
    def register(registry: Registry) -> None:
        registry.register(
            Command(
                name="fixture-check",
                group="prove",
                help="A fixture check command.",
                handler="fake_checks:handler",
            )
        )
        # The group's about listing, registered the way every real
        # toolset registers it: the shared about handler.
        registry.register(
            Command(
                name="about",
                group="prove",
                help="Describe the prove phase group and list its commands.",
                handler="gameright.core.definitions:about",
            )
        )

    return register


def _record_with_source(name, source_root, files=(), editable_root=None):
    return judge.DistRecord(
        name=name,
        version="1.2.3",
        files=frozenset(files),
        editable_root=editable_root,
        source_root=source_root,
    )


def _git(path, *args):
    import subprocess

    return subprocess.run(
        ["git", "-C", str(path), *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _repo(path, commits):
    """A git repo at path standing at the last of `commits`
    (one empty commit per message); returns the head shas."""
    import subprocess

    path.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    _git(path, "config", "user.email", "judge-tests@example.invalid")
    _git(path, "config", "user.name", "Judge Tests")
    heads = []
    for message in commits:
        _git(path, "commit", "-q", "--allow-empty", "-m", message)
        heads.append(_git(path, "rev-parse", "HEAD"))
    return heads
