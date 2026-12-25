from __future__ import annotations
from pathlib import Path
from .catalog import GITHUB, PYPI
from .page import _esc


def command_package(dept: dict, framing_cmd: dict) -> str:
    """The distribution that ships a command.

    A department's ``package`` is the default for its commands; a
    command whose group is served by more than one distribution (the
    Godot halves of look and prove, core's commands inside the doc
    and prove groups) carries its own ``package`` in its framing
    entry. The declared mapping is pinned against entry-point
    discovery in tests/test_showcase.py — the same discipline core's
    GROUP_PROVIDERS lives under — because this generator also runs
    where no toolset is installed (the Pages workflow regenerates
    the site with a bare python3).
    """
    return framing_cmd.get("package", dept["package"])


def command_docs(dept: dict, framing_cmd: dict) -> str:
    """The docs page that actually covers a command (see command_package)."""
    return framing_cmd.get("docs", dept["docs"])


def _card(command: dict, dept: dict, framing_cmd: dict, examples: dict[str, str]) -> str:
    parts = [
        f'<article class="card" id="cmd-{command["id"].replace(" ", "-")}" '
        f'data-command="{_esc(command["id"])}">',
        f"<h3><code>{_esc(command['name'])}</code></h3>",
        f"<p>{_esc(command['help'])}</p>",
    ]
    example_names = framing_cmd.get("examples", [])
    if example_names:
        parts.append('<p class="label">What it looks like when it works</p>')
        for name in example_names:
            parts.append(f"<pre>{_esc(examples[name].rstrip())}</pre>")
        parts.append(
            '<p class="who">Real output, captured from an actual run '
            "(see tools/showcase/README.md for how captures are made).</p>"
        )
    else:
        parts.append('<p class="label">What it produces</p>')
        parts.append(f"<p>{_esc(framing_cmd['produces'])}</p>")
    parts.append('<p class="label">Who it is for</p>')
    parts.append(f'<p class="who">{_esc(dept["who"])}</p>')
    package = command_package(dept, framing_cmd)
    docs = command_docs(dept, framing_cmd)
    docs_label = dept["group"] if docs == dept["docs"] else Path(docs).stem
    parts.append('<p class="label">Try it</p>')
    parts.append(
        f'<p class="try"><code>pip install {_esc(package)}</code> '
        f'(or <code>pip install gameright</code> for everything) · '
        f'<a href="{GITHUB}/blob/main/{_esc(docs)}">the {docs_label} docs</a> · '
        f'<a href="{PYPI}/{_esc(package)}/">PyPI</a></p>'
    )
    parts.append("</article>")
    return "\n".join(parts)
