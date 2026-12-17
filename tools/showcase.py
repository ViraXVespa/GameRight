"""Generate the GameRight feature showcase site into ``site/``.

The showroom floor for issue #145: a static site, organized by the
visitor's problem (the canonical problem sets) with one page per
toolset department, where every command in the registry gets exactly
one feature card.

The floor is GENERATED, never hand-written:

- the departments and cards come from ``generated/catalog.md`` — the
  define-once registry's index — so the showroom can never claim a
  command the tool does not have;
- the framing (the four situations, who each department is for, the
  try-it routes, the support lines) lives in
  ``tools/showcase/framing.json``;
- the "what it looks like when it works" blocks are real captured
  command output in ``tools/showcase/examples/`` — verbatim, each
  carrying the RESULT line the command actually printed. A command
  with no honest capture carries a plain-words "produces" line in
  the framing instead; a command with neither fails the build.

The site also carries the signaling demo (issues #953, #962) under
``signaling/``: a page rendering the signaling journal as the
house at work — the desks by colour, their workers on their
work, and what is waiting. The page is a static shell that
fetches the live journal's serving endpoint at view time (the
Author's correction, 2026-12-17: the board's data path is the
live journal, not an export).

Validation is part of generation: every catalog command must be
framed (an example or a produces line) and every framing key must
name a real command, so a registry change cannot land without its
showroom card — the same discipline ``gameright.core.generate``
applies to the catalog itself.

Every page carries the producer stamp of the catalog it was
generated from (waste-audit R4) as an HTML comment — the producing
gameright version, the command count, and the registry fingerprint
the catalog itself is stamped with — so a floor regenerated from a
stale or truncated catalog is detectable from the pages themselves.
``--check`` verifies each page's stamp against the catalog's current
stamp and names both fingerprints when they disagree; a page with
no stamp fails as unstamped. This script is stdlib-only and runs
where no toolset is installed, so it reads the stamp from the
catalog text rather than importing the generator.

Usage:

    python3 tools/showcase.py            rewrite site/
    python3 tools/showcase.py --check    RESULT FAIL if site/ is stale

Output is deterministic (catalog order, no timestamps), stdlib-only,
and ends in the house RESULT grammar. The site is plain static
files: ``index.html``, one ``<group>.html`` per department,
``style.css`` and a ``.nojekyll`` marker. Deployment is a separate,
later step — see tools/showcase/README.md.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

GITHUB = "https://github.com/ViraXVespa/GameRight"
PYPI = "https://pypi.org/project"

STYLE_CSS = """\
:root {
  --ink: #1c2333;
  --muted: #5a6478;
  --paper: #f7f5f0;
  --card: #ffffff;
  --line: #ddd6c8;
  --accent: #8a5a19;
  --accent-soft: #f3e9d2;
  --code-bg: #141a26;
  --code-ink: #d8e0ee;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font: 16px/1.55 -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  color: var(--ink);
  background: var(--paper);
}
header.hero {
  background: var(--ink);
  color: #f2eee3;
  padding: 3rem 1.25rem 2.25rem;
}
header.hero .wrap, main .wrap, footer .wrap { max-width: 62rem; margin: 0 auto; }
header.hero h1 { margin: 0 0 .35rem; font-size: 2.4rem; letter-spacing: -.01em; }
header.hero .tagline { font-size: 1.2rem; color: #cfd6e4; margin: 0 0 1rem; }
header.hero .meta { color: #9aa5bb; font-size: .92rem; }
header.hero .meta a { color: #e8c87a; }
main { padding: 2rem 1.25rem 3rem; }
h2 { font-size: 1.45rem; margin: 2.2rem 0 .8rem; }
h2:first-child { margin-top: 0; }
p.lede { font-size: 1.08rem; }
.situation {
  background: var(--card);
  border: 1px solid var(--line);
  border-left: 5px solid var(--accent);
  border-radius: 6px;
  padding: 1rem 1.25rem;
  margin: 1rem 0;
}
.situation .visitor { font-weight: 650; font-size: 1.08rem; margin: 0 0 .45rem; }
.situation .visitor::before { content: "\\201C"; }
.situation .visitor::after { content: "\\201D"; }
.situation p { margin: .45rem 0; }
.proof { color: var(--muted); font-size: .93rem; }
.proof strong { color: var(--accent); text-transform: uppercase; font-size: .78rem; letter-spacing: .06em; }
.depts { display: flex; flex-wrap: wrap; gap: .5rem; margin-top: .6rem; }
.depts a, .chip {
  background: var(--accent-soft);
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: .22rem .8rem;
  font-size: .92rem;
  color: var(--ink);
  text-decoration: none;
}
.depts a:hover { border-color: var(--accent); }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(17rem, 1fr)); gap: 1rem; }
.dept {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: 1rem 1.1rem;
}
.dept h3 { margin: 0 0 .3rem; font-size: 1.12rem; }
.dept h3 a { color: var(--ink); text-decoration: none; }
.dept h3 a:hover { color: var(--accent); }
.dept p { margin: .3rem 0; color: var(--muted); font-size: .95rem; }
.card {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: 1rem 1.25rem;
  margin: 1rem 0;
}
.card h3 { margin: 0 0 .4rem; font-size: 1.05rem; }
.card h3 code { font-size: 1.02rem; }
.card p { margin: .45rem 0; }
.card .label {
  color: var(--accent);
  text-transform: uppercase;
  font-size: .75rem;
  font-weight: 700;
  letter-spacing: .06em;
  margin: .8rem 0 .25rem;
}
.card pre {
  background: var(--code-bg);
  color: var(--code-ink);
  border-radius: 6px;
  padding: .8rem 1rem;
  overflow-x: auto;
  font-size: .83rem;
  line-height: 1.45;
  margin: .3rem 0;
}
.card .who, .card .try { color: var(--muted); font-size: .94rem; }
.card .try code { color: var(--ink); }
code { font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace; }
nav.crumb { margin-bottom: 1rem; }
nav.crumb a { color: var(--accent); }
.strip {
  background: var(--accent-soft);
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: 1rem 1.25rem;
  margin: 1.5rem 0;
}
.strip ul { margin: .4rem 0; padding-left: 1.2rem; }
footer {
  border-top: 1px solid var(--line);
  padding: 1.5rem 1.25rem 2.5rem;
  color: var(--muted);
  font-size: .92rem;
}
footer a { color: var(--accent); }
"""

GENERATED_NOTE = "Generated by tools/showcase.py from generated/catalog.md — do not edit by hand."


# --------------------------------------------------------------------------
# producer stamp (R4) — read from the catalog, carried by every page
# --------------------------------------------------------------------------

# The stamp line ``gameright.core.generate`` writes into catalog.md.
# Duplicated here on purpose: this script runs on a bare python3
# where no toolset is installed, so it cannot import the generator.
_STAMP_TEXT_RE = re.compile(
    r"gameright (\S+) · registry: (\d+) commands · sha256: ([0-9a-f]{64})"
)


def catalog_stamp(text: str) -> dict | None:
    """The producer stamp in a text (a catalog, a generated page)."""
    match = _STAMP_TEXT_RE.search(text)
    if match is None:
        return None
    return {
        "gameright": match.group(1),
        "commands": int(match.group(2)),
        "registry_sha256": match.group(3),
    }


def stamp_text(stamp: dict) -> str:
    """The stamp as one line of text — the form the catalog carries,
    the pages carry, and the check messages quote."""
    return (
        f"gameright {stamp['gameright']} · registry: "
        f"{stamp['commands']} commands · sha256: {stamp['registry_sha256']}"
    )


# --------------------------------------------------------------------------
# catalog parsing
# --------------------------------------------------------------------------

_GROUP_RE = re.compile(r"^## (\w+) — (.*)$")
_COMMAND_RE = re.compile(r"^### `gameright ([^`]+)`$")


def parse_catalog(text: str) -> list[dict]:
    """[{group, blurb, commands: [{id, name, help}]}] in catalog order.

    A command's help is the first paragraph under its heading.
    """
    groups: list[dict] = []
    current: dict | None = None
    pending: dict | None = None
    paragraph: list[str] = []

    def flush_paragraph() -> None:
        nonlocal paragraph
        if pending is not None and paragraph and not pending["help"]:
            pending["help"] = " ".join(paragraph).strip()
        paragraph = []

    for line in text.splitlines():
        group_match = _GROUP_RE.match(line)
        command_match = _COMMAND_RE.match(line)
        if group_match:
            flush_paragraph()
            pending = None
            current = {
                "group": group_match.group(1),
                "blurb": group_match.group(2).strip(),
                "commands": [],
            }
            groups.append(current)
        elif command_match:
            flush_paragraph()
            name = command_match.group(1).strip()
            pending = {"id": name, "name": f"gameright {name}", "help": ""}
            if current is not None:
                current["commands"].append(pending)
        elif line.strip() == "":
            flush_paragraph()
        elif pending is not None and not pending["help"]:
            paragraph.append(line.strip())
    flush_paragraph()
    return groups


# --------------------------------------------------------------------------
# rendering
# --------------------------------------------------------------------------


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def _page(
    title: str,
    body: str,
    stamp: dict | None = None,
    *,
    stylesheet: str | None = "style.css",
    head_extra: str = "",
) -> str:
    stamp_comment = (
        f"<!-- producer: {stamp_text(stamp)} -->\n" if stamp is not None else ""
    )
    link = (
        f'<link rel="stylesheet" href="{stylesheet}">\n'
        if stylesheet is not None
        else ""
    )
    return (
        "<!DOCTYPE html>\n"
        f"{stamp_comment}"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{_esc(title)}</title>\n"
        f"{link}{head_extra}</head>\n<body>\n"
        f"{body}\n</body>\n</html>\n"
    )


def _footer(version: str) -> str:
    return (
        "<footer>\n<div class=\"wrap\">\n"
        f"<p>{GENERATED_NOTE}<br>\n"
        f"GameRight {version} · "
        f"<a href=\"{GITHUB}\">github.com/ViraXVespa/GameRight</a> · "
        f"<a href=\"{PYPI}/gameright/\">PyPI</a> · "
        f"<a href=\"{GITHUB}/blob/main/generated/catalog.md\">the full command catalog</a></p>\n"
        "</div>\n</footer>"
    )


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


def render_site(
    groups: list[dict],
    framing: dict,
    examples: dict[str, str],
    version: str,
    stamp: dict | None = None,
) -> dict[str, str]:
    """{relative path: content} for the whole site, deterministically."""
    departments = framing["departments"]
    framing_commands = framing["commands"]
    situations = {s["n"]: s for s in framing["situations"]}
    files: dict[str, str] = {}

    # --- department pages -------------------------------------------------
    for group in groups:
        dept = dict(departments[group["group"]])
        dept["group"] = group["group"]
        situation = situations[dept["situation"]]
        cards = "\n".join(
            _card(command, dept, framing_commands[command["id"]], examples)
            for command in group["commands"]
        )
        body = (
            "<main>\n<div class=\"wrap\">\n"
            '<nav class="crumb"><a href="index.html">← the showroom floor</a></nav>\n'
            f"<h2>gameright {group['group']} — {_esc(group['blurb'])}</h2>\n"
            f"<p class=\"lede\">{_esc(dept['who'])}</p>\n"
            '<div class="situation">'
            f"<p class=\"visitor\">{_esc(situation['visitor'])}</p>"
            f"<p>{_esc(situation['answer'])}</p>"
            "</div>\n"
            f"{cards}\n"
            "</div>\n</main>\n"
            f"{_footer(version)}"
        )
        files[f"{group['group']}.html"] = _page(
            f"GameRight — {group['group']}", body, stamp
        )

    # --- the floor (index) -------------------------------------------------
    situation_blocks = []
    for situation in framing["situations"]:
        chips = "\n".join(
            f'<a href="{name}.html">{name} — '
            f'{len(next(g for g in groups if g["group"] == name)["commands"])} commands</a>'
            for name in situation["departments"]
        )
        situation_blocks.append(
            '<section class="situation">\n'
            f"<p class=\"visitor\">{_esc(situation['visitor'])}</p>\n"
            f"<p>{_esc(situation['answer'])}</p>\n"
            f"<p class=\"proof\"><strong>Proof status</strong> — {_esc(situation['proof'])}</p>\n"
            f"<div class=\"depts\">{chips}</div>\n"
            "</section>"
        )
    dept_cards = []
    for group in groups:
        dept = departments[group["group"]]
        packages: list[str] = []
        for command in group["commands"]:
            package = command_package(dept, framing_commands[command["id"]])
            if package not in packages:
                packages.append(package)
        installs = " · ".join(
            f"<code>pip install {_esc(package)}</code>" for package in packages
        )
        dept_cards.append(
            '<div class="dept">'
            f"<h3><a href=\"{group['group']}.html\">gameright {group['group']}</a></h3>"
            f"<p>{_esc(group['blurb'])}</p>"
            f"<p>{len(group['commands'])} commands · answers situation "
            f"{dept['situation']} · {installs}</p>"
            "</div>"
        )
    total = sum(len(g["commands"]) for g in groups)
    support_items = "\n".join(
        f"<li>{_esc(line)}</li>" for line in framing["support_lines"]
    )
    try_items = "\n".join(
        f"<li>{_esc(line)}</li>" for line in framing["try_lines"]
    )
    body = (
        '<header class="hero">\n<div class="wrap">\n'
        f"<h1>{_esc(framing['product'])}</h1>\n"
        f"<p class=\"tagline\">{_esc(framing['headline'])}</p>\n"
        f"<p class=\"meta\">Version {version} · {total} commands in "
        f"{len(groups)} departments · every card on this floor is generated "
        "from the command registry's own catalog, so nothing here can "
        "promise a command the tool does not have.</p>\n"
        "</div>\n</header>\n"
        "<main>\n<div class=\"wrap\">\n"
        f"<p class=\"lede\">{_esc(framing['intro'])}</p>\n"
        "<h2>Start from your problem</h2>\n"
        + "\n".join(situation_blocks)
        + "\n<h2>The departments</h2>\n"
        '<div class="grid">\n'
        + "\n".join(dept_cards)
        + "\n</div>\n"
        '<div class="strip"><h2>What it runs on</h2>\n'
        f"<ul>{support_items}</ul>\n"
        f"<p>{_esc(framing['portability_line'])}</p></div>\n"
        '<div class="strip"><h2>Try it</h2>\n'
        f"<ul>{try_items}</ul></div>\n"
        "</div>\n</main>\n"
        f"{_footer(version)}"
    )
    files["index.html"] = _page(
        f"{framing['product']} — {framing['headline']}", body, stamp
    )
    files["style.css"] = STYLE_CSS
    files[".nojekyll"] = ""
    # The signaling demo (issues #953, #962): the page shell, under
    # signaling/ so the floor's own pages are untouched. The shell
    # fetches the live journal at view time; the generator renders
    # no feed for it.
    files["signaling/index.html"] = _signaling_page(stamp)
    return files


# --------------------------------------------------------------------------
# the signaling demo (issues #953, #962)
# --------------------------------------------------------------------------
#
# A Pages surface that renders the signaling journal as the house
# at work: the desks — each by its own colour — their workers
# visualized on the work in their hands, and what is waiting.
# #953 first shipped this home as a movement feed; the Author's
# verdict (2026-12-17) was that a feed is the plumbing, not the
# point, so #962 rebuilt the rendering around the fold: the
# journal folds per item, per worker, per desk, and the page
# renders current state only — never the stream. The design
# record is the plan's §6 record and the Author's phone writeup:
# desks as squares in distinct colours (similar colours
# separated), workers as triangles in shades of their desk's
# colour, depth levels Main Chat / +Desks / +Workers, and the
# animations-off state as the working state this build delivers.
#
# The page consumes journal events in the plan §3.6 envelope and
# nothing else; the envelope is the contract between this page and
# the prototype's journal (issue #952), which never share code.
# The board's data path is the live journal (the Author's
# correction, 2026-12-17): the generated page is a static shell
# that fetches the journal's serving endpoint at view time — the
# endpoint URL is the §13 settlement's to name, and the page's
# JOURNAL_URL constant is the one line that changes when it
# lands. The generator renders no feed for this page; an
# export-fed board is the lag the Author named as failure.
#
# Discipline the page is built under (plan §3.7/§4.5): current
# state is resolved live from GitHub when the page renders, never
# read from a maintained copy; a stale feed renders as stale,
# visibly — and the bar is seconds, so the banner fires at one
# minute; elapsed time counts only from a sourced start (a claim
# or a worker-start event in the journal), and anything else reads
# "elapsed unknown" rather than a fabricated number.

# The §3.6 envelope the journal's endpoint serves and the page
# folds. The generator no longer reads a journal — the tuple
# stands here as the contract's denomination in the codebase,
# and the demo's tests pin the page's feed shape against it.
ENVELOPE_FIELDS = (
    "event_id",
    "type",
    "occurred_at",
    "observed_at",
    "provenance",
    "ingress",
    "sub_contact",
    "worker",
    "repo",
    "refs",
    "summary",
    "source_hash",
)


SIGNALING_CSS = """\
:root {
  --ink: #ece9e0; --muted: #9aa1ad; --paper: #101216; --card: #1a1d24;
  --card2: #22262f; --line: #333947;
  --move: #43b581; --wait: #e0a52e; --blocked: #e0524d; --idle: #7a8191;
  --merged: #8f7ff5;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--paper); color: var(--ink);
  font: 16px/1.5 -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}
.sig-head, .sig-main, .sig-foot { max-width: 620px; margin: 0 auto; padding: 0 14px; }
.sig-head { padding-top: 18px; }
h1 { font-size: 22px; margin: 0 0 2px; }
.sub { color: var(--muted); margin: 0 0 10px; font-size: 14px; }
.monitors { display: flex; gap: 8px; flex-wrap: wrap; margin: 0 0 10px; }
.monitor {
  flex: 1 1 70px; background: var(--card); border: 1px solid var(--line);
  border-top: 3px solid var(--mc, var(--line)); border-radius: 8px;
  padding: 6px 10px 4px; min-width: 70px;
}
.monitor b { display: block; font-size: 20px; line-height: 1.15; }
.monitor span { font-size: 11px; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); }
.depthbar { display: flex; gap: 6px; margin: 0 0 6px; }
.depthbar button {
  flex: 1; background: var(--card); color: var(--muted);
  border: 1px solid var(--line); border-radius: 999px;
  padding: 6px 4px; font-size: 13px; cursor: pointer;
}
.depthbar button.on { color: var(--ink); border-color: var(--ink); font-weight: 600; }
.feedline, .liveline { font-size: 13px; color: var(--muted); margin: 0; }
.stale {
  max-width: 592px; margin: 12px auto 0; padding: 10px 14px;
  background: var(--blocked); color: #fff; font-weight: 600; border-radius: 6px;
}
.pulse {
  background: var(--card); border: 1px solid var(--line); border-radius: 8px;
  padding: 8px 12px; margin: 14px 0 4px; font-size: 14px;
}
.pulse p { margin: 3px 0; }
.pulse .k { color: var(--muted); text-transform: uppercase; font-size: 11px; letter-spacing: .05em; margin-right: 8px; }
.pulse .loud { color: var(--blocked); font-weight: 700; text-transform: uppercase; }
h2 {
  font-size: 14px; text-transform: uppercase; letter-spacing: .06em;
  margin: 22px 0 8px; color: var(--muted);
}
.desk {
  background: var(--card); border: 1px solid var(--line);
  border-left: 5px solid hsl(var(--dh), var(--ds), var(--dl));
  border-radius: 8px; margin: 0 0 12px; overflow: hidden;
}
.desk-head {
  width: 100%; display: flex; align-items: center; gap: 9px;
  background: none; border: 0; color: var(--ink); text-align: left;
  padding: 10px 12px 4px; cursor: pointer; font: inherit;
}
.fig { flex: 0 0 auto; width: 15px; height: 15px; background: hsl(var(--dh), var(--ds), var(--dl)); }
.fig.square { border-radius: 3px; }
.fig.circle { border-radius: 50%; }
.fig.tri {
  width: 16px; height: 14px; background: hsl(var(--dh), var(--ds), var(--wl, var(--dl)));
  clip-path: polygon(50% 0, 100% 100%, 0 100%); border-radius: 0;
}
.desk-name { font-weight: 700; font-size: 17px; }
.desk-counts { color: var(--muted); font-size: 12px; margin-left: auto; text-align: right; white-space: nowrap; }
.desk-work { padding: 0 12px 8px 36px; color: var(--ink); font-size: 14px; margin: 0; }
.desk-work .none, .none { color: var(--muted); }
.workers { list-style: none; margin: 0; padding: 2px 10px 10px; }
.desk.collapsed .workers, .depth-2 .workers { display: none; }
.depth-1 #moving-wrap, .depth-1 #waiting-wrap, .depth-1 #landed-wrap { display: none; }
.worker {
  background: var(--card2); border: 1px solid var(--line);
  border-left: 4px solid hsl(var(--dh), var(--ds), var(--wl, var(--dl)));
  border-radius: 6px; margin: 0 0 8px; padding: 8px 10px;
}
.worker-head { display: flex; align-items: center; gap: 8px; width: 100%;
  background: none; border: 0; color: var(--ink); font: inherit;
  text-align: left; padding: 0; cursor: pointer; }
.wname { font-weight: 600; font-size: 14px; }
.state { font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; margin-left: auto; white-space: nowrap; }
.state.move { color: var(--move); }
.state.wait { color: var(--wait); }
.state.blocked { color: var(--blocked); }
.state.idle { color: var(--idle); }
.witem { display: block; margin: 5px 0 0 24px; font-size: 14px; }
.witem .repo { font-size: 11px; font-weight: 700; letter-spacing: .04em;
  text-transform: uppercase; color: var(--muted); margin-right: 6px; }
.wmeta { display: block; margin: 2px 0 0 24px; font-size: 12px; color: var(--muted); }
.wdetail { margin: 6px 0 0 24px; font-size: 13px; color: var(--muted);
  border-top: 1px dashed var(--line); padding-top: 6px; }
.wdetail a { color: #7aa5e8; }
.chip {
  display: inline-block; font-size: 11px; border: 1px solid var(--line);
  border-radius: 999px; padding: 0 7px; margin-left: 6px; color: var(--muted);
}
.chip.live-open { color: var(--move); border-color: var(--move); }
.chip.live-closed { color: var(--blocked); border-color: var(--blocked); }
.chip.live-merged { color: var(--merged); border-color: var(--merged); }
ul.lines { list-style: none; margin: 0; padding: 0; }
.lines li {
  background: var(--card); border: 1px solid var(--line);
  border-left: 3px solid var(--line); border-radius: 6px;
  padding: 8px 10px; margin: 0 0 8px; font-size: 14px;
}
.lines li.wait { border-left-color: var(--wait); }
.lines li.blocked { border-left-color: var(--blocked); }
.lines li.landed { border-left-color: var(--merged); }
.repo { font-size: 11px; font-weight: 700; letter-spacing: .04em;
  text-transform: uppercase; color: var(--muted); margin-right: 6px; }
.when { font-size: 12px; color: var(--muted); white-space: nowrap; }
.sum { display: block; margin: 2px 0; }
.meta { font-size: 12px; color: var(--muted); }
.meta a, .sum a { color: #7aa5e8; }
.empty {
  text-align: center; color: var(--muted); padding: 44px 12px 30px;
  font-size: 19px;
}
.sig-foot { color: var(--muted); font-size: 13px; padding-bottom: 28px; }
a { color: #7aa5e8; }
"""

SIGNALING_BODY = """\
<header class="sig-head">
<h1>Signaling — the house at work</h1>
<p class="sub">Who is working on what, right now — the desks, their
workers, and what is waiting. DepthDriver, WhatDwellsBelow, GameRight.</p>
<div class="monitors" id="monitors"></div>
<div class="depthbar" role="group" aria-label="Depth">
<button type="button" data-depth="1">Main Chat</button>
<button type="button" data-depth="2">+ Desks</button>
<button type="button" data-depth="3" class="on">+ Workers</button>
</div>
<p id="feedline" class="feedline">reading the journal…</p>
<p id="liveline" class="liveline"></p>
</header>
<div id="stale" class="stale" hidden></div>
<main class="sig-main depth-3" id="main">
<div id="pulse" class="pulse" hidden></div>
<section id="moving-wrap">
<h2>The desks</h2>
<div id="moving" class="desks"></div>
<p id="empty" class="empty" hidden>No one&rsquo;s here! Connect your
agent(s) to begin!</p>
<p id="nodesks" class="none" hidden>No desk has logged a signal in the
journal yet.</p>
</section>
<section id="waiting-wrap">
<h2>Waiting</h2>
<ul id="waiting" class="lines"></ul>
<p id="waiting-more" class="none" hidden></p>
<p id="waiting-none" class="none" hidden>Nothing is waiting.</p>
</section>
<section id="landed-wrap" hidden>
<h2>Landed in the last hour</h2>
<ul id="landed" class="lines"></ul>
<p id="landed-more" class="none" hidden></p>
</section>
</main>
<footer class="sig-foot">
<p>This page is current state, folded from the signaling journal: an
item&rsquo;s position is its latest movement, and an item stands with
the worker of its latest claim — a release or a landing moves it. A
desk appears when its first signal is logged; its colour is its own,
and its workers wear shades of it. Squares are desks, triangles are
workers. Every state chip is resolved live from GitHub when this page
renders, and a line whose live read fails stands on the journal&rsquo;s
record with its as-of time. A desk&rsquo;s state folds from
all three movement kinds: the lifecycles its workers emit, the
queue jobs it owns (the queue&rsquo;s events carry its desk
stamp), and its repos&rsquo; GitHub movement, resolved to the
repo&rsquo;s owning desk — so movement nobody has claimed
stands under Waiting, and a working desk reads busy. This page reads the journal live at view time; its
freshness is the journal&rsquo;s own, and a served feed older
than a minute wears the stale banner above, not a
&ldquo;live&rdquo; label. Waiting is a
position, not a mood: an item waits when its latest movement is a
wait — staged for a channel, green at the merge slot, gated, stalled,
or past its declared expectation.</p>
</footer>
<script>
"use strict";
// The fold is the demo's denomination of the signal catalogue
// (plan §5) over the §3.6 envelope: the journal folds per item,
// per worker, per desk, and the page renders the fold — never the
// stream. Type strings arrive in either spelling the house uses
// (claim_taken / claim.taken); they are matched normalized.
// A desk's in-hand state folds from all three movement kinds
// (#951): the worker lifecycles a desk emits, the queue jobs it
// owns (their events carry the owning desk's stamp, or resolve
// through the job's issue), and its repos' GitHub movement,
// resolved through REPO_DESKS. The derivation is this page's,
// over the feed alone — a pure function of the journal's events,
// current state only.
const MOVING = new Set(["claim taken", "worker started", "pr opened",
  "pr updated", "job started", "issue opened", "issue reopened",
  "author commented", "principal commented", "comment created"]);
const WAITING = new Set(["job queued", "pr green", "gate changed",
  "question deadline", "stall"]);
const BLOCKED = new Set(["ci red", "pr ci red", "pr conflicted",
  "worker died", "flag raised", "duplicate detected",
  "proofless closure", "system unhealthy"]);
const TERMINAL = new Set(["pr merged", "pr closed", "worker finished",
  "job finished", "job failed", "issue closed"]);
const STATE_WORDS = {
  "claim taken": "working", "worker started": "working",
  "issue opened": "working", "issue reopened": "working",
  "author commented": "working", "principal commented": "working",
  "comment created": "working",
  "pr opened": "in review", "pr updated": "in review",
  "job started": "on the channel",
  "job queued": "queued for the channel",
  "pr green": "green — at the merge slot",
  "gate changed": "gated", "question deadline": "waiting on a decision",
  "stall": "stalled",
  "ci red": "CI red", "pr ci red": "CI red",
  "pr conflicted": "conflicted", "worker died": "worker down",
  "flag raised": "flagged", "duplicate detected": "duplicate — stood down",
  "proofless closure": "closed without proof",
  "system unhealthy": "system unhealthy",
  "pr merged": "merged", "pr closed": "closed",
  "worker finished": "finished", "job finished": "finished",
  "job failed": "failed", "issue closed": "closed",
  "claim released": "released"
};
const OWNER = "ViraXVespa";
// The board's data path is the live journal (the Author's
// correction, 2026-12-17): this page fetches the journal's
// serving endpoint at view time — never an export. The endpoint
// URL is the §13 settlement's to name (the read contract stands
// on #952's face); this constant is the one line that changes
// when the settlement lands. Empty means not denominated yet,
// and the page renders that state honestly rather than falling
// back to a lagging feed.
const JOURNAL_URL = "https://vincentv-laptop.tail34b98c.ts.net/feed";
// Position words for the Waiting lines: a waiting item is named
// by where it stands, not by the verb of its last movement — an
// opened issue nobody has claimed is unclaimed, not "working".
const POSITION_WORDS = {
  "issue opened": "unclaimed",
  "issue reopened": "unclaimed",
  "pr opened": "at the merge slot — in review",
  "pr updated": "at the merge slot — in review"
};
const STALE_MS = 60 * 1000;
const LANDED_MS = 60 * 60 * 1000;
const TZ = "America/Chicago";
const fmtTime = new Intl.DateTimeFormat("en-US", { timeZone: TZ,
  hour: "2-digit", minute: "2-digit", hour12: false });
const fmtDay = new Intl.DateTimeFormat("en-US", { timeZone: TZ,
  month: "short", day: "numeric", hour: "2-digit", minute: "2-digit",
  hour12: false });

// The §3.6 envelope carries epoch seconds — served_at and every
// occurred_at arrive as numbers, not ISO strings. One conversion
// at the boundary: every timestamp the page touches passes
// through here (epoch seconds become milliseconds; an ISO string
// still parses, so a fixture feed keeps working). Date.parse on
// an epoch number is NaN, and formatting NaN throws — the page
// rendered its fixtures and choked on the real journal (#996).
function tsMs(v) {
  if (typeof v === "number") return v * 1000;
  const ms = Date.parse(v);
  return Number.isNaN(ms) ? 0 : ms;
}

// Desk colours: the house's desks, denominated. Similar colours
// are separated around the wheel; a desk the table does not know
// takes a spare hue by hash, so a new desk appears coloured, not
// broken. Workers wear shades of their desk's colour.
const DESK_TABLE = [
  [/main/i, "Main Chat", 45, 72, 46, "circle"],
  [/depthdriver|\\bhq\\b/i, "DepthDriver HQ", 18, 82, 46, "square"],
  [/gameright/i, "GameRight desk", 152, 52, 40, "square"],
  [/whatdwellsbelow|wdb/i, "WhatDwellsBelow hub", 252, 45, 62, "square"],
  [/market/i, "Marketing", 332, 52, 52, "square"],
  [/critic/i, "The Critic", 210, 62, 48, "square"],
  [/street/i, "Man on the Street", 220, 10, 62, "square"],
  [/grok/i, "Grok", 184, 72, 36, "square"]
];
const SPARE_HUES = [96, 282, 24, 198, 348, 130];
function deskStyle(name) {
  for (const row of DESK_TABLE) {
    if (row[0].test(name)) {
      return { label: row[1], h: row[2], s: row[3], l: row[4], shape: row[5] };
    }
  }
  let hash = 0;
  for (const ch of name) hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
  return { label: name, h: SPARE_HUES[hash % SPARE_HUES.length],
    s: 45, l: 48, shape: "square" };
}
const SHADE_STEPS = [58, 42, 68, 32, 50, 74];

function normType(t) {
  const n = String(t || "").toLowerCase().replace(/[._]+/g, " ").trim();
  // The queue's events name their channel ("gpu job started");
  // the catalogue names the movement — the prefix is the
  // channel's, not the movement's, so the fold reads past it.
  return n.indexOf("gpu ") === 0 ? n.slice(4) : n;
}
function typeClass(t) {
  const n = normType(t);
  if (MOVING.has(n)) return "move";
  if (WAITING.has(n)) return "wait";
  if (BLOCKED.has(n)) return "blocked";
  if (TERMINAL.has(n)) return "terminal";
  if (n === "claim released") return "released";
  return "move";
}
function stateWord(t) {
  return STATE_WORDS[normType(t)] || normType(t) || "working";
}
function ago(iso, now) {
  const ms = Math.max(0, now - tsMs(iso));
  const min = Math.floor(ms / 60000);
  if (min < 1) return "just now";
  if (min < 60) return min + "m ago";
  const h = Math.floor(min / 60);
  if (h < 24) return h + "h " + (min % 60) + "m ago";
  return Math.floor(h / 24) + "d ago";
}
function span(iso, now) {
  const ms = Math.max(0, now - tsMs(iso));
  const min = Math.floor(ms / 60000);
  if (min < 1) return "under a minute";
  if (min < 60) return min + "m";
  const h = Math.floor(min / 60);
  if (h < 24) return h + "h " + (min % 60) + "m";
  return Math.floor(h / 24) + "d " + (h % 24) + "h";
}
function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
}
// Which desk owns which repo's work, in the envelope's desk
// denominations — the same names the desks' own emissions and
// the queue's stamps carry in sub_contact. GitHub movement
// names a repo, not a desk; this table is the denomination
// that resolves it (#951: the third movement kind).
const REPO_DESKS = {
  "DepthDriver": "DepthDriver HQ",
  "GameRight": "GameRight",
  "WhatDwellsBelow": "WDB hub"
};
function shortRepo(repo) {
  const s = String(repo || "");
  return s.indexOf("/") >= 0 ? s.slice(s.lastIndexOf("/") + 1) : s;
}
function repoDesk(repo) {
  return REPO_DESKS[shortRepo(repo)] || null;
}
// The desk an event's movement belongs to, or null where
// nothing denominates one: the event's own sub_contact first,
// then the repo its refs or its repo field names. A worker's
// name is never a desk — a seat the movement cannot place
// stands unattributed, not promoted into a desk of its own.
function deskFor(e, ref) {
  if (e.sub_contact) return e.sub_contact;
  if (ref && ref.repo) return repoDesk(ref.repo);
  if (e.repo) return repoDesk(e.repo);
  const iss = (e.refs || {}).issue;
  if (typeof iss === "string" && iss.indexOf("#") > 0) {
    return repoDesk(iss.split("#")[0]);
  }
  return null;
}
// An event's item, read from the envelope's refs — a dict, in
// the shapes the journal's adapters actually serve: a GitHub
// issue or PR by number, a worker emission's issue_ref, a
// queue job by its job_id. (The fold once read refs as a list
// of numbered refs — a shape the journal never served, so no
// item ever formed from the live feed and every desk read
// idle over a busy house: the #996 family, again.)
function itemRef(e) {
  const r = e.refs || {};
  if (r.job_id) {
    const iss = (typeof r.issue === "string" &&
      r.issue.indexOf("#") > 0) ? r.issue.split("#")[0] : "";
    return { kind: "job", key: "job:" + r.job_id, repo: iss,
      number: null, url: "", title: r.job_title || "" };
  }
  if (typeof r.issue_ref === "string" && r.issue_ref.indexOf("#") > 0) {
    const repo = r.issue_ref.split("#")[0];
    const number = parseInt(r.issue_ref.split("#")[1], 10);
    if (repo && number) {
      return { kind: "issue", key: repo + "#" + number, repo,
        number, url: "https://github.com/" + OWNER + "/" + repo +
          "/issues/" + number, title: "" };
    }
  }
  if (typeof r.pr === "number") {
    const repo = shortRepo(e.repo);
    return { kind: "pr", key: repo + "#" + r.pr, repo,
      number: r.pr, url: r.url || "", title: "" };
  }
  if (typeof r.issue === "number") {
    const repo = shortRepo(e.repo);
    return { kind: "issue", key: repo + "#" + r.issue, repo,
      number: r.issue, url: r.url || "", title: "" };
  }
  return null;
}
function itemKey(e) {
  const r = itemRef(e);
  return r ? r.key : null;
}
function itemTitle(e) {
  // The item's name comes from the movement that opened it: a
  // headed summary's tail ("Issue #952 claimed — <the work>").
  // Later movements rename nothing — their summaries describe
  // the movement, not the work.
  const s = String(e.summary || "");
  const head = /^(Issue|PR) #\\d+ /.test(s);
  if (head && s.indexOf(" — ") >= 0) return s.slice(s.indexOf(" — ") + 3);
  // The webhook adapter's opening form: "<owner>/<repo>#<n> PR
  // opened: <the work>" (an issue's opening drops the word) —
  // the tail after the colon is the work.
  const opened = /^[^ ]+#\\d+ (PR |Issue )?opened: (.+)$/.exec(s);
  if (opened) return opened[2];
  return "";
}
function refLink(r) {
  const a = el("a", null, "#" + r.number);
  if (typeof r.url === "string" && r.url.indexOf("https://github.com/") === 0) {
    a.href = r.url;
  }
  return a;
}
function liveChip(key) {
  const chip = el("span", "chip", "journal only");
  chip.dataset.live = key;
  return chip;
}

function fold(events) {
  const items = new Map();
  const desks = new Map();
  const workers = new Map();
  function deskOf(name) {
    if (!desks.has(name)) {
      desks.set(name, { name, style: deskStyle(name), workers: [],
        last: null });
    }
    return desks.get(name);
  }
  function workerOf(deskName, workerName) {
    const key = deskName + "|" + workerName;
    if (!workers.has(key)) {
      const w = { key, desk: deskName, name: workerName, items: [],
        direct: [], last: null, shade: 0 };
      workers.set(key, w);
      deskOf(deskName).workers.push(w);
    }
    return workers.get(key);
  }
  for (const e of events) {
    const ref = itemRef(e);
    const desk = deskFor(e, ref);
    let item = null;
    if (ref) {
      if (!items.has(ref.key)) {
        items.set(ref.key, { key: ref.key, repo: ref.repo,
          number: ref.number, kind: ref.kind, url: ref.url || "",
          title: ref.title || "", latest: null, desk: null,
          worker: null, events: [] });
      }
      item = items.get(ref.key);
      item.events.push(e);
      item.latest = e;
      if (!item.title) item.title = itemTitle(e);
      if (ref.repo && !item.repo) item.repo = ref.repo;
      if (ref.url && !item.url) item.url = ref.url;
      if (normType(e.type) === "claim released") {
        item.worker = null;
      } else if (e.worker) {
        item.worker = e.worker;
      }
      // A held item's desk follows its holder: an event that
      // carries a worker denominates the desk with it, and
      // workerless movement (a comment on the issue) denominates
      // only an item nobody holds — it does not re-home the
      // worker standing on it.
      if (desk && (e.worker || !item.worker)) item.desk = desk;
    }
    if (desk) {
      const d = deskOf(desk);
      if (!d.last || e.occurred_at > d.last) d.last = e.occurred_at;
    }
    if (e.worker && desk) {
      const w = workerOf(desk, e.worker);
      w.direct.push(e);
      if (!w.last || e.occurred_at > w.last) w.last = e.occurred_at;
    }
  }
  for (const item of items.values()) {
    if (!item.title) item.title = String(item.latest.summary || "");
    if (item.worker && item.desk) {
      const w = workerOf(item.desk, item.worker);
      w.items.push(item);
      if (!w.last || item.latest.occurred_at > w.last) {
        w.last = item.latest.occurred_at;
      }
    }
  }
  for (const d of desks.values()) {
    d.workers.forEach((w, i) => { w.shade = SHADE_STEPS[i % SHADE_STEPS.length]; });
    for (const w of d.workers) {
      if (w.last && (!d.last || w.last > d.last)) d.last = w.last;
    }
  }
  return { items, desks, workers };
}

function workerCurrent(w) {
  let best = null;
  for (const item of w.items) {
    if (typeClass(item.latest.type) === "terminal") continue;
    if (typeClass(item.latest.type) === "released") continue;
    if (!best || item.latest.occurred_at > best.latest.occurred_at) best = item;
  }
  return best;
}
function workerState(w) {
  const cur = workerCurrent(w);
  if (!cur) return { cls: "idle", word: "idle", item: null };
  const cls = typeClass(cur.latest.type);
  return { cls: cls === "terminal" ? "idle" : cls,
    word: stateWord(cur.latest.type), item: cur };
}
function taskStart(w, item) {
  let start = null;
  for (const e of item.events) {
    const n = normType(e.type);
    if (n === "claim taken" || n === "worker started" ||
        n === "job started") {
      if (!start || e.occurred_at < start) start = e.occurred_at;
    }
  }
  return start;
}

function monitor(label, value, hue) {
  const m = el("div", "monitor");
  if (hue) m.style.setProperty("--mc", hue);
  m.appendChild(el("b", null, String(value)));
  m.appendChild(el("span", null, label));
  return m;
}

function render(feed) {
  const now = Date.now();
  const events = (feed.events || []).slice();
  const feedline = document.getElementById("feedline");
  const stale = document.getElementById("stale");
  if (!events.length) {
    feedline.textContent = "The journal is empty — no movements recorded yet.";
    stale.hidden = true;
  } else {
    const newest = events[events.length - 1];
    feedline.textContent = "live from the journal · served " +
      fmtDay.format(tsMs(feed.served_at)) + " CST · newest movement " +
      fmtDay.format(tsMs(newest.occurred_at));
    const age = now - tsMs(feed.served_at);
    if (age > STALE_MS) {
      stale.hidden = false;
      stale.textContent = "This feed is stale — the journal served it " +
        ago(feed.served_at, now) + " (" +
        fmtDay.format(tsMs(feed.served_at)) +
        "). The bar is seconds; every line below is history, " +
        "not current state.";
    } else {
      stale.hidden = true;
    }
  }
  const { items, desks } = fold(events);
  // Counters — the monitors.
  let movingCount = 0, waitingCount = 0, workerTotal = 0;
  for (const d of desks.values()) {
    for (const w of d.workers) {
      workerTotal += 1;
      const st = workerState(w);
      if (st.cls === "move") movingCount += 1;
      if (st.cls === "wait" || st.cls === "blocked") waitingCount += 1;
    }
  }
  const monitors = document.getElementById("monitors");
  monitors.replaceChildren(
    monitor("Desks", desks.size, "#8f7ff5"),
    monitor("Workers", workerTotal, "#43b581"),
    monitor("Moving", movingCount, "#43b581"),
    monitor("Waiting", waitingCount, "#e0a52e"));
  // Pulse — only the lines the journal can carry.
  const pulseLines = [];
  const jobItems = [...items.values()].filter(i =>
    normType(i.latest.type).indexOf("job") === 0);
  if (jobItems.length) {
    const j = jobItems.sort((a, b) =>
      tsMs(b.latest.occurred_at) - tsMs(a.latest.occurred_at))[0];
    const jc = typeClass(j.latest.type);
    const p = el("p");
    p.appendChild(el("span", "k", "GPU channel"));
    if (jc === "terminal") {
      p.appendChild(el("span", "loud", "idle"));
      p.appendChild(document.createTextNode(
        " — last job " + stateWord(j.latest.type) + " " +
        ago(j.latest.occurred_at, now)));
    } else {
      p.appendChild(document.createTextNode(
        (j.title || j.key) + " — " + stateWord(j.latest.type) +
        " · " + ago(j.latest.occurred_at, now)));
    }
    pulseLines.push(p);
  }
  const green = [...items.values()].filter(i =>
    normType(i.latest.type) === "pr green");
  if (green.length) {
    green.sort((a, b) => tsMs(a.latest.occurred_at) -
      tsMs(b.latest.occurred_at));
    const p = el("p");
    p.appendChild(el("span", "k", "Merge slot"));
    p.appendChild(document.createTextNode(
      green.length + " green, waiting to land — oldest " +
      green[0].repo + " #" + green[0].number + " (" +
      ago(green[0].latest.occurred_at, now) + ")"));
    pulseLines.push(p);
  }
  const forAuthor = [...items.values()].filter(i => {
    const n = normType(i.latest.type);
    return n === "gate changed" || n === "flag raised" ||
      n === "question deadline";
  });
  if (forAuthor.length) {
    const p = el("p");
    p.appendChild(el("span", "k", "Waiting on the Author"));
    p.appendChild(document.createTextNode(forAuthor.map(i =>
      i.repo + " #" + i.number + " (" + stateWord(i.latest.type) + ")"
    ).join(" · ")));
    pulseLines.push(p);
  }
  const stalled = [...items.values()].filter(i => {
    const n = normType(i.latest.type);
    return n === "stall" || n === "worker died";
  });
  if (stalled.length) {
    stalled.sort((a, b) => tsMs(a.latest.occurred_at) -
      tsMs(b.latest.occurred_at));
    const p = el("p");
    p.appendChild(el("span", "k", "Stalled"));
    p.appendChild(document.createTextNode(
      stalled.length + " — oldest " + stalled[0].repo + " #" +
      stalled[0].number + ", " + stateWord(stalled[0].latest.type) +
      " " + ago(stalled[0].latest.occurred_at, now)));
    pulseLines.push(p);
  }
  const health = el("p");
  health.appendChild(el("span", "k", "Health"));
  health.appendChild(document.createTextNode(events.length
    ? "live as of " + fmtTime.format(tsMs(feed.served_at)) + " CST"
    : "no journal served yet"));
  pulseLines.push(health);
  const pulse = document.getElementById("pulse");
  pulse.replaceChildren(...pulseLines);
  pulse.hidden = false;
  // The desks, at work.
  const deskList = [...desks.values()].sort((a, b) => {
    const am = a.style.label === "Main Chat" ? 0 : 1;
    const bm = b.style.label === "Main Chat" ? 0 : 1;
    if (am !== bm) return am - bm;
    return tsMs(b.last || 0) - tsMs(a.last || 0);
  });
  // Desk-level in-hand work: items a desk owns that no worker's
  // card carries — a PR in review on the desk's repo, an issue
  // its movement opened. They stand in the desk's own line, so
  // a desk whose work arrives as GitHub movement does not read
  // idle while it works (#951: the third movement kind).
  const deskItems = new Map();
  for (const i of items.values()) {
    if (i.desk && !i.worker) {
      if (!deskItems.has(i.desk)) deskItems.set(i.desk, []);
      deskItems.get(i.desk).push(i);
    }
  }
  const movingBox = document.getElementById("moving");
  movingBox.replaceChildren(...deskList.map(d =>
    deskPanel(d, now, deskItems.get(d.name) || [])));
  document.getElementById("empty").hidden =
    !(deskList.length === 0 && items.size === 0);
  document.getElementById("nodesks").hidden = deskList.length > 0;
  // Waiting — positions no worker's card carries.
  const waitingItems = [...items.values()].filter(i => {
    if (i.worker && i.desk) return false;
    const c = typeClass(i.latest.type);
    return c === "wait" || c === "blocked" ||
      (i.latest && normType(i.latest.type) === "issue opened") ||
      (i.latest && normType(i.latest.type) === "issue reopened");
  }).sort((a, b) => tsMs(a.latest.occurred_at) -
    tsMs(b.latest.occurred_at));
  const waitingList = document.getElementById("waiting");
  waitingList.replaceChildren(...waitingItems.slice(0, 12)
    .map(i => lineFor(i, now, "", POSITION_WORDS)));
  document.getElementById("waiting-none").hidden = waitingItems.length > 0;
  const wmore = document.getElementById("waiting-more");
  wmore.hidden = waitingItems.length <= 12;
  if (waitingItems.length > 12) {
    wmore.textContent = "+ " + (waitingItems.length - 12) +
      " more waiting — the oldest are shown";
  }
  // Landed in the last hour.
  const landed = [...items.values()].filter(i =>
    typeClass(i.latest.type) === "terminal" &&
    now - tsMs(i.latest.occurred_at) <= LANDED_MS)
    .sort((a, b) => tsMs(b.latest.occurred_at) -
      tsMs(a.latest.occurred_at));
  const landedWrap = document.getElementById("landed-wrap");
  landedWrap.hidden = landed.length === 0;
  document.getElementById("landed").replaceChildren(
    ...landed.slice(0, 8).map(i => lineFor(i, now, "landed")));
  const more = document.getElementById("landed-more");
  more.hidden = landed.length <= 8;
  if (landed.length > 8) {
    more.textContent = "+ " + (landed.length - 8) + " more in the last hour";
  }
  resolveLive(items);
}

function deskPanel(d, now, ownItems) {
  const panel = el("section", "desk");
  panel.style.setProperty("--dh", d.style.h);
  panel.style.setProperty("--ds", d.style.s + "%");
  panel.style.setProperty("--dl", d.style.l + "%");
  const head = el("button", "desk-head");
  head.type = "button";
  head.appendChild(el("span", "fig " + d.style.shape));
  head.appendChild(el("span", "desk-name", d.style.label));
  let mv = 0, wt = 0, bk = 0;
  for (const w of d.workers) {
    const st = workerState(w);
    if (st.cls === "move") mv += 1;
    if (st.cls === "wait") wt += 1;
    if (st.cls === "blocked") bk += 1;
  }
  const counts = d.workers.length + (d.workers.length === 1
    ? " worker" : " workers") +
    (mv ? " · " + mv + " moving" : "") +
    (wt ? " · " + wt + " waiting" : "") +
    (bk ? " · " + bk + " blocked" : "") +
    (d.last ? " · last " + ago(d.last, now) : "");
  head.appendChild(el("span", "desk-counts", counts));
  head.addEventListener("click", () => panel.classList.toggle("collapsed"));
  panel.appendChild(head);
  const work = el("p", "desk-work");
  const currents = d.workers.map(w => workerCurrent(w)).filter(Boolean);
  const own = (ownItems || []).filter(i => {
    const c = typeClass(i.latest.type);
    return c === "move" || c === "wait" || c === "blocked";
  });
  const inHand = currents.concat(own);
  if (inHand.length) {
    work.textContent = inHand.map(i => i.kind === "job"
      ? i.title
      : "#" + i.number + " " + i.title).join("  ·  ");
  } else {
    const s = el("span", "none",
      d.workers.length ? "idle — nothing in hand right now"
        : "no workers yet");
    work.appendChild(s);
  }
  panel.appendChild(work);
  const list = el("ul", "workers");
  list.replaceChildren(...d.workers.map(w => workerCard(w, d, now)));
  panel.appendChild(list);
  return panel;
}

function workerCard(w, d, now) {
  const st = workerState(w);
  const li = el("li", "worker");
  li.style.setProperty("--wl", w.shade + "%");
  const head = el("button", "worker-head");
  head.type = "button";
  head.appendChild(el("span", "fig tri"));
  head.appendChild(el("span", "wname", w.name));
  head.appendChild(el("span", "state " + st.cls, st.word));
  li.appendChild(head);
  const detail = el("div", "wdetail");
  detail.hidden = true;
  head.addEventListener("click", () => { detail.hidden = !detail.hidden; });
  if (st.item) {
    const item = st.item;
    const line = el("span", "witem");
    if (item.repo) line.appendChild(el("span", "repo", item.repo));
    if (item.kind === "job") {
      line.appendChild(document.createTextNode(item.title));
    } else {
      line.appendChild(refLink({ number: item.number, url: item.url }));
      line.appendChild(document.createTextNode(" " + item.title));
      line.appendChild(liveChip(item.repo + "/" + item.number));
    }
    li.appendChild(line);
    const start = taskStart(w, item);
    const meta = el("span", "wmeta",
      (start ? "on this for " + span(start, now)
        : "elapsed unknown") +
      " · last movement " + ago(item.latest.occurred_at, now));
    li.appendChild(meta);
    if (item.kind === "job") {
      detail.appendChild(document.createTextNode(
        "queue job " + item.key.slice(4) + " · " +
        stateWord(item.latest.type) + " · " + item.latest.provenance +
        " · " + fmtDay.format(tsMs(item.latest.occurred_at)) +
        " CST"));
    } else {
      detail.appendChild(document.createTextNode(
        item.repo + " #" + item.number + " — " + item.title + " · " +
        stateWord(item.latest.type) + " · " + item.latest.provenance +
        " · " + fmtDay.format(tsMs(item.latest.occurred_at)) +
        " CST · "));
      const a = refLink({ number: item.number, url: item.url });
      a.textContent = "open on GitHub";
      detail.appendChild(a);
    }
  } else {
    const landed = w.items.filter(i =>
      typeClass(i.latest.type) === "terminal")
      .sort((a, b) => tsMs(b.latest.occurred_at) -
        tsMs(a.latest.occurred_at))[0];
    const landedName = landed
      ? (landed.kind === "job"
        ? landed.title
        : landed.repo + " #" + landed.number + " — " + landed.title)
      : "";
    const meta = el("span", "wmeta", landed
      ? "last landed " + landedName + " " +
        ago(landed.latest.occurred_at, now)
      : "no movement in the current export");
    li.appendChild(meta);
    detail.appendChild(document.createTextNode(landed
      ? "Idle. Last landed: " + landedName + " (" +
        ago(landed.latest.occurred_at, now) + ")."
      : "Idle — no movement in the current export."));
  }
  li.appendChild(detail);
  return li;
}

function lineFor(item, now, cls, words) {
  const li = el("li", cls || "");
  if (!cls) {
    const c = typeClass(item.latest.type);
    if (c === "wait" || c === "blocked") li.className = c;
  }
  if (item.repo) li.appendChild(el("span", "repo", item.repo));
  li.appendChild(el("span", "when",
    fmtDay.format(tsMs(item.latest.occurred_at)) + " · " +
    ago(item.latest.occurred_at, now)));
  const sum = el("span", "sum");
  if (item.kind === "job") {
    sum.appendChild(document.createTextNode(item.title));
  } else {
    sum.appendChild(refLink({ number: item.number, url: item.url }));
    sum.appendChild(document.createTextNode(" " + item.title));
    sum.appendChild(liveChip(item.repo + "/" + item.number));
  }
  li.appendChild(sum);
  const word = (words && words[normType(item.latest.type)]) ||
    stateWord(item.latest.type);
  li.appendChild(el("span", "meta",
    word + " · " + item.latest.provenance));
  return li;
}

function resolveLive(items) {
  const wanted = new Map();
  for (const item of items.values()) {
    // Only GitHub items resolve live; a queue job has no
    // GitHub state to read and must not be fetched as one.
    if (item.kind === "job" || item.number == null) continue;
    wanted.set(item.repo + "/" + item.number, item);
  }
  const keys = [...wanted.keys()];
  let settled = 0, read = 0;
  const finish = () => {
    document.getElementById("liveline").textContent =
      "live states resolved " + fmtTime.format(new Date()) + " CST · " +
      read + " of " + keys.length + " read from GitHub" +
      (read < keys.length
        ? " — the rest stand on the journal's record"
        : "");
  };
  if (!keys.length) { finish(); return; }
  for (const key of keys) {
    const item = wanted.get(key);
    fetch("https://api.github.com/repos/" + OWNER + "/" + item.repo +
          "/issues/" + item.number,
          { headers: { "Accept": "application/vnd.github+json" } })
      .then(resp => { if (!resp.ok) throw new Error(resp.status); return resp.json(); })
      .then(data => {
        read += 1;
        let label = data.state, cls = "chip live-" + data.state;
        if (data.pull_request && data.pull_request.merged_at) {
          label = "merged"; cls = "chip live-merged";
        } else if (data.state === "open") {
          cls = "chip live-open";
        } else {
          cls = "chip live-closed";
        }
        document.querySelectorAll('[data-live="' + key + '"]').forEach(chip => {
          chip.textContent = "live · " + label;
          chip.className = cls;
        });
      })
      .catch(() => { /* the line stands on the journal's record */ })
      .finally(() => { settled += 1; if (settled === keys.length) finish(); });
  }
}

document.querySelectorAll(".depthbar button").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".depthbar button").forEach(b =>
      b.classList.toggle("on", b === btn));
    const main = document.getElementById("main");
    main.classList.remove("depth-1", "depth-2", "depth-3");
    main.classList.add("depth-" + btn.dataset.depth);
  });
});

function load() {
  if (!JOURNAL_URL) {
    // The endpoint is not denominated yet: the page says so,
    // plainly, and renders the empty house — it does not fall
    // back to an export to look alive.
    render({ envelope: "signaling-journal/1", served_at: null, events: [] });
    document.getElementById("feedline").textContent =
      "The live journal endpoint is not denominated yet — the §13 " +
      "settlement names it, and this page lights up when it stands.";
    const stale = document.getElementById("stale");
    stale.hidden = false;
    stale.textContent = "Not connected to the live journal yet. " +
      "Nothing on this page is current.";
    return;
  }
  fetch(JOURNAL_URL, { cache: "no-store" })
    .then(resp => { if (!resp.ok) throw new Error(resp.status); return resp.json(); })
    .then(data => {
      if (!data || !Array.isArray(data.events) || !data.served_at) {
        throw new Error("the journal's answer is not the denominated feed shape");
      }
      render(data);
    })
    .catch(() => {
      document.getElementById("feedline").textContent =
        "The live journal could not be read — nothing on this page is current.";
      const stale = document.getElementById("stale");
      stale.hidden = false;
      stale.textContent = "Journal unreadable. Treat every line below as unverified.";
    });
}
load();
setInterval(load, 10000);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) load();
});
</script>
"""


def _signaling_page(stamp: dict | None) -> str:
    return _page(
        "GameRight — signaling: the house at work",
        SIGNALING_BODY,
        stamp,
        stylesheet=None,
        head_extra=f"<style>\n{SIGNALING_CSS}</style>\n",
    )


# --------------------------------------------------------------------------
# loading + validation
# --------------------------------------------------------------------------


def _version(root: Path) -> str:
    match = re.search(
        r'^version\s*=\s*"([^"]+)"',
        (root / "pyproject.toml").read_text(encoding="utf-8"),
        re.M,
    )
    return match.group(1) if match else "unknown"


def load_inputs(root: Path) -> tuple[list[dict], dict, dict[str, str], str]:
    groups = parse_catalog((root / "generated" / "catalog.md").read_text(encoding="utf-8"))
    framing = json.loads(
        (root / "tools" / "showcase" / "framing.json").read_text(encoding="utf-8")
    )
    examples: dict[str, str] = {}
    examples_dir = root / "tools" / "showcase" / "examples"
    if examples_dir.is_dir():
        for path in sorted(examples_dir.glob("*.txt")):
            examples[path.stem] = path.read_text(encoding="utf-8")
    return groups, framing, examples, _version(root)


def validate(
    groups: list[dict],
    framing: dict,
    examples: dict[str, str],
    root: Path | None = None,
) -> list[str]:
    """Plain-words problems; empty means the floor is complete and honest."""
    problems: list[str] = []
    catalog_ids = [c["id"] for g in groups for c in g["commands"]]
    catalog_set = set(catalog_ids)
    if len(catalog_ids) != len(catalog_set):
        problems.append("the catalog itself lists a command twice")
    departments = framing.get("departments", {})
    for group in groups:
        if group["group"] not in departments:
            problems.append(f"department {group['group']} has no framing entry")
    if root is not None:
        docs_paths = {dept.get("docs") for dept in departments.values()}
        for entry in framing.get("commands", {}).values():
            if entry.get("docs"):
                docs_paths.add(entry["docs"])
        for docs in sorted(p for p in docs_paths if p):
            if not (root / docs).is_file():
                problems.append(f"framing links docs page {docs}, which is not in the repo")
    for name in departments:
        if name not in {g["group"] for g in groups}:
            problems.append(f"framing names department {name}, which the catalog does not have")
    framing_commands = framing.get("commands", {})
    for command_id in catalog_set:
        entry = framing_commands.get(command_id)
        if entry is None:
            problems.append(f"command {command_id} has no framing entry (an example or a produces line)")
            continue
        names = entry.get("examples", [])
        if not names and not entry.get("produces"):
            problems.append(f"command {command_id} is framed with neither an example nor a produces line")
        package = entry.get("package")
        if package is not None and not (isinstance(package, str) and package.strip()):
            problems.append(f"command {command_id} declares an empty package override")
        for name in names:
            if name not in examples:
                problems.append(f"command {command_id} names example {name}, which is not in tools/showcase/examples/")
            elif "RESULT " not in examples[name]:
                problems.append(f"example {name} carries no RESULT line — it does not look like captured command output")
    for command_id in framing_commands:
        if command_id not in catalog_set:
            problems.append(f"framing names command {command_id}, which the catalog does not have")
    for situation in framing.get("situations", []):
        for name in situation.get("departments", []):
            if name not in departments:
                problems.append(f"situation {situation.get('n')} names department {name}, which has no framing entry")
    return problems


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------


def _build_site(
    root: Path,
) -> tuple[dict[str, str], list[str], list[dict], dict | None]:
    """build()'s workhorse, also returning the parsed catalog groups and
    the catalog's producer stamp, so main can report the command count
    and run --check against them without reading or parsing
    generated/catalog.md again."""
    groups, framing, examples, version = load_inputs(root)
    problems = validate(groups, framing, examples, root)
    catalog_text = (root / "generated" / "catalog.md").read_text(encoding="utf-8")
    stamp = catalog_stamp(catalog_text)
    if stamp is None:
        problems.append(
            "generated/catalog.md carries no producer stamp — regenerate "
            "it with `python -m gameright.core.generate` so the site can "
            "name the registry it was generated from"
        )
    if problems:
        return {}, problems, groups, stamp
    return (
        render_site(groups, framing, examples, version, stamp),
        [],
        groups,
        stamp,
    )


def build(root: Path) -> tuple[dict[str, str], list[str]]:
    files, problems, _groups, _stamp = _build_site(root)
    return files, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate the GameRight showcase site into site/."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Write nothing; RESULT FAIL if site/ differs from a fresh generation.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Repo root (default: the tree holding this script).",
    )
    args = parser.parse_args(argv)
    root = args.root
    files, problems, groups, stamp = _build_site(root)
    if problems:
        for problem in problems:
            print(f"problem: {problem}")
        print(f"RESULT FAIL problems={len(problems)}")
        return 1
    site = root / "site"
    total_commands = sum(len(g["commands"]) for g in groups)
    if args.check:
        current_stamp = stamp
        stale = []
        for rel, content in sorted(files.items()):
            path = site / rel
            if not path.is_file():
                stale.append(rel)
                print(
                    f"missing: site/{rel} — the page is absent, so it "
                    "carries no producer stamp; regenerate it"
                )
                continue
            committed = path.read_text(encoding="utf-8")
            if committed == content:
                continue
            stale.append(rel)
            if not rel.endswith(".html"):
                print(f"stale: site/{rel}")
                continue
            page_stamp = catalog_stamp(committed)
            if page_stamp is None:
                print(
                    f"unstamped: site/{rel} carries no producer stamp — "
                    "it predates producer stamps, or was written by "
                    "something other than this generator; regenerate it"
                )
            elif page_stamp != current_stamp:
                print(
                    f"stale: site/{rel} was generated from a different "
                    f"registry — its stamp names {stamp_text(page_stamp)}, "
                    "but generated/catalog.md's stamp names "
                    f"{stamp_text(current_stamp)}; regenerate the site"
                )
            else:
                print(
                    f"stale: site/{rel} — its producer stamp matches the "
                    "catalog's, but its content differs from a fresh "
                    "generation; regenerate it"
                )
        if stale:
            print(
                "the committed site differs from a fresh generation — "
                "run `python3 tools/showcase.py` and commit the result"
            )
            print(f"RESULT FAIL stale={len(stale)} files={len(files)}")
            return 1
        print(f"site/ is current: {len(files)} files, {total_commands} commands")
        print(f"RESULT PASS files={len(files)} commands={total_commands} stale=0")
        return 0
    site.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        target = site / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    print(f"wrote {len(files)} files to site/ ({total_commands} commands)")
    print(f"RESULT PASS files={len(files)} commands={total_commands}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
