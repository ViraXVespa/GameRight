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
    files["signaling/story.html"] = _signaling_story_page(stamp)
    files["signaling/words.html"] = _words_story_page(stamp)
    files["signaling/facepalm.html"] = _facepalm_story_page(stamp)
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
# renders current state only — never the stream. The tree build
# (2026-12-17, the Author's stated direction on #951) then replaced
# the card view with the tree the reference she sent specifies:
# The Orchestrator at the root, desks as coloured squares under it,
# workers as triangles in shades of their desk's colour, laid
# out by the parentage the journal carries — no parent beyond
# the desk is carried, so three levels is the honest depth.
# Every node wears its name in first paint (the Author's
# correction, 2026-12-17, #951): a worker's name is its own
# label where its record carries one, else the issue reference
# its record carries — standing plainly as the reference it
# is, never dressed as a label — else the plain fallback the
# face has always used; a tap opens its flyout at the node.
# The tree's orientation is the grouped dealing (GR
# #1350, her direction of 2026-12-19, superseding the
# columns form's row and, before it, the horizontal fan
# and the spine's single column): the vendored tidy tree
# lays out each place's inside — a desk's workers stacked
# under their own desk by the stacking law, fed to the
# library as chains — and the layout deals the root's
# children as blocks into grouped rows, each block offset
# vertically past the one before it, so the desks stand
# grouped and offset, never in a horizontally aligned
# line. And the tree fits the
# viewport whole (her finding, 2026-12-17: "You had to
# scroll to see this but somehow didn't figure out that's
# unacceptable."): a fit transform scales the tree whole into
# the tree's area at once, so the tree never scrolls in
# either direction; past the fit's legibility floor the
# tree's prose-like detail thins in a stated order
# (layoutTree's stated order) rather than the tree ever
# scrolling or a place ever moving. Batch B (2026-12-19)
# re-derived the composition on her three directions of
# 2026-12-18: the layout takes the area's whole height
# (the vertical fill, #1234 — the tree no longer stands
# short over dark room when the width binds the scale);
# the graph area repositions and zooms in the
# Theoviralogy graph's camera form (#1239 — the settled
# initial view is the composed scene, and navigation is
# how a reader reaches beyond it, the frame unmoved); and
# the triggers stand placed by function with their
# routing class in each point's own label (#1270 — the
# Boards and Staffing branches and the queue poller's
# place in the lane, stated at TRIG_GROUPS). GR #1343
# then scattered the points through the flow on her
# correction of the branches as a vertical list: the
# branches dissolved, each point standing at the place
# its function belongs — in its desk, in the lane, in a
# chain off the root, or at the root alone — the homes
# and their reasons stated at TRIG_CHAINS. The monitor
# area in the same batch became one area (#1234): the
# three counters and the three traces on the one surface,
# in the bar and in the panel alike. A worker
# stands only while its work is in hand, its state from its
# own lifecycle alone; a desk stands only while it has work
# in hand (her question of the same evening — settled
# movement folds away, and the desk with it); comment
# traffic forms no lines; in-hand lines name the work —
# repo, number, short title. The verifier stands removed
# from the legend until verification movement earns its slot
# back: the journal carries no verification movement to
# name one from. Depth levels Orchestrator / +Desks /
# +Workers govern how much of the tree stands. The working
# state animates (her direction, 2026-12-17, superseding the
# earlier animations-off note for this surface): a worker in
# hand breathes for the whole time its work is in hand, and
# the settings control still offers the same tree, static.
# The GUIP step (#1079, her direction of the same day —
# "we should have them signal their GUIP state and we can
# give them different working animations") then landed on
# that form: a worker's distance down its desk's column
# reads its phase (Gather nearest the desk, Prove farthest,
# banded in the layout's slot walk), its breathe quickens
# and deepens as the loop advances, and its flyout names
# the phase and the kind of read it is — the worker's own
# statement where its lifecycle carries one, the page's
# coarse derivation where none stands, the derivation
# never naming Understand (docs/signal.md states the
# field and the derivation both).
#
# The current-work view (#1081, the Author's direction of
# 2026-12-17 16:09 CST: "There's no way to view what's
# currently being worked on. That should fit in those
# panels as well...") stands on that form: a panel with
# the panels, first among them — directly under the tree,
# above Waiting — listing each open worker's work in its
# plain line (the worker's own viewer line; where none
# stands, the reference its record carries; where neither,
# the face's plain fallback), each entry naming its
# worker's desk and phase, open set only: a finished
# worker dissolved into its work and stands nowhere here,
# as everywhere on this page. The movement figures of the
# same direction stand as their own row of monitors in
# the tiles' subpanel at the bottom (the bottom panel,
# below): rates the journal states from its own events,
# over the window every figure's label names.
#
# The door/job groupings (#1162, the step #1080's landing
# record named and the supply #1157 stood up) draw
# on that form: a desk's workers stand banded by their
# standing door — the dispatch batch its desk stated on
# its lifecycle emissions (the envelope's `door` field) —
# a labelled sub-band per door in the desk's own column,
# its workers under their line, the door's name in plain
# words as the dispatching desk stated it. The composition
# is stated in docs/signal.md: door first (a door's
# place derives from its earliest standing worker's
# standing order, its name breaking a tie), phase distance
# within the door's band, the slots ordering within a
# phase; a worker carrying no door stands ungrouped in
# its column, the absence the record's, never filled. The
# band's label stands in layout room of its own at the
# band's head and thins with the desk face lines in the
# fit's order; the banding itself never thins. A grouped
# worker's flyout names its door. Live workers carry
# doors only after the deployment's package upgrade in
# the release flow (#1139) — until then the live columns
# stand ungrouped, as they do today, and the groupings
# stand proven on specimens.
# Livestream mode (#1082, the Author's ask of 2026-12-17
# 12:10 CST: off by default, hers alone; while on, the
# page carries her direction as events, never raw chat
# text) stood on that form with a switch in the bottom
# strip's dock until the page batch of 2026-12-18
# (#1168): her finding — "And a visible livestream
# button... Meaning other people can turn on livestream
# mode instead of just me" — took the control off the
# public page whole. That cure set the mode by her route
# alone — the `livestream` query parameter on the page's
# own URL — and her ruling of 2026-12-19 (#1400: "Did
# you make the livestream mode enableable to anyone
# (instead of a local toggle) again?") named the route
# a public switch in its turn: a parameter anyone can
# append to a public URL is enableable by anyone. That
# cure set the mode by a local toggle: the switch in
# the settings surface, its state held in the browser's
# own storage — and her correction of 2026-12-19
# (#1449: "Bro. I specifically told you twice not to
# make that accessible through the page at all.") named
# the switch the third form of the same control: a
# switch on the public page is a control on the public
# page, in whatever surface it stands. The control
# stands removed whole. No control on this page sets
# the mode — no button, no parameter, no switch, no
# stored state: the storage key the toggle's form read
# is inert, and nothing in the page reads it. The query
# parameter enables nothing: a URL carrying it behaves
# exactly like a URL without it. The mode's activation
# is by her route alone, in whatever form she states
# when she states it; until a viewing stands under it,
# the mode stands off in every viewing this page
# serves, and the moment the mode was set in a viewing
# stands as the mode's moment in it. The mode is
# named as exactly what it is, a viewing state
# and no kind of access control (docs/signal.md states
# the mode's whole naming). The journal's
# direction events
# (principal.directed: who she directed, at what, and the
# receiving desk's authored summary as the line) are not
# movement of any item — the fold skips them whole — and
# the page carries them only while the mode stands on,
# live: an event stands in the moves, in its own colour
# and mark, only where its moment is at or after the
# moment the mode was set in this viewing, so direction
# recorded while the mode stood off is never
# retro-shown; a fresh one travels to its recipient on
# the tree as it arrives. With the mode off the page
# carries none and shows no placeholder for them: off
# means absent.
#
# The bottom panel, re-derived (the page batch of
# 2026-12-18, #1167 — her finding: "And the bottom
# pannel has 19 UI items, none of which are where they
# belong"): the dock carries only what the spec names —
# the tiles' subpanel, the legend's colour chips riding
# with the dock (her design read of 2026-12-17), and one
# control bar: the depth bar (the writeup's three depth
# levels), the Animations toggle (the writeup's settings
# control), and the subpanel's own control. The tiles
# live in the subpanel (her corrected #1165, the same
# day: "It's not entirely accurate to say they should be
# removed. The tiles should live in an expandable
# subpanel control at the bottom of the screen"): the
# two rows the panel once carried standing — the
# monitors row and the movement figures' row — stand
# housed in it whole, the subpanel collapsed in the
# page's standing form, its control in the bar. The
# Waiting section, which stood hidden behind its tile,
# takes its siblings' form in the same act: it stands in
# the page's order when it holds items and stands absent
# when it holds none, and its tile in the subpanel
# counts it, never gates it.
#
# The re-founded page (#1207, 2026-12-18): the interim
# card page is replaced whole by the page the re-derived
# §6 of the plan specifies — re-derived from the Author's
# own writeup after the governing-spec failure (the
# writeup stood filed as an addendum and the interim
# shipped as the target) — and the paragraphs above stand
# as the record of the forms it supersedes. The build's
# order is §6.7's: the animations-off working state first
# (the page loads stilled; the motion layer is the
# animated scene grown onto the same tracked movement,
# switched on from the settings surface), and the working
# state owes the presence, not the flourish. The resting
# state (§6.1) stands empty — "No one's here! Connect
# your agent(s) to begin!" — until the deployment's first
# signal earns the Orchestrator's presence; with any
# signal standing, the scene stands. The monitors
# (§6.2) are three — Users, Desks, Workers — widgets in
# the monitor bar and bordered monitors in the panel the
# widgets open: no Monitors button stands anywhere, the
# counters are the open set only, the movement figures
# stand housed in the panel under the monitors, and the
# triggers view's place stands last among the panel's
# sections (§6.6), carried unbuilt for #1173's own act —
# no placeholder stands on the page for it. The list
# sections the interim page carried (the moves diary,
# the current-work list, Waiting, Landed) are retired:
# movement is shown in the scene, waiting work stands on
# its desk's face and at the Orchestrator's place (the
# deskless items the fold keys under no desk), lines
# travel with their workers and are never collected into
# a feed — her directions travel the same way, under the
# #1082 discipline the paragraphs above state, and stand
# in no list — and current work is read in the flyouts.
# Every
# control stands under the form rule (§6.5): a button
# names its act, state shows in the control's own form,
# settings live in the settings surface. The fit (§6.10)
# is measured at the Author's target — 720x1600 device
# pixels at DPR 2, a 360x800 CSS viewport — and the
# panel/scene coupling stands in the layout itself: the
# column's flex leaves the scene its box in both states
# of the panel, and the fit reads that box whole
# (treeArea). #1196's dock specimen is this build's bar,
# and it passes on this page.
#
# The page's data path is the serving endpoint's state answer,
# read by its shape at view time (the generator renders no feed
# for this page; an export-fed board is the lag the Author named
# as failure). Two contracts stand: the domain document — the
# read layer's prepared presentation state (GR #1767), which
# the page lives whole in the domain life (GR #1818) — and the
# journal form of the plan §3.6 envelope, which the state and
# feed lives below read on a deployment that still serves it.
# The boot takes the domain life from the answer's shape when
# the answer is the domain document; against the domain serve
# no part of the page fetches or derives from the journal feed,
# which that deployment refuses (GR #1769).
#
# Discipline the page is built under (plan §3.7/§4.5): current
# state is resolved live from GitHub when the page renders, never
# read from a maintained copy; a stale feed renders as stale,
# visibly — and the bar is seconds, so the banner fires at one
# minute; elapsed time counts only from a sourced start (a claim
# or a worker-start event in the journal), and anything else reads
# "elapsed unknown" rather than a fabricated number.
#
# Viewer lines (issue #951, the Author's direction and her
# rendering term, 2026-12-17): an item may carry a line of at
# most 15 words in plain language for an outside viewer —
# authored by the worker doing the work on its own emission, or
# extracted by the journal's derivation from the text the event
# carries, the item's served fields naming which (`line`,
# `line_source`). The line lives on the item's face: in its
# flyout, and travelling with its worker in the scene —
# "the idea is that it's something people can watch". The
# in-hand line itself keeps its own stated form (repo,
# number, short title — nothing else); the viewer line
# stands as its own sentence beside it.
#
# Stage 4 of the graph's scale (GR #1344, on #1343's
# scattered ground): the level of detail is a function of
# the view whole — the fit's scale and the reader's zoom
# together (the effective scale, detailFor's one table):
# zooming into a deep-fitted tree restores the dress the
# fit had thinned, zooming out sheds it, and no zoom ever
# moves a place — within a standing layer set only dress
# changes. What changes the set re-deals: a depth change
# and a layer switch are new sets, and the dealing
# re-forms around what stands. The settings surface
# carries the layer switches beside the depth bar, in
# the surface's switch form: Triggers, Lanes,
# GPU chain and Job holders (GR #1464 — the Author's
# defaults: every layer off by default except the
# lanes). The desk tier carries no switch (GR #1818,
# the truth pass, retiring GR #1464's boards switch):
# a desk stands in the tree as the tier between the
# root and its workers, in every view the tree picture
# draws — the tier is the tree's structure, not a
# layer — and its homed trigger points stand in their
# home when the triggers layer stands. The GPU lane stands congruent with
# the rest of the graph: its head takes the place-head
# form (a square in its own colour, its name centred
# beneath), its standing work is arranged by the
# stacking law in its standing order at the lane
# points' label measure, its private pitch set is
# retired, and it stands under the lanes switch and
# the GPU chain's own switch in series. Job holders
# (GR #1408) take the diamond the lane's head vacated,
# in their desk's colour — a triangle is a seat, a
# diamond is machinery, and the drawing's triangle
# count is the header's worker count by construction;
# the legend names the form and a holder's flyout
# names it a job holder — and the holders' own switch
# governs their drawing, off by default: off, a holder
# is not drawn at all. Read-only workers carry no
# switch and stand by default wherever worker forms
# stand (GR #1464), in GR #1455's distinct form when
# that build lands. The Orchestrator takes the circle its own
# table has always named, so root, convening, and
# desk stand as three forms. And the state answers'
# view_scope (GR #1323) is honored in the drawing: a
# desk the scope does not name does not stand — in the
# scene, in the counts, in the tiles — while the record
# is served whole and the fold is untouched.
#
# The panel system (GR #1351, the Author's correction of
# 2026-12-19 05:30 CST — the three monitors were merged
# into one monitor instead of standing independent
# inside one Agents panel, and the panel system around
# them was lost with the merge): the strip holds
# several monitor widgets, differentiated by their
# colour stylings, and each opens its own panel — the
# panels are different surfaces, not one panel with
# sections. The Agents panel carries the three monitors
# — Users, Desks, Workers — standing independent, each
# with its own counter and its own chart, the movement
# figures housed under them as §6.2 names; the Work
# panel carries the work in hand; the Board panel
# carries the restored board views (below); the
# Triggers panel carries the trigger detail, last in
# the panel family as §6.6 fixes its place. The
# choreography is the writeup's: the Agents widget's
# face is a monitor's widget (the selected monitor's
# name, count and trace in its colour — the Desks
# monitor stands as the face before any visit, the
# writeup's example monitor standing as the door's
# first face); inside the panel one monitor stands
# selected, its background slightly different; a tap on
# another swaps the selection; a tap on the selected
# expands it to fill the panel, its chart labelled, its
# scrub reading that monitor's count at the dragged
# moment. Back unwinds in stages — expanded, panel,
# strip — and collapsing lands the strip's identity on
# the widget the panel came from: for Agents, the
# selected monitor's widget stands as the strip's face.
# While a panel stands, its widget's tap is Back, as
# the strip's tap has always been; another widget's tap
# switches panels.
#
# The Workers monitor groups the standing workers by
# kind (the Author's term on #1351, 2026-12-19 17:37
# CST): a class account under its head states the two
# classes apart — the active count and the read-only
# count — and its expanded form groups the workers
# themselves: together (one list, the read-only class
# tagged on its workers), apart (two headed groups), or
# one class without the other, under a class switch
# naming the classes it shows. The classes are the
# record's own marking (GR #1453): a worker whose
# standing start carries the marking is read-only;
# unmarked is active, never a third state. The fold
# reads the marking from the starts; the served
# record's worker record carries it since GR #1455
# landed that state-to-page leg, and the grouping
# reads the record's field where it stands —
# #1455's landing completed the state life's
# grouping with no page change. The expanded Workers
# monitor also carries the seat account — per pool,
# the working seats, the read-only seats named apart
# (never inside the counted set, the staffing
# derivation's own rule), the reserved seat standing
# as a seat while the pool stands below its order, and
# the order — read from the served record's staffing
# section in the staffing record's own form, standing
# absent where the record carries no section: the
# monitor shows what the record states and invents
# nothing (the section's supply leg stands filed as
# GR #1550).
#
# The Board panel restores the board views the
# re-founded page removed instead of relocating (the
# Author's missing-75% term on #1351, 2026-12-19 17:41
# CST), enumerated from the page's own history — the
# interim page's sections before the #1207 rebuild:
# Open issues (the journal's open issue items standing
# as their own view, under her name for them), Recently
# closed (the retired Landed in the last hour, under
# her name: terminal items whose last work movement
# stands within the hour, its cap and more-line),
# Waiting (the retired section whole, its historical
# derivation), and Latest (the retired Latest, in plain
# words, re-derived over the fold's items — each item's
# latest work movement in its plain line; directions
# stand nowhere in it, under the standing discipline).
# Working now is not among them: it was never lost — it
# stands as the work in hand, in the Work panel here.

# The §3.6 envelope the journal's endpoint serves and the page
# folds. The generator no longer reads a journal — the tuple
# stands here as the contract's stated form in the codebase,
# and the demo's tests pin the page's feed shape against it.
# `line` is the envelope's own field (the authored viewer line);
# `line_source` is the derivation's, served beside the envelope
# on each item (issue #951). `phase` is the envelope's own
# field too (issue #1079): the worker's stated GUIP step,
# served on the lifecycle movements that carry one and absent
# where none was stated. `door` likewise (issue #1157): the
# dispatch batch the worker belongs to, stated by its desk,
# served where one stands and absent where none does.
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
    "line",
    "line_source",
    "label",
    "phase",
    "door",
)


SIGNALING_CSS = """\
:root {
  --ink: #ece9e0; --muted: #9aa1ad; --paper: #101216; --card: #1a1d24;
  --card2: #22262f; --line: #333947;
  --move: #43b581; --wait: #e0a52e; --blocked: #e0524d; --idle: #7a8191;
  --merged: #8f7ff5; --live: #e88bb0;
}
* { box-sizing: border-box; }
body {
  margin: 0; height: 100dvh; overflow: hidden;
  display: flex; flex-direction: column;
  background: var(--paper); color: var(--ink);
  font: 16px/1.5 -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}
/* The status indicator (the Author's witness findings,
   #1219): the header is not a title block — it is a tiny,
   tappable status indicator standing in the top right of
   the screen, its dot carrying the feed's state in its
   colour, and a tap opens the small card that states the
   state in words: the feed line, and the stale warning
   when the feed stands stale. The scene takes the rest of
   the screen; nothing else stands above it. */
.statusbtn {
  position: fixed; top: 8px; right: 10px; z-index: 6;
  width: 30px; height: 30px; padding: 0;
  display: flex; align-items: center; justify-content: center;
  background: var(--card); color: var(--muted);
  border: 1px solid var(--line); border-radius: 999px; cursor: pointer;
}
.statusbtn.on { color: var(--ink); border-color: var(--ink); }
/* One circle in every state (GR #1513). Colour alone
   carries live, stale, down, and behind; the box does
   not grow into a pill. */
.statusdot { width: 11px; height: 11px; border-radius: 999px;
  background: var(--idle); display: block; flex: 0 0 11px; }
.statusdot.live { background: var(--move); }
.statusdot.stale { background: var(--wait); }
.statusdot.down { background: var(--blocked); }
.statusdot.behind { background: var(--blocked); }
.statuspop {
  position: fixed; top: 44px; right: 10px; z-index: 6;
  max-width: min(320px, calc(100vw - 20px));
  background: var(--card); border: 1px solid var(--line);
  border-radius: 8px; padding: 10px 12px;
}
.statuspop[hidden] { display: none; }
.feedline { font-size: 12px; color: var(--muted); margin: 0; }
/* The banner, not the dot (GR #1513). A bare .stale
   also matched the indicator and stretched it into a
   pill; the card is this element alone. */
#stale {
  margin: 8px 0 0; padding: 8px 10px;
  background: var(--blocked); color: #fff; font-weight: 600; border-radius: 6px;
  font-size: 12px;
}
/* The scene is the main area (the re-derived §6.3): it takes
   the height the page leaves above the dock — the status
   indicator floats over its top right corner and takes no
   height from it — in both states of the panel: the
   panel's form and the scene's fit are one surface
   (§6.10), carried here by the column's flex: the dock
   grows, the scene's area shrinks, and the fit is measured
   against the area that stands. */
.sig-main {
  flex: 1 1 auto; min-height: 0; width: 100%;
  max-width: 620px; margin: 0 auto; padding: 0 14px;
  display: flex; flex-direction: column; position: relative;
}
.tree {
  flex: 1 1 auto; min-height: 0; position: relative; overflow: hidden;
  cursor: grab; touch-action: none;
  background:
    radial-gradient(120% 90% at 50% 0%, #171a21 0%, var(--paper) 62%);
}
.tree.navdrag { cursor: grabbing; }
.tree.navdrag .treefit { transition: none; }
.tree::before {
  content: ""; position: absolute; inset: 0; pointer-events: none;
  background:
    radial-gradient(42% 30% at 50% 44%, rgba(236, 233, 224, .07) 0%,
      rgba(236, 233, 224, 0) 70%);
  animation: scenebreath 7s ease-in-out infinite;
}
@keyframes scenebreath { 0%, 100% { opacity: .45; } 50% { opacity: 1; } }
/* A journal with no signal yet (GR #1335): the scene is
   mostly black, and the house's desks stand in it as
   inactive monitors. The breath stays down so the dark
   reads as empty, not as a living room. */
.tree.empty-scene { background: #07080a; }
.tree.empty-scene::before { animation: none; opacity: .12; }
.treefit { position: absolute; left: 0; top: 0; transform-origin: 0 0;
  transition: transform .45s ease; will-change: transform; }
.tree svg { display: block; }
.empty {
  position: absolute; inset: 0; display: flex; align-items: center;
  justify-content: center; text-align: center;
  color: var(--muted); padding: 44px 12px 30px; font-size: 19px; margin: 0;
}
.empty[hidden] { display: none; }
/* The dock (the re-derived §6.2/§6.5, as corrected by the
   Author's witness findings, #1219): the bottom UI is
   exactly one row — the one monitor widget and the gear
   that opens the settings surface — with the panel the
   widget opens and the settings surface standing above
   the row when they stand at all. The legend stands
   behind the ? toggle at the top left of the screen
   (GR #1342, the Author's words on #1336's face: "The
   legend at the top of the page should be managed by a
   ? toggle in the top left of the screen and should
   present in a way that makes sense in that flow."): the
   ? mirrors the status indicator's form across the top
   of the screen, a tap presents the legend as a card
   over the scene's top-left corner, Back or a second
   tap closes it, and while it is closed nothing of the
   legend occupies the scene. It does not stand in the
   dock.
   The depth control lives in the settings surface with
   the animations switch: the gear houses both. No button
   carries a state-sentence: a button names its act, state
   shows in the control's own form, and settings live in
   the settings surface (§6.5's form rule). */
.stripdock {
  flex: 0 0 auto; width: 100%;
  max-width: 620px; margin: 0 auto;
  padding: 6px 10px calc(8px + env(safe-area-inset-bottom));
  background: var(--paper); border-top: 1px solid var(--line);
}
.legendbtn {
  position: fixed; top: 8px; left: 10px; z-index: 6;
  width: 30px; height: 30px; padding: 0;
  display: flex; align-items: center; justify-content: center;
  background: var(--card); color: var(--muted);
  border: 1px solid var(--line); border-radius: 999px; cursor: pointer;
  font-size: 15px; font-weight: 600; line-height: 1;
}
.legendbtn.on { color: var(--ink); border-color: var(--ink); }
.legendpop {
  position: fixed; top: 44px; left: 10px; z-index: 6;
  max-width: min(320px, calc(100vw - 20px));
  background: var(--card); border: 1px solid var(--line);
  border-radius: 8px; padding: 10px 12px;
}
.legendpop[hidden] { display: none; }
.legend { display: flex; flex-direction: column; gap: 7px;
  align-items: flex-start;
  font-size: 12px; color: var(--muted); margin: 0; }
.legend > span { display: flex; align-items: center; }
.legendstory { margin: 9px 0 0; font-size: .82rem; line-height: 1.45; }
.legendstory a { color: var(--ink); text-decoration: underline; }
.legend .sw { display: inline-block; width: 12px; height: 12px;
  border-radius: 2px; margin-right: 5px; vertical-align: -1px; }
.legend .sw.root { background: #0b0b0d; border: 1px solid var(--ink);
  border-radius: 50%; }
.legend .sw.desk { background: hsl(152, 52%, 40%); }
.legend .sw.wrkr { width: 13px; height: 12px; border-radius: 0;
  background: hsl(152, 52%, 58%); clip-path: polygon(50% 0, 100% 100%, 0 100%); }
.legend .sw.ro { width: 13px; height: 12px; border-radius: 0;
  background: hsl(152, 52%, 58%); clip-path: polygon(50% 0, 100% 100%, 0 100%);
  position: relative; }
.legend .sw.ro::after { content: ""; position: absolute;
  left: 3.5px; top: 3.5px; width: 6px; height: 5.5px;
  background: var(--card); clip-path: polygon(50% 0, 100% 100%, 0 100%); }
.legend .sw.hldr { width: 11px; height: 11px; border-radius: 0;
  background: hsl(152, 52%, 58%); transform: rotate(45deg);
  margin: 0 9px 0 4px; }
.legend .sw.jrnl { width: 10px; height: 14px; border-radius: 2px;
  background: #0b0b0d; border: 1px solid var(--ink);
  margin: 0 7px 0 2px; vertical-align: -3px; }
.legend .dash { display: inline-block; width: 18px; border-top: 2px dashed #e88bb0;
  margin-right: 5px; vertical-align: middle; }
.depthbar { display: flex; gap: 6px; flex: 1 1 auto; min-width: 0; }
.depthbar button {
  flex: 1 1 0; min-width: 0; background: var(--card); color: var(--muted);
  border: 1px solid var(--line); border-radius: 999px;
  padding: 6px 4px; font-size: 13px; cursor: pointer;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.depthbar button.on { color: var(--ink); border-color: var(--ink); font-weight: 600; }
.setbtn {
  flex: 0 0 auto; width: 42px; min-height: 42px; padding: 0;
  display: flex; align-items: center; justify-content: center;
  background: var(--card); color: var(--muted);
  border: 1px solid var(--line); border-radius: 8px; cursor: pointer;
}
.setbtn.on { color: var(--ink); border-color: var(--ink); }
#settingspanel { padding: 2px 2px 8px; }
#settingspanel[hidden] { display: none; }
.depthset { margin-top: 10px; cursor: default; }
.depthset > span { flex: 0 0 auto; }
.navset { margin-top: 10px; cursor: default; }
.navset > span { flex: 0 0 auto; }
.navreset {
  background: var(--card); color: var(--ink);
  border: 1px solid var(--line); border-radius: 999px;
  padding: 6px 14px; font-size: 13px; cursor: pointer;
  font: inherit;
}
.setrow { display: flex; align-items: center; gap: 10px;
  font-size: 14px; color: var(--ink); cursor: pointer; }
.setrow input {
  appearance: none; -webkit-appearance: none; margin: 0;
  width: 44px; height: 24px; border-radius: 999px; flex: 0 0 auto;
  background: var(--card2); border: 1px solid var(--line);
  position: relative; cursor: pointer; transition: background .2s ease;
}
.setrow input::before {
  content: ""; position: absolute; top: 2px; left: 2px;
  width: 18px; height: 18px; border-radius: 50%;
  background: var(--muted); transition: left .2s ease, background .2s ease;
}
.setrow input:checked { background: hsl(152, 40%, 30%); }
.setrow input:checked::before { left: 22px; background: var(--ink); }
/* The monitor bar (§6.2, as re-derived by GR #1351
   against the Author's correction of 2026-12-19: the
   three monitors were merged into one monitor by #1234
   instead of standing independent inside one Agents
   panel): the bar is one row carrying the monitor
   widgets and the settings gear. Each widget is its
   panel's door, differentiated by its colour styling —
   the Agents widget widest, its face a monitor's widget
   (the selected monitor's name and count over its own
   trace, in its colour); the others carry their name
   and their panel's headline count. A reading with
   nothing to monitor stands inactive (dimmed — a heart
   monitor with no one to monitor). The widget is the
   control: tapping it opens its panel; while a panel
   stands, its widget's tap is Back, as the strip's tap
   has always been; and when a panel collapses, the
   widget it came from becomes the resting bar's
   identity, standing with the identity background. */
.monitorbar {
  display: flex; gap: 6px; align-items: stretch;
}
.mwidgets { display: flex; gap: 6px; flex: 1 1 auto;
  min-width: 0; }
.mwidget {
  flex: 1 1 0; min-width: 0; display: block;
  background: var(--card);
  border: 1px solid var(--line);
  border-top: 3px solid var(--mc, var(--line));
  border-radius: 8px; overflow: hidden;
  color: var(--ink); font: inherit; cursor: pointer;
  padding: 4px 5px 5px; text-align: left;
}
.mwidget.face { flex: 1.6 1 0; }
.mwidget.identity { background: var(--card2); }
.mwidget.open { border-color: var(--mc, var(--line)); }
.mwidget .mchart { display: block; margin-top: 2px; }
.mwidget .mchart svg { height: 20px; }
.mwname { display: block; font-size: 9px;
  text-transform: uppercase; letter-spacing: 0;
  color: var(--mc, var(--muted)); white-space: nowrap;
  overflow: hidden; text-overflow: ellipsis; }
.mwcount { display: block; font-size: 17px;
  line-height: 1.15; }
.mwidget.idle { opacity: .45; }
.mstats { display: flex; align-items: baseline; gap: 14px; }
.mstat { display: inline-flex; align-items: baseline;
  gap: 5px; min-width: 0; }
.mstat .mname { color: var(--mc, var(--muted)); }
.mstat .mcount { margin-left: 0; }
.mstat.idle { opacity: .45; }
/* The panel (§6.2, GR #1351): the dock's panel area,
   themed by the opening widget's colour; the panels
   stand inside it as different surfaces, one at a time
   — the Agents panel's three independent monitors, the
   Work panel's tiles, the Board panel's restored views,
   the Triggers panel's detail (§6.6; #1173 — every
   named trigger in the chain with its last firing, its
   cadence, and its state). Inside a panel of monitors,
   one monitor stands selected — its background slightly
   different, the writeup's mark — and at the expanded
   stage the selected monitor fills the panel and the
   others stand down. */
#monitorpanel {
  margin: 0 0 8px; border-radius: 10px; padding: 8px;
  background: linear-gradient(180deg,
    hsla(var(--ph, 220), 45%, 45%, .16), hsla(var(--ph, 220), 45%, 45%, .05));
  border: 1px solid var(--line);
}
#monitorpanel[hidden] { display: none; }
.panelpage[hidden] { display: none; }
.monitorsrow { display: flex; gap: 6px; }
/* The Board panel's monitors carry the views' whole
   names — Open issues, Recently closed — which a
   four-across row at phone width truncates to nothing:
   the row stands two by two, each name whole. */
#panel-board .monitorsrow { flex-wrap: wrap; }
#panel-board .monitor { flex: 1 1 40%; }
.monitor {
  flex: 1 1 auto; min-width: 0; background: var(--card);
  border: 1px solid var(--line);
  border-radius: 8px; padding: 6px 8px; cursor: pointer;
}
.monitor.selected { background: var(--card2); }
#monitorpanel.expanded .monitor:not(.expanded) {
  display: none; }
/* The Workers monitor's class account (GR #1351's
   grouping term): the two classes stated apart under
   the head — the active count and the read-only count,
   each in its own line, standing wherever the monitor
   stands. */
.mclasses { display: flex; gap: 10px; margin-top: 3px;
  font-size: 11px; color: var(--muted); }
.mclass b { color: var(--ink); font-weight: 600; }
/* The expanded Workers monitor's groups and seat
   account: they stand in the expanded form only — the
   panel-filling read the expansion exists to carry. */
.wgroups, .seataccount { display: none; }
.monitor.expanded .wgroups,
.monitor.expanded .seataccount { display: block; }
.wswitch { display: flex; gap: 4px; margin: 8px 0 6px; }
.wswitch button {
  flex: 1 1 0; background: var(--card); color: var(--muted);
  border: 1px solid var(--line); border-radius: 6px;
  font: inherit; font-size: 11px; padding: 3px 2px;
  cursor: pointer;
}
.wswitch button.on { background: var(--card2);
  color: var(--ink); border-color: var(--muted); }
.wgroup { margin-top: 6px; }
.wgroup .wghead { font-size: 11px; text-transform: uppercase;
  letter-spacing: .05em; color: var(--muted); }
.wlist { list-style: none; margin: 3px 0 0; padding: 0; }
.wlist li { display: flex; gap: 6px; align-items: baseline;
  font-size: 12px; padding: 2px 0; min-width: 0; }
.wlist .wname { font-weight: 600; white-space: nowrap; }
.wlist .wref { color: var(--muted); white-space: nowrap;
  overflow: hidden; text-overflow: ellipsis; }
.wlist .wtag { flex: 0 0 auto; font-size: 10px;
  text-transform: uppercase; letter-spacing: .04em;
  color: var(--mc, var(--muted));
  border: 1px solid var(--line); border-radius: 999px;
  padding: 0 6px; }
.wempty { font-size: 12px; color: var(--dim); }
.seataccount { margin-top: 10px; border-top: 1px solid
  var(--line); padding-top: 6px; }
.seataccount .sahead { font-size: 11px;
  text-transform: uppercase; letter-spacing: .05em;
  color: var(--muted); }
.seataccount .saline { font-size: 12px; margin-top: 3px; }
.seataccount .saline b { font-weight: 600; }
/* The Board panel's lines: the restored views' content
   — one line per item, its reference, its title, and
   its standing in plain words with its moment. */
.blines { list-style: none; margin: 6px 0 0; padding: 0; }
.bline { display: flex; gap: 7px; align-items: baseline;
  padding: 4px 2px; border-top: 1px solid var(--line);
  font-size: 12px; min-width: 0; }
.bline:first-child { border-top: 0; }
.bline .bref { font-weight: 600; white-space: nowrap; }
.bline .btitle { flex: 1 1 auto; min-width: 0;
  white-space: nowrap; overflow: hidden;
  text-overflow: ellipsis; color: var(--ink); }
.bline .bmeta { flex: 0 0 auto; color: var(--muted);
  font-size: 11px; white-space: nowrap; }
.bmore { font-size: 12px; color: var(--dim); margin: 4px 2px; }
.bempty { font-size: 12px; color: var(--dim); margin: 6px 2px; }
/* The prepared forms (GR #1732): the Work panel's metrics
   and work-in-hand list, and the Board's tabs, filters and
   table — the panels that bind the read layer's prepared
   presentation state, rendered from its rows as they
   stand. Their vocabulary is the panels' own: compact,
   plain, and bounded by the panel's scroll region like
   every other panel's content. */
.pmetrics { display: flex; flex-wrap: wrap; gap: 4px 12px;
  margin: 6px 2px 2px; font-size: 12px; color: var(--muted); }
.pmetrics b { color: var(--ink); font-weight: 600; }
.pdesk { font-size: 11px; text-transform: uppercase;
  letter-spacing: .05em; color: var(--muted); margin: 8px 2px 2px; }
.pwork { list-style: none; margin: 2px 0 0; padding: 0; }
.pwork li { padding: 3px 2px; border-top: 1px solid var(--line);
  font-size: 12px; min-width: 0; }
.pwork li:first-child { border-top: 0; }
.pwork .pwname { font-weight: 600; }
.pwork .pwitem { color: var(--ink); }
.pwork .pwflag { color: var(--dim); }
.btabs { display: flex; gap: 4px; margin: 6px 2px 2px; }
.btabs button { flex: 0 0 auto; background: var(--card);
  color: var(--muted); border: 1px solid var(--line);
  border-radius: 6px; font: inherit; font-size: 12px;
  padding: 3px 10px; cursor: pointer; }
.btabs button.on { background: var(--card2); color: var(--ink);
  border-color: var(--muted); }
.bfilters { display: flex; gap: 6px; margin: 4px 2px; }
.bfilters select { flex: 1 1 0; min-width: 0; font: inherit;
  font-size: 12px; background: var(--card); color: var(--ink);
  border: 1px solid var(--line); border-radius: 6px;
  padding: 3px 4px; }
.bscroll { overflow-x: auto; margin-top: 4px; }
.btable { border-collapse: collapse; width: 100%;
  min-width: 500px; font-size: 12px; }
.btable th { text-align: left; font-size: 11px;
  text-transform: uppercase; letter-spacing: .04em;
  color: var(--muted); font-weight: 600; padding: 3px 4px;
  border-bottom: 1px solid var(--line); cursor: pointer;
  white-space: nowrap; }
.btable td { padding: 3px 4px; border-top: 1px solid
  var(--line); vertical-align: top; }
.btable .bnum { white-space: nowrap; font-weight: 600; }
.btable .btitle { color: var(--ink); min-width: 150px; }
.btable .bnw { white-space: nowrap; }
.mhead { display: flex; align-items: baseline; gap: 6px; }
.mname { font-size: 11px; text-transform: uppercase;
  letter-spacing: .05em; color: var(--muted);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.mcount { font-size: 19px; line-height: 1.1; margin-left: auto; }
.mchart { position: relative; margin-top: 4px; }
.mchart svg { display: block; width: 100%; height: 34px; }
.monitor.expanded .mchart svg { height: 96px; }
.mchart .trace { fill: none; stroke: var(--mc, var(--ink));
  stroke-width: 1.6; vector-effect: non-scaling-stroke; }
.mchart .area { fill: var(--mc, var(--ink)); opacity: .14; stroke: none; }
.mlabels { display: none; }
.monitor.expanded .mlabels {
  display: flex; justify-content: space-between;
  font-size: 11px; color: var(--muted); margin-top: 3px;
}
.mtooltip {
  position: absolute; top: -6px; transform: translate(-50%, -100%);
  background: var(--card2); color: var(--ink); border: 1px solid var(--line);
  border-radius: 6px; padding: 2px 7px; font-size: 12px;
  white-space: nowrap; pointer-events: none; z-index: 3;
}
/* A panel's lower region (§6.6; #1173): each panel's
   content under its head stands in a bounded region
   that scrolls inside itself — the triggers census
   stands seventeen rows tall; an unbounded panel would
   take the scene the page exists to show — opening a
   panel never costs the tree its area, and the fit
   holds in the panel's open state as in its shut one. */
.panelscroll { max-height: 240px; overflow-y: auto; }
/* At the expanded stage the selected monitor fills the
   panel (§6.2): the Agents panel's lower region stands
   down, and returns as the stage unwinds. The Board
   panel's region is its expanded monitor's content —
   it stands, and taller. */
#monitorpanel.expanded #panel-agents .panelscroll {
  display: none; }
#monitorpanel.expanded #panel-board .panelscroll {
  max-height: 320px; }
/* The triggers view (§6.6; #1173): a two-column grid of
   trigger cards under a plain heading, last among the
   panel's sections. A card names its trigger, its state,
   its last firing with its time, its cadence, its routing
   (#1246 — where its firing actually goes), and — where
   the census names one — its note. */
.trigtitle { margin-top: 8px; font-size: 11px;
  text-transform: uppercase; letter-spacing: .05em;
  color: var(--muted); }
.triggers { display: grid; grid-template-columns: 1fr 1fr;
  gap: 6px; margin-top: 4px; }
.trigger { min-width: 0; background: var(--card);
  border: 1px solid var(--line); border-radius: 8px;
  padding: 6px 8px; }
.trigger .thead { display: flex; align-items: baseline;
  gap: 6px; }
.tname { font-size: 12px; font-weight: 600; }
.tstate { margin-left: auto; font-size: 11px;
  white-space: nowrap; color: var(--muted); }
.tstate.ok { color: #43b581; }
.tstate.stale { color: #e8a33d; }
.tstate.refused, .tstate.failed { color: #f04747; }
.tlast { font-size: 11px; margin-top: 2px; }
.tdetail, .tcad, .troute, .tnote { font-size: 11px;
  color: var(--muted); margin-top: 2px; }
.strip { display: flex; gap: 6px; }
.strip[hidden] { display: none; }
/* The figures' row wraps at phone width: five tiles at a
   third of the panel each, so a figure's label — its name
   and its window — stands in two lines at most, never a
   five-line column that swells the panel. */
#figstrip { margin-top: 6px; flex-wrap: wrap; }
#figstrip .widget { flex: 1 1 30%; }
/* The work-in-hand tiles (the Author's witness finding,
   item 11 on #1219): the panel's own section for the
   scene's tiles, standing after the figures and before
   the triggers slot (§6.6's last place stands). A tile is
   a worker's item in hand as a card — its number, its
   title, its PR/CI state in words with the node's own
   mark colours — and a tap opens the worker's flyout, the
   same detail the scene's tap opens. */
.tileshead { font-size: 11px; letter-spacing: .08em;
  text-transform: uppercase; color: var(--dim);
  margin: 10px 2px 5px; }
.tiles { display: flex; flex-direction: column; gap: 5px; }
.tile { display: flex; align-items: center; gap: 8px;
  width: 100%; text-align: left; cursor: pointer;
  background: var(--card); color: var(--ink); font: inherit;
  border: 1px solid var(--line); border-radius: 8px;
  padding: 6px 8px; }
.tile .tdot { flex: 0 0 auto; width: 10px; height: 10px;
  border-radius: 50%; background: var(--wc, var(--idle)); }
.tile .tmain { flex: 1 1 auto; min-width: 0; }
.tile .tref { font-weight: 600; font-size: 13px; }
.tile .ttitle { display: block; font-size: 12px;
  color: var(--dim); white-space: nowrap; overflow: hidden;
  text-overflow: ellipsis; }
.tile .tby { display: block; font-size: 11px; color: var(--dim); }
.tile .tchip { flex: 0 0 auto; font-size: 11px;
  border: 1px solid var(--line); border-radius: 999px;
  padding: 2px 7px; white-space: nowrap; }
.tile .tchip.ci-green { color: var(--move);
  border-color: var(--move); }
.tile .tchip.ci-red { color: var(--blocked);
  border-color: var(--blocked); }
.tile .tchip.ci-running { color: var(--wait);
  border-color: var(--wait); }
.tile .tchip.ci-none { color: var(--dim); }
.tilesempty { font-size: 12px; color: var(--dim);
  margin: 2px; }
.widget {
  flex: 1 1 0; min-width: 0; background: var(--card);
  border: 1px solid var(--line); border-top: 3px solid var(--wc, var(--line));
  border-radius: 8px; padding: 5px 4px 4px; text-align: center;
  color: var(--ink); font: inherit;
}
button.widget { cursor: pointer; }
.widget b { display: block; font-size: 17px; line-height: 1.15;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.widget span { font-size: 10px; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); display: block; line-height: 1.3; }
.tlabel { fill: var(--ink); font-size: 11.5px; text-anchor: middle; pointer-events: none; }
.tlabel.side { text-anchor: start; font-size: 13px; font-weight: 600; }
.tlabel.ref, .tlabel.plain { fill: var(--muted); }
.tlabel.tag { text-anchor: start; font-size: 10.5px; fill: var(--muted); }
.tlabel.deskname { font-size: 13px; font-weight: 600; }
.tlabel.deskitem { text-anchor: middle; font-size: 10.5px; fill: var(--muted); }
.tlabel.doorlabel { font-size: 11px; font-weight: 600; letter-spacing: .04em; fill: var(--ink); opacity: .85; }
.tlabel.route { font-size: 9.5px; font-weight: 600; letter-spacing: .05em; fill: hsl(190, 55%, 62%); opacity: .9; }
.cimark circle.markdot { stroke: var(--paper); stroke-width: 1.5; }
.cimark.ci-green circle.markdot { fill: var(--move); }
.cimark.ci-red circle.markdot { fill: var(--blocked); }
.cimark.ci-running circle.markdot { fill: var(--wait); }
.cimark.ci-none circle.markdot { fill: none; stroke: var(--idle); }
.cimark .glyph { stroke: #fff; stroke-width: 1.6; fill: none;
  stroke-linecap: round; stroke-linejoin: round; display: none; }
.cimark.ci-green .g-tick { display: block; }
.cimark.ci-red .g-bang { display: block; }
.cimark.ci-running .g-bars { display: block; }
.cimark .bangdot { fill: #fff; display: none; }
.cimark.ci-red .bangdot { display: block; }
.tedge { fill: none; stroke-width: 1.5; opacity: .65; }
.tedge.quiet { opacity: .2; }
.tnode { cursor: pointer; }
.tnode:focus { outline: none; }
.tnode:focus .halo, .tnode:hover .halo { opacity: .35; }
.tnode .halo { fill: none; stroke: var(--ink); stroke-width: 1; opacity: 0; }
.tnode.blocked .shape { stroke: var(--blocked); stroke-width: 2; }
.tnode.stale .shape { opacity: .4; }
.tnode.stale .halo { stroke-dasharray: 3 3; opacity: .3; }
.tnode.stale text { opacity: .55; }
.tnode.working .workhalo { animation: workpulse 2.4s ease-in-out infinite; will-change: opacity; }
@keyframes workpulse { 0%, 100% { opacity: .08; } 50% { opacity: .6; } }
.tnode.working.phase-gather .workhalo { animation-name: workpulse-gather; animation-duration: 5.4s; }
.tnode.working.phase-understand .workhalo { animation-name: workpulse-understand; animation-duration: 4.2s; }
.tnode.working.phase-prove .workhalo { animation-name: workpulse-prove; animation-duration: 1.5s; }
@keyframes workpulse-gather { 0%, 100% { opacity: .08; } 50% { opacity: .3; } }
@keyframes workpulse-understand { 0%, 100% { opacity: .08; } 50% { opacity: .42; } }
@keyframes workpulse-prove { 0%, 100% { opacity: .08; } 50% { opacity: .75; } }
.tnode.pop { animation: popfade .45s ease-out; }
@keyframes popfade { 0% { opacity: 0; } 100% { opacity: 1; } }
.travel-layer { position: absolute; inset: 0; overflow: hidden; pointer-events: none; }
.traveler {
  position: absolute; left: 0; top: 0; max-width: 218px;
  background: var(--card2); color: var(--ink);
  border: 1px solid var(--line); border-left: 3px solid var(--move);
  border-radius: 8px; padding: 6px 9px; font-size: 12.5px; line-height: 1.35;
  box-shadow: 0 4px 14px rgba(0, 0, 0, .35);
  transition: transform .9s cubic-bezier(.3, .7, .3, 1), opacity .45s ease;
  will-change: transform, opacity;
}
.traveler .trav-meta { display: block; font-size: 11px; color: var(--muted); margin-top: 2px; }
.traveler.direction { border-left-color: var(--live); }
.traveler.facepalm { border-left-color: hsl(16, 80%, 55%); }
.flow-layer { position: absolute; inset: 0; overflow: hidden; pointer-events: none; }
.flowpulse {
  position: absolute; left: 0; top: 0; width: 11px; height: 11px;
  border-radius: 50%; background: var(--move);
  box-shadow: 0 0 6px rgba(0, 0, 0, .4);
  transition: transform .9s cubic-bezier(.3, .7, .3, 1), opacity .45s ease;
  will-change: transform, opacity;
}
.flowpulse.assignment { background: hsl(190, 55%, 62%); }
.flowpulse.merge { background: var(--merged); }
.flowring {
  position: absolute; left: 0; top: 0; width: 30px; height: 30px;
  border-radius: 50%; border: 2px solid var(--move);
  transition: transform .9s ease-out, opacity .9s ease-out;
  will-change: transform, opacity;
}
.tnode.flowed .halo { opacity: .85; stroke: var(--move); stroke-width: 2; }
.tnode.flowed-assignment .halo { stroke: hsl(190, 55%, 62%); }
.tnode.flowed-merge .halo { stroke: var(--merged); }
.prline { display: block; font-size: 13px; margin: 3px 0; }
.prline .ci-green { color: var(--move); }
.prline .ci-red { color: var(--blocked); }
.prline .ci-running { color: var(--wait); }
/* The stilling classes (GR #1494's split): noanim
   stills the decorative class — its CSS animations die
   blanket-wide, and its transitions with them — but the
   flow layer's elements keep their transitions under
   it, because the flow is content and stands live on a
   first load while the decoration stands stilled.
   noflow is the flow's own still: while it stands, the
   flow elements' transitions die too, and the scene is
   stilled whole, exactly the pre-#1494 working state. */
.noanim *, .noanim *::before, .noanim *::after { animation: none !important; }
.noanim *:not(.flowpulse):not(.flowring):not(.traveler), .noanim *::before, .noanim *::after { transition: none !important; }
.noflow .flowpulse, .noflow .flowring, .noflow .traveler { transition: none !important; }
/* The flyout card, lightened (#1242; the Author's finding
   of 2026-12-18: "The info cards are waaay too heavy."):
   the card takes the page's light card measures — the
   travelling line's card above is the form: its width,
   padding, 3px coloured edge, and shadow — in place of
   the slab's 320px and heavy shadow, and its type steps
   down with it, so the scene stays visible around the
   card. The head wraps: the name flexes and breaks inside
   the card and the state word wraps within it, never
   clipped at the card's edge. */
.npanel {
  position: fixed; z-index: 60; left: 8px; top: 8px;
  width: min(272px, calc(100vw - 16px));
  max-height: calc(100vh - 16px); overflow-y: auto;
  background: var(--card); border: 1px solid var(--line);
  border-left: 3px solid hsl(var(--dh, 0), var(--ds, 0%), var(--dl, 50%));
  border-radius: 8px; margin: 0; padding: 8px 10px;
  box-shadow: 0 4px 14px rgba(0, 0, 0, .35);
}
.npanel-head { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; }
.npanel-name { font-weight: 700; font-size: 15px; min-width: 0;
  overflow-wrap: break-word; }
.npanel-close { margin-left: auto; background: none; border: 0; color: var(--muted);
  font-size: 18px; cursor: pointer; padding: 0 2px; }
.npanel .counts { color: var(--muted); font-size: 12px; margin: 4px 0 0; }
.npanel .activity { font-size: 13px; margin: 4px 0 0; }
.npanel ul { list-style: none; margin: 6px 0 0; padding: 0; }
.npanel li { font-size: 13px; margin: 0 0 5px; }
.npanel .meta { display: block; font-size: 12px; color: var(--muted); margin-top: 2px; }
.fig { flex: 0 0 auto; width: 15px; height: 15px; background: hsl(var(--dh), var(--ds), var(--dl)); }
.fig.square { border-radius: 3px; }
.fig.circle { border-radius: 50%; }
.fig.diamond { transform: rotate(45deg) scale(.82); border-radius: 2px; }
.fig.ledger { width: 11px; height: 16px; border-radius: 2px; }
.fig.tri {
  width: 16px; height: 14px; background: hsl(var(--dh), var(--ds), var(--wl, var(--dl)));
  clip-path: polygon(50% 0, 100% 100%, 0 100%); border-radius: 0;
}
.fig.tri.hollow { position: relative; }
.fig.tri.hollow::after {
  content: ""; position: absolute; left: 4px; top: 4px;
  width: 8px; height: 7px; background: var(--card);
  clip-path: polygon(50% 0, 100% 100%, 0 100%);
}
.state { font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; margin-left: auto; white-space: nowrap; }
.state.move { color: var(--move); }
.state.wait { color: var(--wait); }
.state.blocked { color: var(--blocked); }
.state.idle { color: var(--idle); }
.chip {
  display: inline-block; font-size: 11px; border: 1px solid var(--line);
  border-radius: 999px; padding: 0 7px; margin-left: 6px; color: var(--muted);
}
.chip.live-open { color: var(--move); border-color: var(--move); }
.chip.live-closed { color: var(--blocked); border-color: var(--blocked); }
.chip.live-merged { color: var(--merged); border-color: var(--merged); }
.repo { font-size: 11px; font-weight: 700; letter-spacing: .04em;
  text-transform: uppercase; color: var(--muted); margin-right: 6px; }
.vline { display: block; font-size: 13px; font-style: italic; color: var(--ink); margin: 2px 0; }
.meta { font-size: 12px; color: var(--muted); }
.meta a { color: #7aa5e8; }
a { color: #7aa5e8; }
"""

SIGNALING_BODY = """\
<button type="button" id="legendbtn" class="legendbtn"
  aria-label="Legend" aria-expanded="false">?</button>
<div id="legendpop" class="legendpop" hidden>
<div class="legend" aria-label="Legend">
<span><span class="sw root"></span>Muse</span>
<span><span class="sw desk"></span>Desk</span>
<span><span class="sw wrkr"></span>Worker</span>
<span><span class="sw ro"></span>Read-only worker</span>
<span><span class="sw hldr"></span>Job holder</span>
<span><span class="sw jrnl"></span>Journal</span>
<p class="legendstory"><a href="story.html">How this page got its
shape — the signal chain&rsquo;s story</a></p>
<p class="legendstory"><a href="facepalm.html">The ultimate
facepalm — the joke that got counted</a></p>
</div>
</div>
<button type="button" id="statusbtn" class="statusbtn"
  aria-label="Feed status"><span class="statusdot"
  id="statusdot"></span></button>
<div id="statuspop" class="statuspop" hidden>
<p id="feedline" class="feedline">reading the journal&hellip;</p>
<div id="stale" class="stale" hidden></div>
</div>
<main class="sig-main depth-3" id="main">
<div id="tree" class="tree"><div id="treefit" class="treefit"></div>
<p id="empty" class="empty" hidden>No one&rsquo;s here! Connect your
agent(s) to begin!</p>
</div>
<div id="nodepanel" class="npanel" hidden></div>
</main>
<div class="stripdock">
<div id="monitorpanel" hidden>
<div class="panelpage" id="panel-agents" hidden>
<div class="monitorsrow" id="monitorsrow"></div>
<div class="panelscroll">
<div class="strip" id="figstrip" role="group"
  aria-label="Movement figures" hidden></div>
</div>
</div>
<div class="panelpage" id="panel-work" hidden>
<div class="panelscroll">
<div id="tilesslot"></div>
</div>
</div>
<div class="panelpage" id="panel-board" hidden>
<div class="monitorsrow" id="boardrow"></div>
<div class="panelscroll">
<div id="boardslot"></div>
</div>
</div>
<div class="panelpage" id="panel-triggers" hidden>
<div class="panelscroll">
<div id="triggerslot"></div>
</div>
</div>
</div>
<div id="settingspanel" hidden>
<label class="setrow"><span>Animations</span>
<input type="checkbox" id="animswitch" role="switch"></label>
<div class="setrow depthset"><span>Depth</span>
<div class="depthbar" role="group" aria-label="Depth">
<button type="button" data-depth="1"
  aria-label="Main Chat">Main Chat</button>
<button type="button" data-depth="2"
  aria-label="Main Chat plus desks">+ desks</button>
<button type="button" data-depth="3" class="on"
  aria-label="Main Chat plus desks plus workers">+ workers</button>
</div></div>
<label class="setrow"><span>Triggers</span>
<input type="checkbox" id="trigswitch" role="switch"></label>
<label class="setrow"><span>Lanes</span>
<input type="checkbox" id="laneswitch" role="switch" checked></label>
<label class="setrow"><span>GPU chain</span>
<input type="checkbox" id="gpuswitch" role="switch"></label>
<label class="setrow"><span>Job holders</span>
<input type="checkbox" id="holderswitch" role="switch"></label>
<div class="setrow navset"><span>Graph view</span>
<button type="button" id="resetview" class="navreset">Reset view</button></div>
</div>
<div class="monitorbar" id="monitorbar">
<div class="mwidgets" id="monitorwidgets" role="group"
  aria-label="Monitors"></div>
<button type="button" id="settingsbtn" class="setbtn"
  aria-label="Settings"><svg viewBox="0 0 24 24" width="20"
  height="20" aria-hidden="true"><path fill="currentColor"
  fill-rule="evenodd" d="M19.14 12.94c.04-.31.06-.63.06-.94
  0-.31-.02-.63-.06-.94l2.03-1.58a.49.49 0 0 0 .12-.61l-1.92
  -3.32a.488.488 0 0 0-.59-.22l-2.39.96c-.5-.38-1.03-.7-1.62
  -.94l-.36-2.54a.484.484 0 0 0-.48-.41h-3.84c-.24 0-.43.17
  -.47.41l-.36 2.54c-.59.24-1.13.57-1.62.94l-2.39-.96c-.22
  -.08-.47 0-.59.22L2.74 8.87c-.12.21-.08.47.12.61l2.03
  1.58c-.04.31-.06.63-.06.94s.02.63.06.94l-2.03 1.58a.49.49
  0 0 0-.12.61l1.92 3.32c.12.22.37.29.59.22l2.39-.96c.5.38
  1.03.7 1.62.94l.36 2.54c.05.24.24.41.48.41h3.84c.24 0
  .44-.17.47-.41l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39
  .96c.22.08.47 0 .59-.22l1.92-3.32c.12-.22.07-.47-.12-.61
  l-2.01-1.58zM12 15.6A3.6 3.6 0 1 1 12 8.4a3.6 3.6 0 0 1
  0 7.2z"></path></svg></button>
</div>
</div>
<!--D3-HIERARCHY-->
<script>
"use strict";
// The fold is the demo's stated form of the signal catalogue
// (plan §5) over the §3.6 envelope: the journal folds per item,
// per worker, per desk, and the page renders the fold — never the
// stream. Two panels stand outside the fold since GR #1732:
// the Work panel and the Board bind the read layer's prepared
// presentation state when the serve answers it (the prepared
// life, below) — no fold of this page's stands between that
// record and those panels. Type strings arrive in either spelling the house uses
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
  "proofless closure", "system unhealthy",
  "worker flag stopped"]);
const TERMINAL = new Set(["pr merged", "pr closed", "worker finished",
  "job finished", "job failed", "issue closed",
  "worker orphan finish"]);
// The orphan finish (GR #1419, GR #1697): the journal flags
// a finish that landed with no standing start under its key
// — the work it names is done, and the flag is the journal's
// word for its finish, so an item whose latest work event
// is the flag stands closed, never working. Before the flag
// stood in this set the fold classed it as movement by
// default, and its item stood open on the board forever.
// Comment-class events are traffic, not state (#951 D2): they
// move no item into hand, hold none there, and form no line.
// An item's standing state is stated by its latest
// work-state event — everything that is not a comment.
const COMMENTS = new Set(["comment created", "author commented",
  "principal commented"]);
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
  "worker flag stopped": "stopped on a flag",
  "worker flag cleared": "working",
  "proofless closure": "closed without proof",
  "system unhealthy": "system unhealthy",
  "pr merged": "merged", "pr closed": "closed",
  "worker finished": "finished", "job finished": "finished",
  "job failed": "failed", "issue closed": "closed",
  "worker orphan finish": "finished — no start stood",
  "claim released": "released"
};
const OWNER = "ViraXVespa";
// The board's data path is the live journal (the Author's
// correction, 2026-12-17): this page fetches the serving
// endpoint at view time — never an export. The endpoint URL is
// the §13 settlement's to name (the read contract stands on
// #952's face); these constants are the lines that change when
// the settlement lands. The feed route is the journal form's
// endpoint, read only by that form's lives; the state route
// (STATE_URL, at the data path below) is the domain life's.
// Empty means not named yet, and the page renders that state
// honestly rather than falling back to a lagging feed.
const JOURNAL_URL = "https://vincentv-laptop.tail34b98c.ts.net/feed";
const STALE_MS = 60 * 1000;
// The one quiet age (GR #1365's stale worker, GR #1470's
// inactive board and quiet trigger): two hours, stated once.
const QUIET_MS = 7200 * 1000;
const FIG_HOUR_MS = 60 * 60 * 1000;
const FIG_DAY_MS = 24 * FIG_HOUR_MS;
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

// Desk colours: the house's desks, named. Similar colours
// are separated around the wheel; a desk the table does not know
// takes a spare hue by hash, so a new desk appears coloured, not
// broken. Workers wear shades of their desk's colour.
const DESK_TABLE = [
  [/orchestrator|main/i, "Orchestrator", 45, 72, 46, "circle"],
  [/depthdriver|\\bhq\\b/i, "DepthDriver", 18, 82, 46, "square"],
  [/gameright/i, "GameRight", 152, 52, 40, "square"],
  [/whatdwellsbelow|wdb/i, "WhatDwellsBelow", 252, 45, 62, "square"],
  [/market/i, "Marketing", 332, 52, 52, "square"],
  [/critic/i, "The Critic", 210, 62, 48, "square"],
  [/street/i, "Man on the Street", 220, 10, 62, "square"],
  [/grok/i, "Grok", 184, 72, 36, "square"]
];
const SPARE_HUES = [96, 282, 24, 198, 348, 130];
function deskStyle(name) {
  for (let i = 0; i < DESK_TABLE.length; i++) {
    const row = DESK_TABLE[i];
    if (row[0].test(name)) {
      return { label: row[1], h: row[2], s: row[3], l: row[4],
        shape: row[5], ord: i };
    }
  }
  let hash = 0;
  for (const ch of name) hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
  return { label: name, h: SPARE_HUES[hash % SPARE_HUES.length],
    s: 45, l: 48, shape: "square", ord: DESK_TABLE.length };
}
const SHADE_STEPS = [58, 42, 68, 32, 50, 74];
// A convening's tone (GR #1350): the Orchestrator's own
// hues — a convening is a house-level place, convened by
// the house, not a desk and not a desk's colour. Its
// participants keep their own desks' colours beneath it,
// which is how the grouping reads as cross-desk.
const FORMATION_STYLE = { h: 45, s: 72, l: 46 };

// The GUIP phases (issue #1079, the Author's direction of
// 2026-12-17: "we should have them signal their GUIP state
// and we can give them different working animations"): the
// steps of the house's work loop, in the loop's own order —
// the order the distance bands read. A worker's phase is
// its own signal where its lifecycle states one (the
// envelope's `phase` field, docs/signal.md); where none
// stands stated, the board derives a coarse read from what
// the journal can see (workerPhase) and names the read as
// its own — the two kinds are never dressed as each other,
// and the derivation never names "understand": that step is
// the worker's alone to state.
const PHASES = ["gather", "understand", "implement", "prove"];
const PHASE_BAND = { gather: 0, understand: 1, implement: 2, prove: 3 };
const PHASE_WORDS = { gather: "Gather", understand: "Understand",
  implement: "Implement", prove: "Prove" };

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
// names — the same names the desks' own emissions and
// the queue's stamps carry in sub_contact. GitHub movement
// names a repo, not a desk; this table is the naming
// that resolves it (#951: the third movement kind).
const REPO_DESKS = {
  "DepthDriver": "DepthDriver",
  "GameRight": "GameRight",
  "WhatDwellsBelow": "WhatDwellsBelow"
};
// The desk names the record carried before the naming rule
// (#1367): the desks' names are their repos' names, and
// "HQ"/"hub" retire. The journal is append-only — historical
// events keep the stamps their sources wrote — so the fold
// reads a retired stamp as the standing name, and one desk
// never stands as two. "Orchestrator" is the same seam from
// the other side: the root's desk is Main Chat, and an
// emission keyed by the root's role name folds to it.
const DESK_ALIASES = {
  "DepthDriver HQ": "DepthDriver",
  "WDB hub": "WhatDwellsBelow",
  "WhatDwellsBelow hub": "WhatDwellsBelow",
  "Orchestrator": "Main Chat"
};
function deskName(name) {
  return DESK_ALIASES[name] || name;
}
// The house's desks (GR #1436): the desks with chats in
// the house, as the reader's census stands them — the
// host fold's HOUSE_DESKS, the same names in the same
// order. The population is declared, never derived: a
// desk stands because it exists, not because the window's
// activity happened to name it. A name the population
// does not carry stands as a desk only on a desk
// worker's standing (GR #1323's automatic presence);
// machinery and specimen names, carried by no lifecycle,
// key no desk at all. A new desk joins the house by
// joining this declaration.
const HOUSE_DESKS = [
  "Main Chat", "DepthDriver", "GameRight", "WhatDwellsBelow",
  "Marketing", "Cutter", "The Critic", "Man on the Street",
  "Isekai"
];
function shortRepo(repo) {
  const s = String(repo || "");
  return s.indexOf("/") >= 0 ? s.slice(s.lastIndexOf("/") + 1) : s;
}
function repoDesk(repo) {
  return REPO_DESKS[shortRepo(repo)] || null;
}
// The desk an event's movement belongs to, or null where
// nothing names one: the event's own sub_contact first,
// then the repo its refs or its repo field names. A worker's
// name is never a desk — a seat the movement cannot place
// stands unattributed, not promoted into a desk of its own.
function deskFor(e, ref) {
  if (e.sub_contact) return deskName(e.sub_contact);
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
    // A job's issue stands in its refs in the canonical
    // string form ("DepthDriver#2340") where the queue's
    // record names one: the repo and the number are the
    // record's own word, read as they stand — the job's
    // title remains its name and is never mined for one.
    // The item's key is the feeder entry where a movement
    // carries one (#1179): one entry is one work across
    // the queue's surfaces, and keying by job_id alone
    // stood the feeder's read and the poller's catch-up
    // of the same work as two items, two workers.
    const iss = (typeof r.issue === "string" &&
      r.issue.indexOf("#") > 0) ? r.issue.split("#")[0] : "";
    const inum = (typeof r.issue === "string" &&
      r.issue.indexOf("#") > 0)
      ? parseInt(r.issue.split("#")[1], 10) : null;
    return { kind: "job",
      key: "job:" + (r.feeder_entry || r.job_id), repo: iss,
      number: inum || null, url: "", title: r.job_title || "" };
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
// An item's kind named plainly (#1425): the label a
// numberless item with no title of its own carries —
// its kind in words, never a null reference.
const KIND_NAMES = { job: "Job", issue: "Issue", pr: "PR" };
function kindName(kind) {
  return KIND_NAMES[kind] || "Item";
}
// An item's standing label (#1425): the repo and number
// where the record carries a number — a numbered item's
// label is unchanged — and where it carries none, as a
// queue job by nature does not, the item's own title is
// its label, the form its in-hand line and its short
// form already take; a numberless item with no title
// names its kind plainly. No surface renders "#null".
function itemLabel(item) {
  if (item.number != null) {
    return item.repo.split("/").pop() + " #" + item.number;
  }
  return item.title || kindName(item.kind);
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

// Page state across the poll cycle: the last feed (the depth
// bar re-renders from it), the selected node, the animation
// setting, and the previous render's accounting — which nodes
// stood, which workers were open, which events were seen — so
// arrivals pop, finishes settle for one render, and movement
// pulses along the connector it crossed.
let lastFeed = null;
let depthLevel = 3;
// The layer switches (GR #1344, the defaults re-ruled
// by GR #1464): which of the scene's switchable classes
// stand. The Author's defaults (2026-12-19): every layer
// off by default except the lanes — triggers,
// the GPU chain and job holders all stand down in a
// fresh view, and a switch stands its class up. A switch
// changes the standing set, so the dealing re-forms
// around what remains. The desk tier carries no switch
// (GR #1818, the truth pass): a desk node stands as the
// tree's tier wherever the tree picture draws, and no
// layer state can re-home its workers to the root.
// Read-only workers carry no
// switch: they stand wherever worker forms stand, in
// the default view included — on by default, in GR
// #1455's distinct form when that build lands (until
// then the unmarked default #1455 itself states: a
// worker the data does not mark draws as a write
// worker).
let layerOn = { triggers: false, lanes: true,
  gpu: false, holders: false };
// The state answers' view scope (GR #1323, honored by
// GR #1344): the deployment's desk names this viewing
// narrows its drawing to, or null for the whole house.
// Read from every state answer; the record itself is
// served whole either way — the scope hides, it never
// gates presence.
let viewScope = null;
// Motion stands in two classes in the page's standing
// form, since the re-derivation of 2026-12-20 (GR #1494).
// The first derivation (§6.7, re-derived #1207) stood the
// animations-off state as the working state — every
// element stands and is checkable stilled, and the motion
// layer (the breathing, the pops, the travellers in
// flight) is the animated scene grown onto the same
// tracked movement, switched on from the settings
// surface — and it was derived when all of the page's
// motion was decoration. GR #1345 changed what motion
// is: the travellers are the flow layer, the page's
// diagnostic content — the page exists so its viewer can
// see every signal as it happens — and a default derived
// for decoration left the content opt-in, per session,
// behind the settings switch. The re-derived form is the
// split: the decorative class (animOn — the breathing,
// the work halos' pulse, the pops) keeps the stilled
// default §6.7 derived, so the scene's ground stands
// still and checkable and the one motion that means
// something stands out against it; the flow class
// (flowOn — the pulses and rings in flight, the
// travellers travelling) defaults ON, the content live
// on a first load. The settings switch is the scene's
// master: it initializes from the flow state, one act
// stills both classes whole, and checking it wakes both
// — the whole-motion state as a chosen state, not the
// default. The flow's stilled form (its marks standing
// at both ends, nothing travelling) is unchanged.
let animOn = false;
let flowOn = true;
// The monitor panel's state (§6.2): the stage (0 shut,
// 1 open, 2 the selected monitor expanded to fill the
// panel), the area the resting
// bar stands identified with (none until the panel has
// stood and collapsed), how many stages this viewing pushed onto the
// history stack (Back unwinds the stages, in order), and
// the series cache — the monitors' charts fold the feed's
// own window, recomputed only when the feed itself moves.
// The panel system (GR #1351): which panel stands in
// the dock's panel area (null while the strip stands
// alone), its stage (1 open, 2 expanded — the expanded
// stage belongs to the panels of monitors), the Agents
// panel's selected monitor and the Board panel's, the
// resting bar's identity (the widget the last panel
// collapsed into — for Agents, its selected monitor),
// and the history stages pushed for Back to unwind.
let panelKey = null;
let panelStage = 0;
let selectedMonitor = "desks";
let selectedBoard = "open";
let barIdentity = null;
let pushedStages = 0;
// The Workers monitor's class view (GR #1351): how its
// expanded groups stand — together, apart, or one class
// without the other.
let workerClassView = "together";
let seriesCache = null;
let viewerSamples = [];
let lastScrubEnd = 0;
// Livestream mode (#1082, the Author's ask: off by
// default, hers alone): a viewing state of this page
// alone. No control on this page sets it (#1449, her
// correction of 2026-12-19: "I specifically told you
// twice not to make that accessible through the page
// at all."): no button, no parameter, no switch, and
// no stored state — the storage key the settings
// switch's form read (#1400) is inert, and nothing in
// the page reads it; the `livestream` query parameter
// the #1168 cure set the mode by enables nothing, and
// a URL carrying it behaves exactly like a URL
// without it. The mode's activation is by her route
// alone, in whatever form she states when she states
// it; until a viewing stands under it, liveOn stands
// off and liveSince stands at zero, so the page
// carries no direction events in any viewing it
// serves. liveSince is the moment the mode last stood
// on in a viewing, and the page carries direction
// events live from that moment: direction recorded
// before it is never retro-shown. A facepalm (#1488)
// rides the same gate on the same terms — livestream
// rendering of the event, absent whole with the mode
// off, and never a trigger, a control, or a stored key.
// The mode is a viewing state, not a lock: it gates
// this page's carrying, never the journal's record.
let liveOn = false;
let liveSince = 0;
// The page's place against the journal (GR #1493, #1511).
// journalMark is the head the server has named; consumedSeq
// is the head this page has applied. A gap is a fault.
// reconnecting stays up until a current answer is applied,
// and the face says so — never live, never quiet.
let journalMark = 0;
let consumedSeq = 0;
let reconnecting = false;
let reconnectFlight = false;
let reconnectForServed = null;
let livenessLog = [];
let renderNow = 0;
let selectedId = null;
let prevNodeIds = null;
let prevOpenKeys = null;
let settleShown = new Set();
let seenEventIds = null;
let nodeById = new Map();
let lastItems = new Map();
let ciCache = new Map();
let treeBoxW = 0;
let treeBoxH = 0;
let slotMemory = new Map();

function fold(events) {
  const items = new Map();
  const desks = new Map();
  const workers = new Map();
  const gpuJobs = new Map();
  const gpuAlias = new Map();
  let gpuIdle = null;
  // The desks stand seeded from the declared population
  // (GR #1436): every desk of the house stands in the fold
  // from its construction, working or not. Another name
  // keys a desk tentatively as its workers fold, and the
  // finish below governs it: it stands only on a desk
  // worker's standing (GR #1323's automatic presence).
  for (const name of HOUSE_DESKS) {
    desks.set(name, { name, style: deskStyle(name), workers: [],
      last: null });
  }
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
        direct: [], last: null, shade: 0, lifecycles: new Map(),
        open: false, jobHolder: false, stale: false,
        staleSince: null, openItem: null, statedPhase: "",
        statedDoor: "", readonly: false,
        flagLoose: null, flagStop: null };
      workers.set(key, w);
      deskOf(deskName).workers.push(w);
    }
    return workers.get(key);
  }
  for (const e of events) {
    // The GPU channel's own movement (#951): the queue poller
    // carries tenant starts and finishes, the feeder's staged
    // entries, and the lane's idle reads. The fold keeps the
    // channel's current state — tenant, staged, rest — beside
    // the desks' fold, in the same current-state terms.
    const rawType = String(e.type || "").replace(/_/g, ".");
    if (rawType.indexOf("gpu.") === 0) {
      const gr = e.refs || {};
      if (normType(e.type) === "tenant idle") gpuIdle = e;
      if (gr.job_id) {
        // One feeder entry is one work across the queue's
        // surfaces (#1179): the feeder's own movement keys
        // the entry by its entry id, and the queue poller's
        // catch-up keys the same work by the running job's
        // own id — keyed by job_id alone, the work stood
        // twice (a tenant and its own staged twin). The
        // entry id is the work's key wherever a movement
        // carries it; an alias learned late moves a job
        // first keyed by its job id onto its entry.
        let jkey = gr.feeder_entry || gpuAlias.get(gr.job_id) ||
          gr.job_id;
        if (gr.feeder_entry) {
          gpuAlias.set(gr.job_id, gr.feeder_entry);
          if (gr.job_id !== jkey && gpuJobs.has(gr.job_id)) {
            const first = gpuJobs.get(gr.job_id);
            gpuJobs.delete(gr.job_id);
            if (!gpuJobs.has(jkey)) {
              gpuJobs.set(jkey, first);
            } else {
              // The entry's job already stands (the feeder's
              // own movement arrived first): the dropped
              // key's state folds into it, field by field,
              // so nothing the earlier key learned is lost.
              const keep = gpuJobs.get(jkey);
              for (const k of ["queuedAt", "startedAt",
                               "endedAt"]) {
                if (keep[k] === null) keep[k] = first[k];
              }
              if (first.status === "ended" ||
                  (first.status === "running" &&
                   keep.status === "queued")) {
                keep.status = first.status;
              }
            }
          }
        }
        if (!gpuJobs.has(jkey)) {
          gpuJobs.set(jkey, { id: jkey,
            title: gr.job_title || gr.job_id, cls: gr.job_class || "",
            issue: gr.issue || "", status: "queued",
            queuedAt: null, startedAt: null, endedAt: null,
            stagedNext: null, feederEntry: gr.feeder_entry || null });
        }
        const j = gpuJobs.get(jkey);
        const gn = normType(e.type);
        if (gr.job_title) j.title = gr.job_title;
        if (gr.job_class) j.cls = gr.job_class;
        if (gr.issue) j.issue = gr.issue;
        if (gr.feeder_entry) j.feederEntry = gr.feeder_entry;
        if (gr.staged_next) j.stagedNext = gr.staged_next;
        if (gn === "job queued" && j.status === "queued") {
          if (!j.queuedAt) j.queuedAt = tsMs(e.occurred_at);
          // A queued read whose own surface already stands
          // done is a completed job first seen whole (the
          // poller's catch-up form), not work staged behind
          // the tenant — it must not stand in the feeder.
          if (gr.queue_surface === "done") j.status = "finished";
        } else if (gn === "job started") {
          j.status = "running"; j.startedAt = tsMs(e.occurred_at);
        } else if (gn === "job finished" || gn === "job failed") {
          j.status = gn === "job finished" ? "finished" : "failed";
          j.endedAt = tsMs(e.occurred_at);
        }
      }
    }
    // A direction event (#1082) is the principal's word,
    // not movement of any item: it folds into no item's
    // state, no desk, and no worker. The moves carry it
    // under livestream mode, read from the events
    // themselves; the fold skips it whole.
    if (normType(e.type) === "principal directed") continue;
    // A facepalm event (#1377) is the principal's act in
    // the direction's sense: it folds into no item's state, no
    // desk, and no worker. The journal's past events stay
    // in the record (#1566 left the kind there). The page
    // carries the marker only as livestream rendering of
    // the event itself (#1488), never as a trigger. This
    // skip is the record's reading rule, not a standing
    // part of the chain.
    if (normType(e.type) === "principal facepalm") continue;
    const ref = itemRef(e);
    const desk = deskFor(e, ref);
    let item = null;
    if (ref) {
      if (!items.has(ref.key)) {
        items.set(ref.key, { key: ref.key, repo: ref.repo,
          number: ref.number, kind: ref.kind, url: ref.url || "",
          title: ref.title || "", latest: null, workLatest: null,
          prState: "",
          desk: null, worker: null, events: [],
          line: "", lineSource: "" });
      }
      item = items.get(ref.key);
      item.events.push(e);
      item.latest = e;
      if (ref.kind === "pr") {
        const pn = normType(e.type);
        if (pn === "pr opened" || pn === "pr updated") {
          item.prState = "in review";
        } else if (pn === "pr merged") item.prState = "merged";
        else if (pn === "pr closed") item.prState = "closed";
      }
      // The item's viewer line (#951): the newest movement that
      // carries one states it, with that movement's
      // provenance — an authored line from the worker's own
      // emission, or the derivation's extraction. Events arrive
      // in the order they happened, so a later lined movement
      // replaces an earlier one; a movement with no line
      // displaces nothing.
      if (e.line) {
        item.line = e.line;
        item.lineSource = e.line_source || "";
      }
      if (!COMMENTS.has(normType(e.type))) item.workLatest = e;
      if (!item.title) item.title = itemTitle(e);
      if (ref.repo && !item.repo) item.repo = ref.repo;
      if (ref.url && !item.url) item.url = ref.url;
      if (normType(e.type) === "claim released") {
        item.worker = null;
      } else if (e.worker) {
        item.worker = e.worker;
      }
      // A held item's desk follows its holder: an event that
      // carries a worker names the desk with it, and
      // workerless movement (a comment on the issue) names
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
      const n = normType(e.type);
      if (n === "worker flag stopped" || n === "worker flag cleared") {
        // The flag stop (GR #1693, the host fold's own): a
        // stop lands on the lifecycle it interrupted — the
        // one its item keys, with the matching's own
        // adoption of a standing ref-less lifecycle, or the
        // standing lifecycle with the latest movement. A
        // stop whose seat carries no standing lifecycle
        // stands loose on the worker — the start never
        // landed, which is the silence this state exists to
        // name. A clearance closes the worker's stop whole.
        let lk = ref ? ref.key : "";
        if (lk && w.lifecycles.has("")) {
          const looseLc = w.lifecycles.get("");
          if (looseLc.last === "worker started" &&
              !w.lifecycles.has(lk)) {
            w.lifecycles.set(lk, looseLc);
            w.lifecycles.delete("");
          }
        }
        if (n === "worker flag cleared") {
          for (const lc of w.lifecycles.values()) delete lc.flag;
          w.flagLoose = null;
        } else {
          const refs = e.refs || {};
          const flag = { species: String(refs.species || ""),
            act: String(refs.act_blocked || ""),
            tree: String(refs.tree || ""),
            at: e.occurred_at };
          let target = lk ? w.lifecycles.get(lk) : null;
          if (!target || target.last !== "worker started") {
            target = null;
            let targetAt = -1;
            for (const lc of w.lifecycles.values()) {
              if (lc.last === "worker started" && lc.at >= targetAt) {
                target = lc; targetAt = lc.at;
              }
            }
          }
          if (target) target.flag = flag;
          else w.flagLoose = flag;
        }
      }
      if (n === "worker started" || n === "worker finished") {
        // A lifecycle movement ends a loose stop (GR
        // #1693): a start is the resumption it proves, a
        // finish the end it closes — and the rebuild below
        // carries no flag forward, so a stop carried on the
        // lifecycle itself ends the same way.
        w.flagLoose = null;
        // The lifecycle matching (#1222): the journal carries
        // two forms of a worker's start and finish — the
        // reader-observed form and the desk-emitted form —
        // and they do not always carry the same item ref: a
        // started with no ref keyed its lifecycle under ""
        // while its finished, carrying the ref, keyed under
        // the item, and the two never met, so the worker
        // stood open forever. The matching is therefore the
        // worker's, in time order: an event carrying an item
        // adopts a standing ref-less lifecycle (its start
        // carries over); a finished carrying no item closes
        // the worker's standing lifecycle; a finished whose
        // item stands closed while a ref-less lifecycle
        // stands open closes that one.
        let lk = ref ? ref.key : "";
        const at = tsMs(e.occurred_at);
        if (lk && w.lifecycles.has("")) {
          const loose = w.lifecycles.get("");
          if (loose.last === "worker started" &&
              !w.lifecycles.has(lk)) {
            w.lifecycles.set(lk, loose);
            w.lifecycles.delete("");
          } else if (loose.last === "worker started" &&
              n === "worker finished" &&
              w.lifecycles.get(lk).last !== "worker started") {
            // The named item's lifecycle already closed; the
            // standing ref-less one is the finish's subject.
            lk = "";
          }
        }
        if (!lk && n === "worker finished") {
          let standingKey = null, standingAt = -1;
          for (const [k, lc] of w.lifecycles) {
            if (lc.last === "worker started" && lc.at >= standingAt) {
              standingKey = k; standingAt = lc.at;
            }
          }
          if (standingKey !== null) lk = standingKey;
        }
        const prev = w.lifecycles.get(lk);
        if (!prev || at >= prev.at) {
          // A lifecycle movement may state the worker's GUIP
          // phase (#1079): the newest statement on the
          // lifecycle stands; a movement that states none
          // displaces nothing — silence is not a phase.
          // A movement may likewise state the worker's door
          // (#1157): the dispatch batch its desk dispatched
          // it in, under the same rule — the newest statement
          // on the lifecycle stands, and silence is not a
          // door. The envelope refuses a name outside the
          // door grammar at every entry, so the fold carries
          // what stands, as it does the phase.
          // The lifecycle's start is its EARLIEST standing
          // started (#1222): the two forms of one start land
          // minutes apart, and a later duplicate is a segment
          // marker, not a restart — the at-work clock runs
          // from the first start, and the segment's own start
          // stands beside it for the card to name (§6.8's
          // continuation form). A started after a finish is
          // a new lifecycle: its start is its own.
          let startedAt = prev ? prev.startedAt : null;
          let segmentAt = prev ? (prev.segmentAt || null) : null;
          if (n === "worker started") {
            if (!prev || prev.last === "worker finished") {
              startedAt = at; segmentAt = at;
            } else {
              startedAt = (startedAt !== null && startedAt < at)
                ? startedAt : at;
              segmentAt = at;
            }
          }
          // The lifecycle likewise carries the worker's
          // read-only standing (GR #1455, the marking GR
          // #1453 put on the started event's refs): a
          // started that states it sets it; a duplicate
          // started on the same lifecycle stating nothing
          // keeps the standing already carried; a fresh
          // lifecycle states its own, and its silence is a
          // write worker.
          w.lifecycles.set(lk, { last: n, at,
            startedAt, segmentAt,
            closedBy: n === "worker finished" ? e : null,
            phase: PHASES.indexOf(e.phase) >= 0 ? e.phase
              : (prev ? prev.phase : ""),
            door: e.door ? String(e.door)
              : (prev ? prev.door : ""),
            readonly: n === "worker started"
              ? ((e.refs && e.refs.readonly)
                ? true
                : (prev && prev.last === "worker started"
                  ? !!prev.readonly : false))
              : (prev ? !!prev.readonly : false) });
          // The mis-keyed finish (GR #1697): a finish whose
          // item names no standing lifecycle of its worker —
          // its start stands under another item (the canary
          // diag-page-1040: started on GameRight#1656, the
          // finish emitted against GameRight#1690 and flagged
          // worker.orphan_finish, form mis-keyed, in the
          // act). The standing projection closes the worker
          // whole on any finish — its rows key by desk and
          // name, never by item — so the fold closes the
          // same way: the finish closes every other standing
          // lifecycle of its worker that its movement
          // precedes, job lifecycles apart (a job's finish
          // closes its job alone), and each lifecycle it
          // closes names this finish as its closing
          // movement, so the item it opened can state it.
          if (n === "worker finished" &&
              lk.indexOf("job:") !== 0) {
            for (const [k, lc] of w.lifecycles) {
              if (k === lk || k.indexOf("job:") === 0) continue;
              if (lc.last === "worker started" && lc.at <= at) {
                w.lifecycles.set(k, { ...lc,
                  last: "worker finished", at,
                  closedBy: e });
              }
            }
          }
        }
      }
    }
  }
  for (const item of items.values()) {
    if (item.worker && item.desk) {
      const w = workerOf(item.desk, item.worker);
      // An item its worker's start left standing (GR
      // #1697): the item's latest work movement is a start
      // whose lifecycle the worker's finish has since
      // closed — under whatever item the finish named.
      // The item states the finish, not the start: the
      // work is done, and the board's word for the item is
      // the finish's (the canary's item, GameRight#1656,
      // read "working" hours after its worker finished on
      // exactly this gap).
      if (item.workLatest &&
          normType(item.workLatest.type) === "worker started" &&
          item.workLatest.worker === item.worker) {
        const lc = w.lifecycles.get(item.key);
        if (lc && lc.last === "worker finished" && lc.closedBy) {
          item.workLatest = lc.closedBy;
        }
      }
      w.items.push(item);
      if (!w.last || item.latest.occurred_at > w.last) {
        w.last = item.latest.occurred_at;
      }
    }
  }
  // The open set (#951, as corrected): a worker is on the page
  // only while its work is in hand — a desk-emitted started
  // lifecycle its finished has not matched (same worker, same
  // item), or a queue job still open. A finished worker is not
  // counted, listed, or drawn: it dissolved into the work it
  // did, which the items carry.
  // The standing is kept in two kinds (GR #1365, the host
  // fold's own split): a desk worker's — a lifecycle the
  // desk's own movement opened — and a job holder's, whose
  // standing comes only from queue jobs (the queue's job
  // events carry the job's submitter as their worker:
  // machinery identities, not desk seats). The monitors'
  // worker count is the desk workers alone.
  for (const w of workers.values()) {
    let openItem = null, openAt = -1, phaseAt = -1, doorAt = -1,
      roAt = -1;
    let deskOpen = false, jobOpen = false;
    w.flagStop = null;
    for (const [lk, lc] of w.lifecycles) {
      if (lc.last !== "worker started") continue;
      w.open = true;
      const held = items.get(lk) || null;
      if (!lk || !held || held.kind !== "job") deskOpen = true;
      else jobOpen = true;
      // The worker's stated phase (#1079): the newest phase
      // statement standing on an open lifecycle. A phase on a
      // closed lifecycle is history, not a standing signal.
      if (lc.phase && lc.at >= phaseAt) {
        phaseAt = lc.at;
        w.statedPhase = lc.phase;
      }
      // The worker's standing door (#1162), in the phase's
      // own form: the newest door statement standing on an
      // open lifecycle. A door on a closed lifecycle is
      // history, and a worker standing in more than one
      // batch at once stands under the batch its newest
      // open lifecycle names — the newest-statement rule
      // the phase read uses (docs/signal.md).
      if (lc.door && lc.at >= doorAt) {
        doorAt = lc.at;
        w.statedDoor = lc.door;
      }
      // The worker's read-only standing (GR #1455), in
      // the phase's own form: the newest open lifecycle's
      // standing stands.
      if (lc.at >= roAt) {
        roAt = lc.at;
        w.readonly = !!lc.readonly;
      }
      // The flag stop (GR #1693), in the phase's own form:
      // the newest stop standing on an open lifecycle is
      // the worker's standing stop. A stop on a closed
      // lifecycle is history, as a phase there is.
      if (lc.flag && (!w.flagStop ||
          tsMs(lc.flag.at) >= tsMs(w.flagStop.at))) {
        w.flagStop = lc.flag;
      }
      const it = items.get(lk) || null;
      if (it && tsMs(it.latest.occurred_at) >= openAt) {
        openAt = tsMs(it.latest.occurred_at); openItem = it;
      } else if (!openItem) {
        openItem = it;
      }
    }
    for (const item of w.items) {
      if (item.kind === "job" &&
          typeClass(item.latest.type) !== "terminal") {
        w.open = true;
        jobOpen = true;
        if (tsMs(item.latest.occurred_at) >= openAt) {
          openAt = tsMs(item.latest.occurred_at); openItem = item;
        }
      }
    }
    // The loose stop (GR #1693): a stop whose seat's start
    // never landed stands on the worker itself, open or
    // not — not working, not vanished.
    if (!w.flagStop) w.flagStop = w.flagLoose;
    w.openItem = openItem;
    w.jobHolder = w.open && jobOpen && !deskOpen;
  }
  // The stale aging (GR #1365, the host fold's own): an open
  // desk worker whose last movement stands more than the
  // stale age (7200 seconds — the one named value in every
  // form) behind the folded set's head moment no longer
  // counts as running; it stands aged in the graph, dimmed
  // and dashed, and the monitors' count passes it by. A
  // movement landing on it un-ages it in the next fold.
  let headMs = 0;
  for (const e of events) {
    const at = tsMs(e.occurred_at);
    if (at > headMs) headMs = at;
  }
  for (const w of workers.values()) {
    // A stopped worker never ages stale (GR #1693): its
    // silence is the named state on its record, not an
    // absence — the stop explains it.
    if (w.open && !w.jobHolder && !w.flagStop && w.last &&
        headMs - tsMs(w.last) > QUIET_MS) {
      w.stale = true;
      w.staleSince = w.last;
    }
  }
  // The population's complement (GR #1436): a name
  // outside the declared population stands as a desk
  // only on a desk worker's standing — a worker carrying
  // a lifecycle (GR #1323's automatic presence). A name
  // carried by no worker, or only by job holders —
  // machinery, whose standing is the chain's, and
  // specimens — keys no desk: it leaves the desk set
  // here, before the shades are dealt.
  for (const name of [...desks.keys()]) {
    if (HOUSE_DESKS.includes(name)) continue;
    const d = desks.get(name);
    if (!d.workers.some(w => w.lifecycles.size)) {
      desks.delete(name);
    }
  }
  for (const d of desks.values()) {
    d.workers.forEach((w, i) => { w.shade = SHADE_STEPS[i % SHADE_STEPS.length]; });
    for (const w of d.workers) {
      if (w.last && (!d.last || w.last > d.last)) d.last = w.last;
    }
  }
  // The channel's standing read (#951): the tenant is the job
  // whose start no finish has matched; behind it stand the
  // feeder's staged jobs — queued and not yet started, plus
  // the tenant's own staged-next where the journal names one
  // and it resolves to a job the journal carries. A tenant is
  // productive only when its own record declares the class —
  // anything else on the channel is background, and never
  // reads as the channel productively used. No tenant and
  // staged work standing is the held state — the journal
  // cannot say whether the feeder holds it on a live wait
  // (a rest) or it waits unfed (the defect the standing GPU
  // rule names), and the graph does not choose; no tenant
  // and nothing staged is a rest.
  let gpuTenant = null;
  for (const j of gpuJobs.values()) {
    if (j.status === "running" &&
        (!gpuTenant || (j.startedAt || 0) > (gpuTenant.startedAt || 0))) {
      gpuTenant = j;
    }
  }
  const gpuStaged = [];
  for (const j of gpuJobs.values()) {
    if (j.status === "queued") gpuStaged.push(j);
  }
  if (gpuTenant && gpuTenant.stagedNext) {
    for (const j of gpuJobs.values()) {
      if ((j.id === gpuTenant.stagedNext ||
           j.feederEntry === gpuTenant.stagedNext) &&
          j.status !== "running" && !gpuStaged.includes(j)) {
        gpuStaged.push(j);
      }
    }
  }
  gpuStaged.sort((a, b) => (a.queuedAt || 0) - (b.queuedAt || 0));
  const gpu = { jobs: gpuJobs, tenant: gpuTenant, staged: gpuStaged,
    idle: gpuIdle,
    rest: !gpuTenant && gpuStaged.length === 0,
    held: !gpuTenant && gpuStaged.length > 0 };
  return { items, desks, workers, gpu };
}

// A GPU job's class in plain words (#951): productive only on
// its record's own declaration; everything else the channel
// carries — the resident watcher's smoke work above all — is
// background.
function gpuClassWord(j) {
  return j && j.cls === "productive" ? "productive" : "background";
}

// The PRs a worker carries (#951, the Author's direction of
// 2026-12-17 18:07 CST): the pull requests the journal's own
// GitHub movement associates with the worker's work in hand —
// a PR the fold already ties to the worker, a PR that IS the
// work in hand, or a PR whose own opening movement names the
// worker's issue (the house's PR titles name the issue they
// serve: "(#951)", "(issue #946, ...)"). No other association
// is claimed: a PR the journal cannot tie to the work does not
// stand on the worker.
function workerPrs(w, items) {
  const cur = workerCurrent(w);
  const out = [];
  for (const item of items.values()) {
    if (item.kind !== "pr") continue;
    let tied = item.worker && item.worker === w.name;
    if (!tied && cur && item.key === cur.key) tied = true;
    if (!tied && cur && cur.kind !== "job" && item.repo === cur.repo &&
        cur.number != null) {
      const names = new RegExp("(?:#|issue )" + cur.number + "(\\\\D|$)");
      if (names.test(item.title || "")) tied = true;
    }
    if (tied) out.push(item);
  }
  out.sort((a, b) => tsMs(b.latest.occurred_at) -
    tsMs(a.latest.occurred_at));
  return out.slice(0, 3);
}

// A standing worker's phase, and which kind of read it is
// (#1079; the stated form stands in docs/signal.md):
// - stated: the worker's own phase statement on its open
//   lifecycle — the signal the Author directed, carried
//   verbatim, never second-guessed by the board;
// - derived: the board's coarse read of a worker that
//   stated none, from what the journal can see — a PR
//   standing in review for the work reads prove; the
//   worker's own movement past its start reads implement;
//   a worker that has only started reads gather. The
//   movement's evidence is the worker's own direct record
//   (its activity and screen movements stand in the
//   journal under its own name), never the current item's
//   event list: a worker's movements carry tool and screen
//   refs, not its item's ref, so an item-scoped read sees
//   none of them and every worker without a standing PR
//   read gather forever (the #1178 finding).
// The derivation never names understand — that step is the
// worker's alone to state, and a read that claimed it would
// be the house claiming a step it cannot see. A worker that
// is not standing (its work settled) carries no phase: the
// read returns null and the column places it by the middle
// band for its one settle render, a placement, not a claim.
function workerPhase(w, items) {
  if (w.statedPhase) return { phase: w.statedPhase, source: "stated" };
  if (!w.open) return null;
  for (const pr of workerPrs(w, items)) {
    if (pr.prState !== "merged" && pr.prState !== "closed") {
      return { phase: "prove", source: "derived" };
    }
  }
  const start = workerStart(w);
  if (start !== null) {
    // In the state life (#1260) the worker's direct list
    // stands on the host; its fold carries this scan's
    // result as a field, and the read is the same.
    const past = typeof w.directPastStart === "boolean"
      ? w.directPastStart
      : w.direct.some(e => tsMs(e.occurred_at) > start &&
          normType(e.type) !== "worker started");
    if (past) return { phase: "implement", source: "derived" };
  }
  return { phase: "gather", source: "derived" };
}

// A standing worker's door (#1162): the dispatch batch its
// desk stated on its open lifecycle, carried verbatim —
// the dispatcher's own statement, never derived and never
// inferred: a worker whose desk named no batch carries
// none, and stands ungrouped in its desk's column. A
// worker that is not standing (its work settled) carries
// no door either: the read returns "" and the column
// stands it ungrouped for its one settle render — a
// placement, not a claim, as with the phase's middle band.
function workerDoor(w) {
  return w.open ? (w.statedDoor || "") : "";
}

// An item's standing state: its latest work-state event's
// type and class — never a comment's (#951 D2).
function stateType(item) {
  return item && item.workLatest ? item.workLatest.type : null;
}
function stateClass(item) {
  const s = stateType(item);
  return s ? typeClass(s) : null;
}
function shortTitle(s) {
  const v = String(s || "");
  return v.length > 64 ? v.slice(0, 63) + "…" : v;
}

// A worker's current item is the one its open lifecycle
// names — the item of its unmatched started, or its open
// queue job. Nothing else attaches: traffic on an item's refs
// is not the worker's movement (#951 D1, the board-notification
// revival).
function workerCurrent(w) {
  if (!w.open) return null;
  return w.openItem || null;
}
function workerState(w) {
  if (!w.open) return { cls: "idle", word: "finished", item: null };
  const cur = workerCurrent(w);
  // A queue worker's state is its job's own lifecycle; a
  // desk-emitted worker's state is "working" while its started
  // stands unmatched. An item's later traffic — comments above
  // all — states neither (#951 D1).
  if (cur && cur.kind === "job") {
    const cls = stateClass(cur) || "move";
    return { cls: cls === "terminal" ? "move" : cls,
      word: stateWord(stateType(cur)), item: cur };
  }
  return { cls: "move", word: "working", item: cur };
}
// When the worker's current work began, from its own lifecycle
// alone: the earliest standing started's moment (§6.8's task
// total — a duplicate started in the journal's second form
// never restarts it, #1222), or its open job's start. Anything
// else is "elapsed unknown", never a number borrowed from the
// item's traffic.
function workerStart(w) {
  let start = null;
  for (const lc of w.lifecycles.values()) {
    if (lc.last === "worker started" && lc.startedAt &&
        (start === null || lc.startedAt < start)) {
      start = lc.startedAt;
    }
  }
  if (start !== null) return start;
  const cur = workerCurrent(w);
  if (cur && cur.kind === "job") {
    // The state life carries the scan's result as the item's
    // jobStartedAt (#1260): the earliest job-started moment
    // the host's fold read on the item, or null where none
    // stands — the scan below is the legacy read of it.
    if (cur.jobStartedAt !== undefined) return cur.jobStartedAt;
    let start = null;
    for (const e of cur.events) {
      if (normType(e.type) === "job started") {
        const at = tsMs(e.occurred_at);
        if (!start || at < start) start = at;
      }
    }
    return start;
  }
  return null;
}
// The current segment's start, where one stands apart from
// the task's start (§6.8: a continuation shows both): the
// newest segment marker on a standing lifecycle, returned
// only where it is later than the total's start — a single
// start is one segment and names none.
function workerSegment(w) {
  const start = workerStart(w);
  let segment = null;
  for (const lc of w.lifecycles.values()) {
    if (lc.last === "worker started" && lc.segmentAt &&
        (segment === null || lc.segmentAt > segment)) {
      segment = lc.segmentAt;
    }
  }
  return (segment !== null && start !== null && segment > start)
    ? segment : null;
}

// The issue reference a worker's own record carries (#951):
// the item its open lifecycle names, else the newest
// reference its own movements carry — a desk-emitted lifecycle
// names its issue in refs, and that is the record's own word
// for the work. Nothing is mined from summaries to make one,
// and a queue job's title is its name already, not a
// reference — a job item carries a number only where its
// own refs state the issue outright (#1179), and that
// statement is the record's word in the same way. The form
// is the page's own for an item: the repo and the number.
function workerRef(w) {
  const cur = workerCurrent(w);
  if (cur && cur.repo && cur.number != null) {
    return cur.repo + " #" + cur.number;
  }
  // The state life carries the scan's result as a field
  // (#1260): the newest reference the worker's own movements
  // carry, read by the host's fold in this scan's own order.
  if (typeof w.scanRef === "string") return w.scanRef;
  for (let i = w.direct.length - 1; i >= 0; i--) {
    const r = itemRef(w.direct[i]);
    if (r && r.kind !== "job" && r.repo && r.number != null) {
      return r.repo + " #" + r.number;
    }
  }
  return "";
}

// A worker's standing tag (#951, the Author's direction of
// 2026-12-17): the issue number its own record carries, in
// the little "#NNNN" form — the number only, no repo prefix,
// because the desk's colour already carries which repo. A
// worker whose record carries no reference returns "" here
// and its tag stands empty — the gap shown as a gap, never
// a label or a title fragment standing in the tag's place
// (the Author, #1179: labels are "just being #NNNN
// labels"); its label and title stand in its flyout and
// its working line, where prose belongs. The tag never
// invents a number the record does not carry.
function workerTag(w) {
  const m = /#(\\d+)$/.exec(workerRef(w) || "");
  return m ? "#" + m[1] : "";
}

// A GPU job's standing tag (#1241; the Author's finding of
// 2026-12-18: "GPU queue doesn't have issie labels like
// the rest."): the issue number the job's own record
// carries, in the workers' form — the queue record states
// its issue as a declared field ("DepthDriver#2340"), the
// queue adapter emits it in the event's refs, and the fold
// keeps it on the job. The number only, no repo prefix:
// the lane's own hue carries which repo, as a desk's
// colour carries its workers'. A job whose record states
// no issue returns "" here and its tag stands empty — the
// gap shown as a gap, never a number taken from the job's
// title, which is its name, not a reference (#1179) — and
// its flyout states the case in words (gpuPanelBody).
function gpuTag(j) {
  const m = /#(\\d+)$/.exec((j && j.issue) || "");
  return m ? "#" + m[1] : "";
}

// Whether one text restates another (#1242): the same
// text, or one standing inside the other, whitespace
// aside. The flyout's "Now:" line reads against the
// worker's line by this measure — a restatement is shown
// once, a difference stands in full.
function restatesLine(a, b) {
  const x = String(a || "").trim(), y = String(b || "").trim();
  return !!x && !!y && (x === y || x.includes(y) || y.includes(x));
}

// Where the line opens with the label the card already
// shows, the card shows the label and only the remainder
// (GR #1271). The record's words stay whole; only the
// joint display drops the overlap. An empty remainder
// means the line said nothing further, so the caller
// omits it and the label stands once. A line that does
// not open with the label is returned unchanged.
function linePastLabel(label, line) {
  const shown = String(label || "").trim();
  const raw = String(line || "");
  const full = raw.trim();
  if (!shown || !full.startsWith(shown)) return raw;
  return full.slice(shown.length).replace(/^[\\s:—–-]+/, "");
}

// A worker's face, stated in human terms (#951): the
// desk, the work label, the viewer line, and the current
// activity. The name is the worker's own label where its
// started movement carries one; else the title of the work in
// its hands; else the plain word "Worker". The raw session
// identifier never stands as a name — it is for joins in the
// feed, not for a viewer's eye. The line is the worker's own
// newest, else its work's; the activity is the newest the
// journal carries for it, in its own words. The reference is
// the record's own issue reference (workerRef), which the
// tree — not the face — falls back to when no label stands.
//
// The screen text is the activity poller's supply (#1169):
// the app screen's newest action title for the worker, with
// its thread's status title — the runtime's generated
// presentation of the work, not the worker's authored line
// and not the journal's own activity. It ages out
// as stated: it stands while its event is within
// SCREEN_FRESH_MS of the page's render clock — three poll
// cycles at the poller's stated five-minute cadence —
// and past that it no longer stands as current; the face
// falls back to the supplies above.
const SCREEN_FRESH_MS = 15 * 60 * 1000;
// The dispatch template's slot line, standing alone (#1222):
// a brief that opens with the template's scaffolding — the
// "TASK (under 120 chars)" slot — yields that text as its
// label in the reader's derivation, and the scaffolding then
// heads the worker's card while the actual task stands below
// as the line. A scaffolding-shaped label is not a name: the
// face refuses it and falls to the work's title and the line,
// which also cures the labels the standing journal already
// carries, since the journal is append-only. The reader's
// derivation skips the slot at its source in the same act.
const SCAFFOLD_LABEL = /^TASK\\s*\\([^)]*\\)\\s*:?\\s*$/i;
function isScaffoldLabel(s) {
  return SCAFFOLD_LABEL.test(String(s || "").trim());
}
// Internal turn-states (#1222): the runtime records a turn
// that ended with no act under its own name — nothing_to_do
// in the journal's evidence (288 in the current window) —
// and that name is the machinery's vocabulary for an absence,
// never a worker's current act. The face skips a turn-state
// for the worker's newest real act; the tool names that ARE
// acts (a spawn, an edit, a command) stand, because they
// describe something the worker did.
const TURN_STATES = new Set(["nothing_to_do"]);
function workerFace(w) {
  let label = "", line = "", activity = "";
  let screen = "", screenStatus = "", screenAt = 0;
  let lastMove = null, lastMoveMs = 0;
  if (w.face) {
    // The state life (#1260): the worker's direct list
    // stands on the host, and its fold carries the face's
    // direct-derived fields — the same reads this loop
    // makes, stated once where the list stands. The face's
    // item-dependent half (the name, the line's fallback)
    // runs below over the standing records, unchanged.
    label = w.face.label || "";
    line = w.face.line || "";
    activity = w.face.activity || "";
    screen = w.face.screen || "";
    screenStatus = w.face.screenStatus || "";
    screenAt = w.face.screenAt || 0;
    lastMove = w.face.lastMove;
  } else {
    for (const e of w.direct) {
      if (e.label && !isScaffoldLabel(e.label)) label = e.label;
      if (e.line) line = e.line;
      if (tsMs(e.occurred_at) > lastMoveMs) {
        lastMoveMs = tsMs(e.occurred_at);
        lastMove = e.occurred_at;
      }
      if (normType(e.type) === "worker activity" &&
          !TURN_STATES.has(String(e.summary || "").trim())) {
        activity = e.summary || "";
      }
      if (normType(e.type) === "worker screen") {
        screen = e.summary || "";
        screenStatus = (e.refs && e.refs.screen_status) || "";
        screenAt = tsMs(e.occurred_at);
      }
    }
  }
  if (!screen || Date.now() - screenAt > SCREEN_FRESH_MS) {
    screen = ""; screenStatus = "";
  }
  let item = workerCurrent(w);
  if (!item && w.items.length) {
    item = w.items.slice().sort((a, b) =>
      tsMs(b.latest.occurred_at) - tsMs(a.latest.occurred_at))[0];
  }
  if (!line && item && item.line) line = item.line;
  const name = label ||
    (item && item.title ? shortTitle(item.title) : "") || "Worker";
  return { name, label, line, activity, screen, screenStatus,
    item, ref: workerRef(w), lastMove };
}

function widget(label, value, hue, action) {
  const m = el(action ? "button" : "div", "widget");
  if (action) {
    m.type = "button";
    m.addEventListener("click", action);
  }
  if (hue) m.style.setProperty("--wc", hue);
  m.appendChild(el("b", null, String(value)));
  m.appendChild(el("span", null, label));
  return m;
}

// The movement figures (#1081): rates the journal states
// from its own events — the counted kinds stand stated
// here (an issue opened, a PR opened, a PR merged — a
// landing — a worker started, a worker finished), and
// nothing but the journal's events feeds them: a figure the
// journal cannot state from its own record is not shown.
// The window is stated, never silently chosen: the
// figures read the last hour; when the hour holds no
// counted movement at all, the row reads the last day
// together — the feed's own tail — so the row always speaks
// of one window, and every figure's label names its window.
// A rate over the day is the day's count divided by its
// hours, stated to one decimal where it is not whole. An
// empty journal states no figures: the feedline already
// says the journal is empty, and a row of zeroes would read
// a stillness into silence. The row stands in the tiles'
// subpanel (the Author's corrected #1165), not on the
// standing page.
const FIG_KINDS = [
  { types: ["issue opened"], label: "Issues per hour", hue: "#e0a52e" },
  { types: ["pr opened"], label: "PRs per hour", hue: "#4aa3e0" },
  { types: ["pr merged"], label: "Landings per hour", hue: "#8f7ff5" },
  { types: ["worker started"], label: "Started per hour", hue: "#43b581" },
  { types: ["worker finished"], label: "Finished per hour", hue: "#e88bb0" }
];
function figRate(count, hours) {
  if (hours === 1) return String(count);
  const r = count / hours;
  if (Number.isInteger(r)) return String(r);
  const s = r.toFixed(1);
  return s.endsWith(".0") ? s.slice(0, -2) : s;
}
// The figures in the state life (#1260): the host's fold
// counted the kinds over the window (its figures record —
// the hour's and the day's counts, in FIG_KINDS' order);
// the window choice and the rate are the page's own words,
// run exactly as movementFigures runs them. An empty
// window states no figures, as an empty feed states none.
function stateFigures(fig, windowEvents) {
  if (!windowEvents || !fig) return [];
  // The counts are matched to the kinds by the kinds' own
  // type lists, which the record carries beside them — an
  // order change in either fold cannot silently reassign
  // a count to the wrong figure.
  const counted = FIG_KINDS.map((k, i) => {
    let hour = fig.hour[i] || 0, day = fig.day[i] || 0;
    if (Array.isArray(fig.types)) {
      hour = 0; day = 0;
      fig.types.forEach((types, j) => {
        if (types.join(" ") === k.types.join(" ")) {
          hour = fig.hour[j] || 0;
          day = fig.day[j] || 0;
        }
      });
    }
    return { kind: k, hour, day };
  });
  const hourTotal = counted.reduce((s, c) => s + c.hour, 0);
  const day = hourTotal === 0;
  return counted.map(c => ({
    label: c.kind.label + (day ? " · last day" : " · last hour"),
    value: figRate(day ? c.day : c.hour, day ? 24 : 1),
    hue: c.kind.hue
  }));
}
function movementFigures(events, now) {
  if (!events.length) return [];
  const counted = FIG_KINDS.map(k => ({ kind: k, hour: 0, day: 0 }));
  for (const e of events) {
    const n = normType(e.type);
    const age = now - tsMs(e.occurred_at);
    for (const c of counted) {
      if (c.kind.types.indexOf(n) < 0) continue;
      if (age <= FIG_HOUR_MS) c.hour += 1;
      if (age <= FIG_DAY_MS) c.day += 1;
    }
  }
  const hourTotal = counted.reduce((s, c) => s + c.hour, 0);
  const day = hourTotal === 0;
  return counted.map(c => ({
    label: c.kind.label + (day ? " · last day" : " · last hour"),
    value: figRate(day ? c.day : c.hour, day ? 24 : 1),
    hue: c.kind.hue
  }));
}
function setDepth(n, scroll) {
  document.querySelectorAll(".depthbar button").forEach(b =>
    b.classList.toggle("on", parseInt(b.dataset.depth, 10) === n));
  depthLevel = n;
  const main = document.getElementById("main");
  main.classList.remove("depth-1", "depth-2", "depth-3");
  main.classList.add("depth-" + n);
  if (lastFeed) render(lastFeed);
  if (scroll) {
    document.getElementById("tree").scrollIntoView({ block: "nearest" });
  }
}

// ------------------------------------------------------------------
// The monitors (§6.2, the re-derived form, #1207, as
// corrected by the Author's witness findings, #1219, and
// re-derived by Batch B, #1234): the monitor area is ONE
// area — Users, Desks, Workers carried whole on a single
// surface, in the bar's widget and in the panel it opens.
// The Author's finding on the three-box form (2026-12-18):
// three separate monitors, each a sliver of trace and all
// opening the same panel, left most of the content the
// monitor area should carry standing nowhere. So the one
// area carries the monitors' content whole: the three
// counters standing together, each in its own colour, and
// the three traces drawn together on the one chart, each
// in its monitor's colour — the counts and the traces on
// the same surface at last, in the bar and in the panel
// alike. The widget is the control: tapping it opens the
// panel on the area; tapping the area in the panel
// expands it to fill the panel, labels on its chart; a
// thumb-drag on the expanded chart scrubs time, the
// tooltip telling all three counts at that moment; Back
// unwinds in stages — the first Back shrinks the expanded
// chart, the second collapses the panel into the widget,
// which becomes the resting bar's identity. A tap on the
// widget while the panel stands is Back, as the strip's
// tap has always been (item 10, #1219): one act with two
// surfaces. The counters are the open set only,
// as everywhere on this page: a finished worker dissolved
// into its work and is never counted.
// Users counts the audience the feed itself counts (the
// envelope's viewers field): rendered only when the
// endpoint states it — a page reading an older envelope
// shows the monitor inactive rather than a fabricated
// audience. Each monitor's chart traces its count over the
// feed's own window: Desks and Workers by folding the
// journal's events up to each sampled moment (the same
// fold the scene stands on, so the chart and the scene can
// never disagree), Users by the counts this viewing has
// itself observed at each serving.
const MONITORS = [
  { key: "users", name: "Users", hue: "#e88bb0", hueDeg: 330 },
  { key: "desks", name: "Desks", hue: "#8f7ff5", hueDeg: 252 },
  { key: "workers", name: "Workers", hue: "#43b581", hueDeg: 152 }
];
function monitorOf(key) {
  // The census of the area's three readings: name and
  // colour by key, for the surfaces that state one
  // monitor's part of the whole (the stats, the traces).
  return MONITORS.find(m => m.key === key) || MONITORS[1];
}
// The panel census (GR #1351): the strip's widgets and
// the panels they open, each widget differentiated by
// its colour styling. Agents carries the three monitors
// above; Work carries the work in hand; Board carries
// the restored board views (BOARD_MONITORS, below);
// Triggers carries the trigger detail (§6.6). A panel's
// hue themes the panel area while its panel stands —
// the widget's colour theme becomes the panel's
// background, as the writeup states; the Agents panel
// takes its selected monitor's hue, its widget being a
// monitor's widget.
const PANELS = [
  { key: "agents", name: "Agents", hue: "#8f7ff5", hueDeg: 252 },
  { key: "work", name: "Work", hue: "#e0a52e", hueDeg: 39 },
  { key: "board", name: "Board", hue: "#7aa5e8", hueDeg: 218 },
  { key: "triggers", name: "Triggers", hue: "#57c7d4", hueDeg: 190 }
];
function panelOf(key) {
  return PANELS.find(p => p.key === key) || PANELS[0];
}
// The Board panel's monitors (GR #1351): the board
// views restored from the page's own history, each a
// monitor with its counter and its lines — the open
// issue items standing as their own view under the
// Author's name for them; Landed in the last hour under
// her name for it; Waiting whole; the moves diary under
// its standing name. Their derivations stand at
// boardViews.
const BOARD_MONITORS = [
  { key: "open", name: "Open issues", hue: "#7aa5e8" },
  { key: "closed", name: "Recently closed", hue: "#b48be8" },
  { key: "waiting", name: "Waiting", hue: "#e0a52e" },
  { key: "latest", name: "Latest", hue: "#8fd0a5" }
];
function boardMonitorOf(key) {
  return BOARD_MONITORS.find(m => m.key === key) ||
    BOARD_MONITORS[0];
}
// Desk-level in-hand work, keyed by desk: items a desk owns
// that no worker holds. Items no desk owns stand under the
// null key — the Orchestrator's own place (§6.3: what needs
// the Author stands at the Orchestrator's place), so waiting
// work with no desk stands on the root's face and in its
// flyout rather than in a list of its own.
function deskItemsOf(items) {
  const m = new Map();
  for (const i of items.values()) {
    if (i.worker) continue;
    const key = i.desk || null;
    if (!m.has(key)) m.set(key, []);
    m.get(key).push(i);
  }
  return m;
}
// The series the page currently reads, in the state life
// (#1260): the host's computed points — the default series
// standing in the state record, or the long series while
// the expanded chart stands and the fetched expansion
// matches the cursor. Null in the legacy life, where the
// page folds its own.
function currentSeries(feed) {
  if (!feed || !feed.state) return null;
  if (panelKey === "agents" && panelStage === 2 &&
      stateLong && stateLong.latest === stateCursor) {
    return stateLong.series;
  }
  return feed.state.series;
}
// A served series' counts at a moment: the last point at
// or before it, else the first point — the points are the
// host's prefix folds, so the read is the fold's, sampled.
function seriesCountsAt(series, t) {
  let desks = series.pts.length ? series.pts[0].desks : 0;
  let workers = series.pts.length ? series.pts[0].workers : 0;
  for (const p of series.pts) {
    if (p.t <= t) { desks = p.desks; workers = p.workers; }
    else break;
  }
  return { desks, workers };
}
// The counts as they stood at a moment: the journal's
// events up to that moment, folded by the page's own fold.
function countsAt(events, t) {
  const served = currentSeries(lastFeed);
  if (served) return seriesCountsAt(served, t);
  const prefix = [];
  for (const e of events) {
    if (tsMs(e.occurred_at) <= t) prefix.push(e);
  }
  const f = fold(prefix);
  const di = deskItemsOf(f.items);
  let desks = 0, workers = 0;
  for (const d of f.desks.values()) {
    if (deskStands(d, di.get(d.name))) desks += 1;
    for (const w of d.workers) if (w.open) workers += 1;
  }
  return { desks, workers };
}
// The Users count as this viewing observed it at a moment:
// the last sample at or before it, else the first sample —
// a viewing knows the audience only from its own servings.
// In the state life the samples are the endpoint's own read
// samples, carried on the served series' points (#1260);
// the read is the same shape over them.
function usersAt(t) {
  const served = currentSeries(lastFeed);
  if (served) {
    if (!served.pts.length) return 0;
    let v = served.pts[0].users;
    for (const p of served.pts) {
      if (p.t <= t) v = p.users; else break;
    }
    return v;
  }
  if (!viewerSamples.length) return 0;
  let v = viewerSamples[0].v;
  for (const s of viewerSamples) {
    if (s.at <= t) v = s.v; else break;
  }
  return v;
}
// The monitors' series over the feed's window, folded once
// per feed: ~40 samples from the first event's moment to
// the serving, the window padded to at least ten minutes so
// a young journal still draws a trace with room in it.
function monitorSeries(events, feed) {
  if (feed && feed.state) {
    // The state life (#1260): the series is the host's —
    // the default window stands in the record (the last 10
    // minutes, per the derivation), and the expansion's
    // long series is fetched at the expansion act and read
    // while it matches the cursor. The widget traces read
    // the default series; the expanded chart reads the
    // long one while the panel stands expanded.
    if (panelKey === "agents" && panelStage === 2) {
      fetchLongSeries();
      if (stateLong && stateLong.latest === stateCursor) {
        return stateLong.series;
      }
    }
    const s = feed.state.series;
    return { t0: s.t0, t1: s.t1, pts: s.pts };
  }
  if (seriesCache && seriesCache.feed === feed) {
    return seriesCache.series;
  }
  let t0 = Infinity, t1 = tsMs(feed.served_at) || 0;
  for (const e of events) {
    const t = tsMs(e.occurred_at);
    if (t && t < t0) t0 = t;
    if (t > t1) t1 = t;
  }
  if (!isFinite(t0)) t0 = t1;
  if (t1 - t0 < 10 * 60000) t0 = t1 - 10 * 60000;
  const n = events.length > 4000 ? 24 : 40;
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const t = t0 + (t1 - t0) * i / n;
    const c = countsAt(events, t);
    pts.push({ t, desks: c.desks, workers: c.workers,
      users: usersAt(t) });
  }
  const series = { t0, t1, pts };
  seriesCache = { feed, series };
  return series;
}
// A monitor's chart (GR #1351, restoring the writeup's
// form the #1234 merge replaced): one monitor's trace on
// its own surface, in its colour, the area shaded under
// it at the standing opacity, scaled to its own peak —
// the three monitors stand independent, in the panel as
// in the widget, and no surface carries another's
// reading.
function chartSvg(series, mon) {
  const pts = series.pts;
  if (!pts.length) {
    // No points stand in the window: the chart is the
    // empty surface, not a path built from nothing. The
    // domain life's standing case (GR #1818) — the layer
    // carries no window series, and the trace stands
    // empty rather than malformed.
    return svgEl("svg", { viewBox: "0 0 100 40",
      preserveAspectRatio: "none", "aria-hidden": "true" });
  }
  let max = 1;
  for (const p of pts) {
    if (p[mon.key] > max) max = p[mon.key];
  }
  const svg = svgEl("svg", { viewBox: "0 0 100 40",
    preserveAspectRatio: "none", "aria-hidden": "true" });
  const coords = pts.map((p, i) =>
    (i / (pts.length - 1) * 100).toFixed(1) + "," +
    (38 - p[mon.key] / max * 34).toFixed(1));
  const area = svgEl("path", { class: "area",
    d: "M0,40 L" + coords.join(" L") + " L100,40 Z" });
  area.style.fill = mon.hue;
  svg.appendChild(area);
  const trace = svgEl("polyline", { class: "trace",
    points: coords.join(" ") });
  trace.style.stroke = mon.hue;
  svg.appendChild(trace);
  return svg;
}
// The standing workers by kind (GR #1351's grouping
// term): the counted set the Workers monitor headlines —
// open desk workers, not job holders, not aged stale,
// not stopped on a flag (GR #1693 — the stopped stand in
// their own named state, in neither working class) —
// split by the record's own marking (GR #1453): a worker
// whose standing start carries the marking stands in the
// read-only class; unmarked stands active. The split is
// read over the subjects the page holds, as the scene
// and the tiles read them; the headline count above it
// is the served figure, as GR #1478 holds.
function workerClasses(folded) {
  const active = [], readonly = [];
  if (folded) {
    for (const d of folded.desks.values()) {
      for (const w of d.workers) {
        if (!w.open || w.jobHolder || w.stale || w.flagStop) continue;
        (w.readonly ? readonly : active).push(w);
      }
    }
  }
  active.sort(startThenId);
  readonly.sort(startThenId);
  return { active, readonly };
}
function workerGroupLine(w) {
  const li = el("li");
  li.appendChild(el("span", "wname", w.name));
  const cur = workerCurrent(w);
  li.appendChild(el("span", "wref",
    cur ? itemLabel(cur) : (w.desk || "")));
  if (w.readonly) {
    li.appendChild(el("span", "wtag", "read-only"));
  }
  return li;
}
// The expanded Workers monitor's groups: the standing
// workers grouped by kind — together (one list, the
// read-only class tagged on its workers), apart (two
// headed groups), or one class without the other —
// under a class switch naming the classes it shows.
function workerGroups(folded) {
  const { active, readonly } = workerClasses(folded);
  const wrap = el("div", "wgroups");
  const sw = el("div", "wswitch");
  sw.setAttribute("role", "group");
  sw.setAttribute("aria-label", "Worker classes");
  for (const [key, label] of [["together", "Together"],
      ["apart", "Apart"], ["active", "Active"],
      ["readonly", "Read-only"]]) {
    const b = el("button",
      workerClassView === key ? "on" : "", label);
    b.type = "button";
    b.dataset.classview = key;
    b.addEventListener("click", (ev) => {
      ev.stopPropagation();
      workerClassView = key;
      if (lastFeed) render(lastFeed);
    });
    sw.appendChild(b);
  }
  wrap.appendChild(sw);
  const group = (name, list) => {
    const g = el("div", "wgroup");
    if (name) {
      g.appendChild(el("div", "wghead",
        name + " · " + list.length));
    }
    if (!list.length) {
      g.appendChild(el("div", "wempty", "None standing."));
    } else {
      const ul = el("ul", "wlist");
      for (const w of list) ul.appendChild(workerGroupLine(w));
      g.appendChild(ul);
    }
    return g;
  };
  if (workerClassView === "together") {
    wrap.appendChild(group(null,
      [...active, ...readonly].sort(startThenId)));
  } else if (workerClassView === "apart") {
    wrap.appendChild(group("Active", active));
    wrap.appendChild(group("Read-only", readonly));
  } else if (workerClassView === "active") {
    wrap.appendChild(group("Active", active));
  } else {
    wrap.appendChild(group("Read-only", readonly));
  }
  return wrap;
}
// The seat account (GR #1351's reserved-seat term): per
// pool, the working seats, the read-only seats named
// apart, the reserved seat, and the pool's order — read
// from the served record's staffing section in the
// staffing record's own form. Where the record carries
// no section the account stands absent: the monitor
// shows what the record states and invents nothing (the
// section's supply leg stands filed as GR #1550).
function seatAccount(feed) {
  const st = feed && feed.state && feed.state.staffing;
  if (!st || !Array.isArray(st.pools) || !st.pools.length) {
    return null;
  }
  const wrap = el("div", "seataccount");
  wrap.appendChild(el("div", "sahead", "Seats by pool"));
  for (const p of st.pools) {
    const line = el("div", "saline");
    line.appendChild(el("b", null, String(p.name)));
    line.appendChild(el("span", null,
      " — " + p.open + " working · " + p.readonly +
      " read-only · " + p.reserved + " reserved · order " +
      p.order));
    wrap.appendChild(line);
  }
  return wrap;
}
// A monitor's card in the Agents panel (GR #1351): one
// of the three standing independent — its counter in its
// head, its own chart under it, the selected one marked
// by its background; at the expanded stage the selected
// monitor fills the panel, its chart carries the
// window's labels (its span and its own peak), and the
// scrub stands on its chart. The Workers card carries
// the class account under its head wherever it stands,
// and its groups and the seat account in its expanded
// form. A card's tap is the selection act or the
// expansion act, as the writeup states — the bar's
// widget never expands anything.
function monitorCard(mon, values, series, folded, feed) {
  const expanded = panelKey === "agents" &&
    panelStage === 2 && selectedMonitor === mon.key;
  const sec = el("section", "monitor" +
    (selectedMonitor === mon.key ? " selected" : "") +
    (expanded ? " expanded" : ""));
  sec.dataset.monitor = mon.key;
  const head = el("div", "mhead");
  const stat = el("span", "mstat" +
    (values[mon.key] === null || values[mon.key] === 0
      ? " idle" : ""));
  stat.dataset.monitor = mon.key;
  stat.style.setProperty("--mc", mon.hue);
  stat.appendChild(el("span", "mname", mon.name));
  stat.appendChild(el("b", "mcount",
    values[mon.key] === null ? "—" : String(values[mon.key])));
  head.appendChild(stat);
  sec.appendChild(head);
  const chart = el("div", "mchart");
  chart.appendChild(chartSvg(series, mon));
  sec.appendChild(chart);
  if (mon.key === "workers") {
    const classes = workerClasses(folded);
    const acc = el("div", "mclasses");
    for (const [label, list] of [["Active", classes.active],
        ["Read-only", classes.readonly]]) {
      const s = el("span", "mclass");
      s.appendChild(document.createTextNode(label + " "));
      s.appendChild(el("b", null, String(list.length)));
      acc.appendChild(s);
    }
    sec.appendChild(acc);
  }
  const labels = el("div", "mlabels");
  let peak = 0;
  for (const p of series.pts) {
    if (p[mon.key] > peak) peak = p[mon.key];
  }
  labels.appendChild(el("span", null,
    fmtTime.format(new Date(series.t0))));
  labels.appendChild(el("span", null,
    "peak — " + mon.name.toLowerCase() + " " + peak));
  labels.appendChild(el("span", null,
    fmtTime.format(new Date(series.t1))));
  sec.appendChild(labels);
  if (expanded && mon.key === "workers") {
    sec.appendChild(workerGroups(folded));
    const account = seatAccount(feed);
    if (account) sec.appendChild(account);
  }
  sec.addEventListener("click", () => {
    if (Date.now() - lastScrubEnd < 400) return;
    monitorTap(mon.key);
  });
  if (expanded) wireScrub(sec, chart, series, mon);
  return sec;
}
// A tap on a monitor in the Agents panel (§6.2's staged
// discipline, GR #1351): a tap on another monitor moves
// the selection — the backgrounds swap; a tap on the
// selected monitor expands it to fill the panel; a tap
// on the expanded monitor unwinds a stage, as Back does.
// Selection is not a stage: it pushes no history, and
// Back unwinds the expansion and the panel alone.
function monitorTap(key) {
  if (panelKey !== "agents") return;
  if (key !== selectedMonitor) {
    selectedMonitor = key;
  } else if (panelStage === 1) {
    panelStage = 2;
    pushStage();
  } else {
    unwindStage();
    return;
  }
  applyPanelState();
  if (lastFeed) render(lastFeed);
}
// The scrub (§6.2, GR #1351): a thumb-drag on the
// expanded monitor's chart reads that monitor's count at
// the dragged moment — the tooltip follows the thumb and
// tells the monitor's value at that time, folded from
// the journal at that moment, never read off the trace's
// pixels. The three monitors scrub separately, as they
// stand separately.
function wireScrub(sec, chart, series, mon) {
  let tip = null;
  const show = (ev) => {
    const r = chart.getBoundingClientRect();
    if (!r.width) return;
    const frac = Math.min(1, Math.max(0,
      (ev.clientX - r.left) / r.width));
    const t = series.t0 + (series.t1 - series.t0) * frac;
    // This monitor's reading at the dragged moment: the
    // desks and workers counts fold from the journal at
    // the moment (countsAt); the users reading stands on
    // the viewer samples, as it always has.
    let value;
    if (mon.key === "users") {
      value = usersAt(t);
    } else {
      const counts = countsAt(
        lastFeed ? (lastFeed.events || []) : [], t);
      value = counts[mon.key];
    }
    if (!tip) {
      tip = el("div", "mtooltip");
      chart.appendChild(tip);
    }
    tip.hidden = false;
    tip.style.left = (frac * 100) + "%";
    const paint = (v) => {
      tip.textContent = mon.name + " " + v +
        " · " + fmtTime.format(new Date(t));
    };
    paint(value);
    if (stateLife && mon.key !== "users") {
      // The scrub's exact read (#1260): the value above
      // is the served series' sampled read; the host's
      // point query folds the journal at the dragged
      // moment itself, and its answer replaces the sample
      // when it lands — a drag's last query is the one
      // that stands.
      const token = ++scrubToken;
      fetchStatePoint(t).then(counts => {
        if (token === scrubToken && tip && !tip.hidden) {
          paint(counts[mon.key]);
        }
      }).catch(() => {});
    }
  };
  let dragged = false;
  chart.addEventListener("pointerdown", (ev) => {
    dragged = false;
    chart.setPointerCapture(ev.pointerId);
    show(ev);
    const move = (e2) => { dragged = true; show(e2); };
    const up = () => {
      chart.removeEventListener("pointermove", move);
      chart.removeEventListener("pointerup", up);
      chart.removeEventListener("pointercancel", up);
      if (tip) tip.hidden = true;
      if (dragged) lastScrubEnd = Date.now();
    };
    chart.addEventListener("pointermove", move);
    chart.addEventListener("pointerup", up);
    chart.addEventListener("pointercancel", up);
  });
}
// The panels' standing form follows their state (GR
// #1351): shut, the panel area stands hidden and the bar
// carries the widgets; open, the one panel stands in the
// area, themed by its widget's colour — for Agents, by
// its selected monitor's colour, the widget's own face —
// and at the expanded stage the selected monitor fills
// it. The other panels stand hidden: one panel stands at
// a time, as the dock carries one panel. The resting
// bar's identity is the widget the last panel collapsed
// into — for Agents, its selected monitor's widget.
function applyPanelState() {
  const panel = document.getElementById("monitorpanel");
  panel.hidden = panelStage === 0;
  panel.classList.toggle("expanded", panelStage === 2);
  if (panelKey) {
    const theme = panelKey === "agents"
      ? monitorOf(selectedMonitor)
      : panelOf(panelKey);
    panel.style.setProperty("--ph",
      String(theme.hueDeg));
  }
  for (const p of PANELS) {
    const page = document.getElementById("panel-" + p.key);
    if (page) page.hidden = panelKey !== p.key;
  }
  const row = document.getElementById("monitorsrow");
  row.classList.toggle("expanded", panelStage === 2);
  const widgets = document.getElementById("monitorwidgets");
  if (widgets) {
    for (const w of widgets.children) {
      const isOpen = panelKey !== null &&
        w.dataset.panel === panelKey;
      w.classList.toggle("open", isOpen);
      const ident = barIdentity !== null &&
        (w.dataset.identity || "") === barIdentity;
      w.classList.toggle("identity", ident);
    }
  }
}
// A tap on the monitor area (§6.2's staged discipline,
// re-derived for the one area, #1234): shut, the tap
// opens the panel on the area; open, the area's tap in
// the panel expands it to fill the panel. Each opening
// stage pushes the history stack, so Back unwinds the
// stages in order; a tap on the expanded area unwinds a
// stage the same way. The bottom strip is the other
// surface of the one Back act: the widget is the area's
// strip surface, and its tap while the panel stands IS
// Back (the Author's witness finding, #1219, item 10, and
// her clarification: "The tap should do the same thing
// as back, btw.") — it unwinds exactly one stage, the
// same unwindStage Back itself performs, landing the
// panel in the same state Back lands it in. The widget
// never expands anything: expansion is the panel area's
// own tap, in the panel.
// The legend (GR #1342, stage 1 of #1336): the standing
// legend strip at the top of the page is gone. The ?
// control at the top left of the screen manages the
// legend — a tap presents it as a card over the scene's
// top-left corner, in the status card's form, and the
// presentation joins the page's tap-IS-Back discipline:
// opening pushes the history stack, so Back closes it,
// and a second tap on the ? unwinds the same way. While
// it is closed, nothing of the legend occupies the
// scene. The legend's content is the standing set — the
// Orchestrator, Desk and Worker shapes — re-presented
// as the card's rows, not carried over as a strip; the
// Verifier entry stands absent until something earns
// it (the Author's ruling, 2026-12-17).
let legendOpen = false;
let legendPushed = 0;
function applyLegend() {
  const pop = document.getElementById("legendpop");
  const btn = document.getElementById("legendbtn");
  if (pop) pop.hidden = !legendOpen;
  if (btn) {
    btn.classList.toggle("on", legendOpen);
    btn.setAttribute("aria-expanded",
      legendOpen ? "true" : "false");
  }
}
function toggleLegend() {
  if (!legendOpen) {
    legendOpen = true;
    try {
      history.pushState({ sigLegend: 1 }, "");
      legendPushed += 1;
    } catch (e) { /* a route that refuses state: the
      legend still stands in the page, closed by tap. */ }
    applyLegend();
  } else if (legendPushed > 0) {
    history.back();
  } else {
    legendOpen = false;
    applyLegend();
  }
}
function pushStage() {
  try {
    history.pushState({ sigPanel: panelStage }, "");
    pushedStages += 1;
  } catch (e) { /* a route that refuses state: the stages
    still stand in the page, unwound by tap. */ }
}
function unwindStage() {
  if (pushedStages > 0) { history.back(); return; }
  if (panelStage > 0) {
    panelStage -= 1;
    if (panelStage === 0) {
      barIdentity = panelKey === "agents"
        ? "agents:" + selectedMonitor : panelKey;
      panelKey = null;
    }
    applyPanelState();
    if (lastFeed) render(lastFeed);
  }
}
// A tap on a widget in the strip (GR #1351, on §6.2's
// staged discipline): shut, the tap opens the widget's
// panel — Agents on its selected monitor, the face its
// widget shows. While a panel stands, its widget's tap
// is Back (the Author's witness finding, #1219, item 10,
// and her clarification: "The tap should do the same
// thing as back, btw.") — it unwinds exactly one stage,
// the same unwindStage Back itself performs. Another
// widget's tap switches panels: the standing panel drops
// to the strip state without a history push — the stages
// it pushed stand inert behind the stage-0 guard — and
// the tapped panel opens with one push of its own. A
// widget never expands anything: expansion is a selected
// monitor's own tap, in its panel.
function widgetTap(key) {
  if (panelStage === 0) {
    panelKey = key;
    panelStage = 1;
    pushStage();
  } else if (panelKey === key) {
    unwindStage();
    return;
  } else {
    panelKey = key;
    panelStage = 1;
    pushedStages = 0;
    pushStage();
  }
  applyPanelState();
  if (lastFeed) render(lastFeed);
}
window.addEventListener("popstate", () => {
  if (legendOpen) {
    // The legend stands above the panel in the stack it
    // pushed: Back unwinds it first, one layer per Back.
    legendOpen = false;
    if (legendPushed > 0) legendPushed -= 1;
    applyLegend();
    return;
  }
  if (panelStage === 0) return;
  panelStage -= 1;
  if (pushedStages > 0) pushedStages -= 1;
  if (panelStage === 0) {
    barIdentity = panelKey === "agents"
      ? "agents:" + selectedMonitor : panelKey;
    panelKey = null;
  }
  applyPanelState();
  if (lastFeed) render(lastFeed);
});
// The triggers view (§6.6; GR #1173): last among the
// panel's sections — every named trigger in the signaling
// chain standing with its last firing, its cadence, and its
// state, in plain words, so the Author can see every signal
// as it happens and diagnose from the page. The census —
// each trigger's identity, its journal presence, and its
// gap — stands recorded in docs/signal.md and on #1173's
// face; this table is its page form, in census order.
//
// The census is the journal lives' row source (GR #1860):
// their served records carry no standing triggers table,
// and the census is the identity set those lives state.
// The domain life's rows come from the served document's
// standing table instead — the record states them
// (domainToRecord) and every trigger surface reads them
// through triggerRows() — so in the deployment's standing
// life this array is read by no surface: the counter, the
// panel, and the scene's points all state the table's
// rows, and the census's 31 journal-era entries no longer
// stand as the page's trigger count against the table's
// own rows.
//
// A trigger's firing is a `trigger.fired` event in the
// journal (the type normalized: "trigger fired") whose refs
// carry the trigger's key and its outcome — delivered,
// quiet, latched, refused, or failed, failures and refusals
// included. Where a trigger's firing already stands in the
// journal as its own events, the fold reads those instead:
// the webhooks' payload deliveries (ingress github-webhook,
// per repo — a receipt naming the repo speaks for that
// repo's row, and a receipt naming no repo, an unverified
// delivery's refusal, stands on every webhook row, the
// latest state winning by time) and the emit route's
// accepted emissions (the journal's reported-provenance
// events). The view authors nothing: it folds the feed as
// served, and a trigger with no firing in the feed's window
// reads as never fired, not as absent. A cyclic trigger
// traces at a coarser cadence than its cycle (the census's
// stated scale, so the journal carries traces, not floods);
// its row reads stale when its last firing stands older
// than its stated trace span, and a refused or failed
// outcome stands as the row's state until a later firing
// clears it.
//
// A trigger's routing — where its firing actually goes —
// stands on its census row beside its cadence (GR #1246;
// the routing census on #1233's face, read from the
// system's live consumers): delivered to a named consumer,
// acted on where it fires, journaled only, or cannot fire.
// The board-event router has landed (GR #1172): a webhook
// is delivered to the seat holding the work through it. The
// row's `route` is the scene's short word for the fact,
// carried in the point's own label beside its state; the
// row's `routing` is the plain line the panel's card and
// the point's flyout state, so a firing that reaches no
// consumer reads as one at a glance, on both surfaces.
//
// A row's `flow` is the same fact in the scene's machine
// form (GR #1345, the flow layer): the point a firing
// travels to — another trigger's key where the routing
// names that consumer (the notices reach the listener,
// the listener's wake is its own act, the readers and
// the queue land in the journal, a staffing cycle
// reaches the evaluation, the warden relaunches the
// reader), "root"
// where the firing lands on the head's place — the
// surface's own (an interaction drawn by the flow layer,
// not a standing parentage, GR #1461), "journal"
// where the firing lands in the journal and nowhere else
// (GR #1515: the journal stands drawn as the chain's own
// point, so the route the census names has its terminus
// in the scene), or "self" where the trigger acts where
// it fires, so its flow is a ring on its own point. A row
// with no `flow` sends nothing anywhere the scene can
// draw: the Author's own point travels under its own
// gate, and the router's carry names its seat per event
// in the record, never as a standing relation — those
// firings read in the points' standing forms alone, as
// they did before the layer.
const TRIGGERS = [
  { key: "webhook", repo: "GameRight", kind: "event",
    flow: "router-listen",
    name: "GitHub webhook — GameRight",
    cadence: "fires on each delivery",
    route: "through the router",
    routing: "Delivered to the seat holding the work through the board-event router." },
  { key: "webhook", repo: "DepthDriver", kind: "event",
    flow: "router-listen",
    name: "GitHub webhook — DepthDriver",
    cadence: "fires on each delivery",
    route: "through the router",
    routing: "Delivered to the seat holding the work through the board-event router." },
  { key: "webhook", repo: "WhatDwellsBelow", kind: "event",
    flow: "router-listen",
    name: "GitHub webhook — WhatDwellsBelow",
    cadence: "fires on each delivery",
    route: "through the router",
    routing: "Delivered to the seat holding the work through the board-event router." },
  { key: "queue-poller", kind: "cycle", staleAfter: 900, flow: "journal",
    name: "Queue poller",
    cadence: "checks every 20 seconds; traces every 5 minutes",
    route: "journal only",
    routing: "Recorded in the journal; the GPU facts it reads also reach DepthDriver through the smoke-fallback hook." },
  { key: "runtime-poller", kind: "cycle", staleAfter: 900,
    flow: "journal",
    name: "Runtime poller",
    cadence: "checks every 5 seconds; traces every 5 minutes",
    route: "journal only",
    routing: "Recorded in the journal. It publishes the worker lifecycle here; it does not deliver to the evaluator." },
  { key: "script-reader", kind: "cycle", staleAfter: 900,
    flow: "journal",
    name: "Script reader",
    cadence: "reads every 3 seconds; traces every 5 minutes",
    route: "journal only",
    routing: "Recorded in the journal. Staffing is computed from its events; the firing itself lands here." },
  { key: "safety-pass", kind: "event", flow: "self",
    name: "Safety pass",
    cadence: "fires when a cycle holds a line back",
    route: "acts where it fires",
    routing: "Acts where it fires: the withholding itself is the act." },
  { key: "activity-poller", kind: "cycle", staleAfter: 900,
    flow: "journal",
    name: "Activity poller",
    cadence: "runs every 5 minutes",
    route: "journal only",
    routing: "Recorded in the journal and shown here; nothing carries it onward." },
  { key: "staffing-runner", kind: "cycle", staleAfter: 900,
    flow: "staffing-evaluation",
    name: "Staffing runner",
    cadence: "checks every 5 minutes",
    route: "reaches the evaluation",
    routing: "The staffing evaluation reads this cycle, and a wake it raises is a delivery row." },
  { key: "staffing-listener", kind: "event",
    flow: "self",
    name: "Staffing listener",
    cadence: "wakes on each journal notice",
    route: "acts where it fires",
    routing: "Its wake is the act: the listener runs the staffing cycle in-process, not as a second component.",
    note: "stands with the Postgres switch (#1180): each " +
      "notice wakes the staffing cycle, which fires under " +
      "this key" },
  { key: "emit-route", kind: "event", flow: "journal",
    name: "Emit route",
    cadence: "fires on each emission and each refusal",
    route: "journal only",
    routing: "A refusal is recorded in the journal; this page is its only reader." },
  { key: "board-reconciler", kind: "cycle", staleAfter: 3900,
    flow: "journal",
    name: "Board reconciler",
    cadence: "checks every 30 minutes",
    route: "journal only",
    routing: "Recorded in the journal: flags written into the journal are not posted on the face; a reconcile act still records on the board." },
  { key: "figure-reconciler", kind: "cycle", staleAfter: 3900,
    flow: "self",
    name: "Figure reconciler",
    cadence: "runs on the deployment's reconciler cycle",
    route: "journal only",
    routing: "Recorded in the journal and shown here: each served figure is compared against its primary, and a divergence stands as its own journal event (reconcile.diverged) naming the figure, the derived value, and the primary value." },
  { key: "warden", kind: "event", flow: "script-reader",
    name: "Warden",
    cadence: "fires when it relaunches the reader",
    route: "acts where it fires",
    routing: "Acts where it fires: it relaunches the reader." },
  { key: "boot-recovery", kind: "event", flow: "self",
    name: "Boot recovery",
    cadence: "fires when it restores a link",
    route: "acts where it fires",
    routing: "Acts where it fires: it restores the deployment's units." },
  { key: "router-timers", kind: "event",
    name: "Router timers",
    cadence: "their own stated cadences",
    route: "cannot fire",
    routing: "Cannot fire: the engine is built and no standing process runs it (#1204).",
    note: "built under #881 and run by nothing — #1204 " +
      "closed not planned: no standing process will run " +
      "it, and the row stays named and unfired" },
  { key: "postgres-notify", kind: "event",
    flow: "staffing-listener",
    name: "Postgres notices",
    cadence: "on each journal entry",
    route: "reaches the listener",
    routing: "Delivered to the staffing listener: every notice is its wake.",
    note: "stands with the Postgres switch (#1180): under " +
      "that backend every journal entry is a notice, and " +
      "the switch's act records its firings under this key" },
  { key: "router-listen", kind: "event",
    name: "Board-event router",
    cadence: "fires when it routes a delivery",
    route: "delivered to the holder",
    routing: "Delivered to the seat holding the work: a board event reaches its holder's inbox as it lands; a pass that routes nothing fires nothing (#1498). A merge also wakes the staged successor's holder, addressed from the predecessor's staging record (#1503).",
    note: "landed as the board-event router (#1172); its firing is scoped to its routings (#1498); the landing wake stands with #1503" },
  { key: "assigner", kind: "event", flow: "journal",
    name: "Assigner (shadow)",
    cadence: "fires on each landing in the GameRight pool",
    route: "journal only",
    routing: "Journal only — the shadow's record: it computes the freed seat's next assignment from the board's declarations and standing order and dispatches nothing. The live flip is the Author's, on the record (#1187).",
    note: "stands with the shadow assigner (#1187): its computations and comparisons stand in the journal as assignment.shadow events" },
  // The chain's standing components (GR #1560), drawn from
  // the registry's seed under their own names. The triggers
  // above already draw queue-poller, runtime-poller, and
  // board-reconciler; these rows are the rest of that seed.
  // A name here is the firing's label, so a firing of the
  // key reads as the component, not as the raw key.
  { key: "journal-store", kind: "event", flow: "self",
    name: "Journal store",
    cadence: "stands with the record",
    route: "the record itself",
    routing: "The typed store the chain reads. It stands as the record, not as a firing that travels." },
  { key: "signal-serve", kind: "event", flow: "journal",
    name: "Signal serve",
    cadence: "on each delivery it derives",
    route: "journal only",
    routing: "The publish server derives a delivery's movement, then records it in the journal." },
  { key: "github-access-token", kind: "event", flow: "self",
    name: "GitHub access",
    cadence: "stands with the serve",
    route: "stands with the serve",
    routing: "The deployment's GitHub access, held on the journal's host. It stands with the serve; it does not fire." },
  { key: "github-webhook", kind: "event", flow: "journal",
    name: "GitHub webhook ingress",
    cadence: "fires on each delivery",
    route: "journal only",
    routing: "GitHub deliveries enter here. The server derives the movement, and the record lands in the journal." },
  { key: "emit-door", kind: "event", flow: "journal",
    name: "Emit door",
    cadence: "fires on each reported movement",
    route: "journal only",
    routing: "Reported movements enter through POST /events and land in the journal." },
  { key: "publish-door", kind: "event", flow: "journal",
    name: "Outside publish door",
    cadence: "fires on each outside delivery",
    route: "journal only",
    routing: "Outside the house, POST /events lands here under a minted per-actor token, and the record lands in the journal." },
  { key: "staffing-evaluation", kind: "event", flow: "wake-delivery",
    name: "Staffing evaluation",
    cadence: "fires when the comparison raises a wake",
    route: "reaches the delivery",
    routing: "The pool-staffing comparison. A wake it raises is a delivery row the wake delivery carries to a desk." },
  { key: "board-router", kind: "event",
    name: "Board router",
    cadence: "fires when it matches a board event",
    route: "delivered to the holder",
    routing: "Board events matched to desks and holders, as a query over the claims table. A delivery reaches the seat holding the work." },
  { key: "wiring-consumer", kind: "event", flow: "journal",
    name: "Wiring consumer",
    cadence: "fires when a wiring condition stands",
    route: "journal only",
    routing: "The wiring spec's conditions, read over the journal and recorded there." },
  { key: "deployment-updater", kind: "event", flow: "self",
    name: "Deployment updater",
    cadence: "fires when it carries landed main",
    route: "acts where it fires",
    routing: "Acts where it fires: landed main is carried to the deployment." },
  { key: "wake-delivery", kind: "event",
    name: "Wake delivery",
    cadence: "fires when a delivery row is carried",
    route: "reaches the desk",
    routing: "Delivery rows carried to desks' chats. The row names the desk; no one desk is this point's standing target." },
  { key: "signal-page", kind: "event", flow: "self",
    name: "Signal page",
    cadence: "stands while the page is open",
    route: "reads the journal",
    routing: "The diagnostic page. It reads the journal and draws this scene; it does not fire into the chain." }
];
// The triggers' evidence, in the shape triggerFiring
// reads: the firing events, the latest webhook delivery per
// short repo, and the latest reported event (the emit
// route's payload evidence). Two sources build it — the
// page's own fold over the feed's events (the legacy life),
// and the host's fold, whose state record carries the same
// three reads (#1260) — so a trigger's state is one fold's
// output under either life, never two derivations.
let currentEvidence = null;
// The trigger rows the surfaces read (GR #1860): the
// standing table's rows where the record carries them —
// the domain life's record states them from the served
// document's triggers member (domainToRecord) — and the
// census below where it does not: the journal lives'
// served records carry no standing table, and their rows
// are the census, as they stood. One source per life,
// read through this one accessor by the counter, the
// panel, and the scene's points alike, so the three can
// never state different trigger sets again.
let currentTriggerRows = null;
function triggerRows() {
  return currentTriggerRows || TRIGGERS;
}
function triggerEvidence(events) {
  const webhooks = new Map();
  let reported = null;
  for (const e of events) {
    // A repo's latest-delivery evidence counts only events a
    // delivery derived (GR #1514): the intake's own receipts
    // carry the webhook ingress too, and a quiet receipt read
    // as a delivery makes a no-movement delivery stand as a
    // movement — the host's fold reads it the same way, so
    // the two lives cannot disagree.
    if (e.ingress === "github-webhook" &&
        normType(e.type) !== "trigger fired") {
      const short = shortRepo(e.repo || "");
      const ms = tsMs(e.occurred_at);
      if (ms && (!webhooks.has(short) ||
          ms >= tsMs(webhooks.get(short)))) {
        webhooks.set(short, e.occurred_at);
      }
    }
    if (e.provenance === "reported") {
      const ms = tsMs(e.occurred_at);
      if (ms && (reported === null || ms >= tsMs(reported))) {
        reported = e.occurred_at;
      }
    }
  }
  return { fired: foldFired(events), webhooks, reported };
}
function stateEvidence(trig) {
  const webhooks = new Map();
  const src = (trig && trig.webhooks) || {};
  for (const k of Object.keys(src)) webhooks.set(k, src[k]);
  return { fired: (trig && trig.fired) || [], webhooks,
    reported: trig ? trig.reported : null };
}
// The journal's own intake, in the shape the host's fold
// carries (statefold's journal_evidence): the count that
// landed in the window, the count in the head's trailing
// hour, the latest entry, and the kinds' counts, largest
// first. Two sources build it — the page's own fold over
// the feed's events (the legacy life), and the host's
// fold, whose state record carries the same read (#1260)
// — so the journal point's state is one fold's output
// under either life, never two derivations.
let currentJournal = null;
function journalEvidence(events, journalTotal) {
  if (!events.length) {
    return { total: journalTotal || 0, window: 0, lastHour: 0,
      latest: null, kinds: [] };
  }
  let head = events[0];
  for (const e of events) {
    if (tsMs(e.occurred_at) >= tsMs(head.occurred_at)) {
      head = e;
    }
  }
  const headMs = tsMs(head.occurred_at);
  const kinds = new Map();
  let lastHour = 0;
  for (const e of events) {
    const t = normType(e.type);
    kinds.set(t, (kinds.get(t) || 0) + 1);
    if (tsMs(e.occurred_at) >= headMs - 3600000) lastHour += 1;
  }
  const top = [...kinds.entries()]
    .sort((a, b) => (b[1] - a[1]) ||
      (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0))
    .slice(0, 6)
    .map(([type, count]) => ({ type, count }));
  return { total: typeof journalTotal === "number"
      ? journalTotal : events.length,
    window: events.length, lastHour,
    latest: { type: normType(head.type), at: head.occurred_at },
    kinds: top };
}
function stateJournal(j, windowEvents) {
  if (!j) {
    // A record that predates the leg: the window's count
    // is the one intake fact it carries, and the point
    // reads that alone rather than inventing the rest.
    return { total: windowEvents || 0,
      window: windowEvents || 0, lastHour: 0,
      latest: null, kinds: [] };
  }
  return { total: j.total || 0,
    window: j.window != null ? j.window : (windowEvents || 0),
    lastHour: j.lastHour || 0,
    latest: j.latest || null, kinds: j.kinds || [] };
}
// A standing row's last firing, folded from the row's own
// marks (GR #1860): the layer's trigger_fires are failed
// firings, so the row's last firing is its later mark —
// its last success where a success stands at or after its
// last failed firing (the trigger stands, its latest act
// delivered), else its last failed firing. A row carrying
// neither mark has never fired. The adapter's evidence
// fold reads the same marks the same way, so the panel,
// the point, and the evidence cannot disagree.
function standingFiring(row) {
  if (row.lastSuccessAt && (!row.lastFireAt ||
      row.lastSuccessAt >= row.lastFireAt)) {
    return { at: row.lastSuccessAt, outcome: "delivered",
      detail: "" };
  }
  if (row.lastFireAt) {
    return { at: row.lastFireAt, outcome: "failed",
      detail: "" };
  }
  return null;
}
// One trigger row's last firing, folded from the evidence:
// the latest of its firing events and, where the census
// names one, its payload evidence (see the table's head
// comment). A firing's `at` stands in the envelope's own
// terms (epoch seconds as served) — the page's time helpers
// convert at the boundary, as they do for every event the
// page folds. A standing row folds from its own marks
// (standingFiring): the table states its firings directly,
// and no evidence fold stands between the row and its card.
function triggerFiring(row, ev) {
  if (row.standing) return standingFiring(row);
  let best = null;
  const take = (at, outcome, detail) => {
    const ms = tsMs(at);
    if (ms && (!best || ms >= tsMs(best.at))) {
      best = { at, outcome, detail: detail || "" };
    }
  };
  for (const f of ev.fired) {
    if (f.key !== row.key) continue;
    if (row.repo) {
      if (f.repo && shortRepo(f.repo) !== row.repo) continue;
      if (!f.repo && f.outcome !== "refused" &&
          f.outcome !== "failed") continue;
    }
    take(f.at, f.outcome, f.detail);
  }
  if (row.repo && ev.webhooks.has(row.repo)) {
    take(ev.webhooks.get(row.repo), "delivered", "");
  }
  if (row.key === "emit-route" && ev.reported != null) {
    take(ev.reported, "delivered", "");
  }
  return best;
}
// One trigger's standing state, folded from its last
// firing: the word the panel's card carries and the class
// it colours by. The graph's points read the same fold
// (triggerSceneState), so a trigger's point and its card
// can never disagree about its state.
function triggerState(row, f, now) {
  if (!f) return { state: "never fired", cls: "never" };
  if (f.outcome === "refused" || f.outcome === "failed") {
    return { state: f.outcome, cls: f.outcome };
  }
  if (row.kind === "cycle" &&
      now - tsMs(f.at) > row.staleAfter * 1000) {
    return { state: "stale", cls: "stale" };
  }
  if (f.outcome === "quiet" || f.outcome === "latched") {
    return { state: f.outcome, cls: "ok" };
  }
  return { state: "standing", cls: "ok" };
}
function triggerSection(row, ev, now) {
  const sec = el("section", "trigger");
  const f = triggerFiring(row, ev);
  const { state, cls } = triggerState(row, f, now);
  const head = el("div", "thead");
  head.appendChild(el("span", "tname", row.name));
  head.appendChild(el("span", "tstate " + cls, state));
  sec.appendChild(head);
  sec.appendChild(el("div", "tlast", f
    ? "last firing " + ago(f.at, now) + " · " +
      fmtDay.format(new Date(tsMs(f.at)))
    : "no firing recorded"));
  if (f && f.detail) {
    sec.appendChild(el("div", "tdetail", f.detail));
  }
  // A standing row's failed firings stand on the row
  // itself (GR #1860): the count the table carries, in
  // the panel's plain words — the row's own failure
  // record, stated where its state is stated.
  if (row.standing && row.failedFires) {
    sec.appendChild(el("div", "tdetail",
      row.failedFires + (row.failedFires === 1
        ? " failed firing" : " failed firings")));
  }
  // The census's prose lines stand only where the row
  // carries them: a standing row carries no cadence or
  // routing prose, and the card invents none for it —
  // the card states what the row carries, and where the
  // record does not state a field the card is silent.
  if (row.cadence) {
    sec.appendChild(el("div", "tcad", row.cadence));
  }
  if (row.routing) {
    sec.appendChild(el("div", "troute", row.routing));
  }
  if (row.note) sec.appendChild(el("div", "tnote", row.note));
  return sec;
}
// The feed's firing events, folded once for every surface
// that reads them: the panel's view and the graph's points.
function foldFired(events) {
  const fired = [];
  for (const e of events) {
    if (normType(e.type) === "trigger fired" &&
        e.refs && e.refs.trigger) {
      fired.push({ key: e.refs.trigger, repo: e.repo || "",
        at: e.occurred_at,
        outcome: e.refs.outcome || "delivered",
        detail: e.refs.detail || "" });
    }
  }
  return fired;
}
function renderTriggers(feed) {
  const slot = document.getElementById("triggerslot");
  const events = (feed && feed.events) || [];
  const now = tsMs(feed && feed.served_at) || Date.now();
  const ev = currentEvidence || triggerEvidence(events);
  const wrap = el("div", "triggerswrap");
  wrap.appendChild(el("div", "trigtitle", "Triggers"));
  const grid = el("div", "triggers");
  for (const row of triggerRows()) {
    grid.appendChild(triggerSection(row, ev, now));
  }
  wrap.appendChild(grid);
  slot.replaceChildren(wrap);
}
// The triggers in the graph (GR #1233; the Author's form,
// 2026-12-18: "Like... More points in the graph."): the
// triggers stand in the scene's graph, in the GPU lane's
// own form — one point per trigger row, standing at
// the place its function belongs (GR #1343: the homes
// are stated at TRIG_CHAINS) — integrated into the main
// area as points of the one scene, not as a construct
// placed in it. In the domain life the rows are the
// standing table's and the points stand as its own chain
// (GR #1860, standingTriggerPoints); the homes are the
// journal lives' geography. Each point's label carries its routing
// class in its own line (nodeGroup), so the geography
// and the label state the same routing fact. A point's
// state is the panel fold's state (triggerState) read in
// the scene's language: the form the lane's points speak.
// Firing stands filled in the scene's working green;
// latched filled in the triggers' own hue; quiet a hollow
// ring in the triggers' hue (the staged point's form —
// standing by); stale a hollow amber ring (the held
// point's form); refused and failed filled in the scene's
// defect red, the node carrying the blocked class; never
// fired a hollow grey ring (the at-rest point's form).
// One fold under both surfaces, so a point and its card
// cannot disagree about the state; each surface speaks
// it in its own word (the scene's "firing" is the card's
// "standing"), as the lane's points speak the channel's
// state in the scene's words, not the journal's.
const TRIG_STYLE = { h: 190, s: 55, l: 62 };
function triggerSceneState(row, f, now) {
  const { state } = triggerState(row, f, now);
  if (state === "never fired") {
    return { form: "never", cls: "idle", word: "never fired" };
  }
  if (state === "refused" || state === "failed") {
    return { form: "failed", cls: "blocked", word: state };
  }
  if (state === "stale") {
    return { form: "stale", cls: "wait", word: "stale" };
  }
  if (state === "quiet") {
    return { form: "quiet", cls: "wait", word: "quiet" };
  }
  if (state === "latched") {
    return { form: "latched", cls: "move", word: "latched" };
  }
  return { form: "firing", cls: "move", word: "firing" };
}
// The points' homes, built from the feed — scattered
// through the flow (GR #1343, stage 3 of #1336; the
// Author's correction of 2026-12-19 05:05 CST: "your
// triggers (boards and whatever) are still in a vertical
// list on the right side of the screen. They should be
// scattered throughout the rest of the graph where they
// logically belong"). Batch B (#1270) placed the
// triggers by function as taxonomy: two family branches,
// Boards and Staffing, their heads standing as the
// graph's last blocks. The correction reads placement
// by function as placement in the flow — the branches
// dissolve, no head stands over any point, and each
// point stands at the place whose work it touches, so
// the scene's geography carries the same routing fact
// the points' classes state:
// - each repo's webhook stands in its own desk's place,
//   beside the workers whose board it is: a repo's board
//   events arrive for the desk that works the repo, and
//   nowhere else (the desk's repo is REPO_DESKS read in
//   inverse);
// - the assigner stands in the GameRight desk's place:
//   it fires on landings in that pool alone and computes
//   that pool's next assignment (TRIG_DESK_KEYS);
// - the queue poller stands in the GPU lane's own
//   column, behind the staged work (#1270's placement,
//   kept): the queue it reads is the lane's own feeder;
// - the boards' round trip stands as a chain of the
//   chain's own (GR #1461): the board-event router
//   (carrying board events onward to the seat holding
//   the work), the router timers (the router family's
//   own engine, standing with its family because
//   nothing runs it anywhere else), and the board
//   reconciler (its flags land in the journal; a reconcile
//   act still records on the board).
//   The three serve every board and every desk alike,
//   so their place is the chain itself, beside the
//   journal every board's events land in — the
//   spanning is the placement's reason, named here
//   rather than hidden in a branch, and the dealing
//   scatters the chain among the desks' blocks as it
//   deals every block;
// - the wake chain stands as a chain of the chain's
//   own: the emit route (the lifecycle enters the
//   journal by it), the Postgres notices each entry
//   raises, the staffing listener each notice wakes,
//   and the staffing runner. The listener runs the
//   cycle in-process; the runner stays in this chain
//   as the cycle's standing place, and the evaluation
//   that reads it stands in the component chain;
// - the runtime's readers stand as a chain of the
//   chain's own: the runtime poller and the script
//   reader (both publish into the journal), the safety
//   pass that rides the
//   reader's cycle, the activity poller reading the
//   same runtime, and the chain's keepers — the warden
//   that relaunches the reader, the boot recovery
//   that restores the units the chain runs as;
// - the standing components the triggers above do not
//   already name (GR #1560) stand as two chains of the
//   chain's own, split so neither runs taller than the
//   runtime's chain: the store, the serve, the webhook
//   ingress, the two doors, and the GitHub access; then
//   the staffing evaluation, the board router, the
//   wiring consumer, the deployment updater, the wake
//   delivery, and the signal page. The abolished names
//   — the staffing consumer, the inbox of record, the
//   per-desk wake hooks — are not drawn; their
//   successors in the registry are;
// - the Author's facepalm is not a point (#1488, the
//   census row and the root key retired with #1566):
//   no trigger entry, no layer entry, no connection.
//   Livestream mode renders the marker as part of
//   that mode; with the mode off it stands nowhere.
// - the journal stands as the chain's own point (GR
//   #1515): it is the record every point's firing
//   lands in — the chain's sink, presupposed by every
//   "journal only" route the census names. Every
//   desk's work reaches it alike, so its place is the
//   chain itself, as the boards' round trip stands
//   unparented for the same reason;
// A point homed in a desk stands when its desk stands —
// the desk is its home, as the lane is the queue
// poller's — and the panel's census carries every
// trigger in every render, homed or not. Every point
// stands at the workers' depth, as the points always
// have; a home stands at its own. Within a chain the
// points stand in the order above — the chain's own
// order, the story the geography tells; the panel cards
// keep the census order, as the record's form. Each
// point carries its row, its last firing, and
// its scene state, so the drawing, the state read, and
// the flyout all read one record. In the domain life the
// rows are the standing table's and the points stand as
// the table's own chain (standingTriggerPoints, GR
// #1860); the homes and chains stated here are the
// journal lives' geography.
const TRIG_CHAINS = [
  ["router-listen", "router-timers", "board-reconciler",
    "figure-reconciler"],
  ["emit-route", "postgres-notify", "staffing-listener",
    "staffing-runner"],
  ["runtime-poller", "script-reader", "safety-pass",
    "activity-poller", "warden", "boot-recovery"],
  ["journal-store", "signal-serve", "github-webhook",
    "emit-door", "publish-door", "github-access-token"],
  ["staffing-evaluation", "board-router", "wiring-consumer",
    "deployment-updater", "wake-delivery", "signal-page"]
];
// The points homed in a desk beyond its repo's webhook,
// keyed by the desk's repo (REPO_DESKS names the desk
// from the repo): the assigner in the GameRight pool's
// desk.
const TRIG_DESK_KEYS = { "GameRight": ["assigner"] };
const TRIG_ROOT_KEYS = [];
const LANE_TRIGGER_KEYS = ["queue-poller"];
function triggerPoint(row, ev, now) {
  const f = triggerFiring(row, ev);
  const scene = triggerSceneState(row, f, now);
  return { id: "trigger:" + row.key +
      (row.repo ? ":" + row.repo : ""),
    kind: "trigger", label: row.name, style: TRIG_STYLE,
    desk: null, trig: { row, f, scene }, children: [] };
}
function censusPoints(match, ev, now) {
  const out = [];
  for (const row of triggerRows()) {
    if (match(row)) out.push(triggerPoint(row, ev, now));
  }
  return out;
}
// The points homed in one desk (buildTree's desk loop):
// the desk's own repo's webhook, and the desk's extra
// keys (TRIG_DESK_KEYS). A desk no repo names — a desk
// of the house's own, like Marketing — homes none.
function deskTriggerPoints(deskName, events, now) {
  const ev = currentEvidence || triggerEvidence(events || []);
  let repo = null;
  for (const r of Object.keys(REPO_DESKS)) {
    if (REPO_DESKS[r] === deskName) repo = r;
  }
  const extra = repo ? (TRIG_DESK_KEYS[repo] || []) : [];
  return censusPoints(row =>
    (row.key === "webhook" && row.repo === repo) ||
    extra.includes(row.key), ev, now);
}
// The chains off the root: each chain's points parented
// one to the next in the chain's stated order, so the
// layout chains them as it chains the lane's points and
// the dealing takes each chain as one block among the
// desks. Returns the chains' head points.
function triggerChains(events, now) {
  const ev = currentEvidence || triggerEvidence(events || []);
  const byKey = new Map();
  for (const row of triggerRows()) {
    if (!byKey.has(row.key)) byKey.set(row.key, []);
    byKey.get(row.key).push(row);
  }
  return TRIG_CHAINS.map(keys => {
    let head = null, tail = null;
    for (const key of keys) {
      for (const row of byKey.get(key) || []) {
        const n = triggerPoint(row, ev, now);
        if (!head) head = n;
        if (tail) tail.children.push(n);
        tail = n;
      }
    }
    return head;
  }).filter(Boolean);
}
// The journal's point (GR #1515): the chain's sink drawn
// as a point of the chain — the destination the census's
// "journal only" routes name, standing in the scene at
// last. Its face is its intake, folded from the feed
// (journalEvidence) or read from the state record
// (stateJournal) — one fold's output under either life,
// carried on the point as the trigger points carry
// their rows.
const JOURNAL_STYLE = { h: 40, s: 25, l: 58 };
function journalPoint() {
  return { id: "journal", kind: "journal", label: "Journal",
    style: JOURNAL_STYLE,
    journal: currentJournal || { total: 0, lastHour: 0,
      latest: null, kinds: [] },
    desk: null, children: [] };
}
// The points that stand off the root alone (TRIG_ROOT_KEYS).
function rootTriggerPoints(events, now) {
  const ev = currentEvidence || triggerEvidence(events || []);
  return censusPoints(row => TRIG_ROOT_KEYS.includes(row.key),
    ev, now);
}
function laneTriggerPoints(events, now) {
  const ev = currentEvidence || triggerEvidence(events || []);
  const out = [];
  for (const row of triggerRows()) {
    if (!LANE_TRIGGER_KEYS.includes(row.key)) continue;
    out.push(triggerPoint(row, ev, now));
  }
  return out;
}
// The standing table's points (GR #1860): in the domain
// life the scene's trigger points derive from the served
// document's rows, as the counter and the panel do — the
// census's homes and chains are journal-era geography (a
// desk's webhook, the lane's poller, the chains' stated
// order) with no standing-table counterpart, and no
// geography is invented for the rows here. The rows stand
// as one chain of the chain's own off the root, in the
// table's order — the form the journal point stands down
// from in this life (GR #1818): the chain terminates at
// the layer's own rows. Each point's state is its row's
// own fold (standingFiring, through triggerPoint), so a
// point and its panel card state the same standing.
function standingTriggerPoints(events, now) {
  const ev = currentEvidence || triggerEvidence(events || []);
  let head = null, tail = null;
  for (const row of triggerRows()) {
    const n = triggerPoint(row, ev, now);
    if (!head) head = n;
    if (tail) tail.children.push(n);
    tail = n;
  }
  return head ? [head] : [];
}
// The board views' derivations (GR #1351, restored from
// the page's own history — the interim page's sections
// before the #1207 rebuild, re-derived over the fold's
// items): Open issues — the journal's items standing
// open whose kind is issue, newest work movement first;
// Recently closed — terminal items whose last work
// movement stands within the hour (the retired Landed in
// the last hour, under the Author's name for the view);
// Waiting — the retired section whole, in the fold's
// own terms: an item no worker holds (the desk an item
// carries is its home desk, not a holder) whose standing
// is a wait or a block, or whose latest movement is an
// issue's opening or reopening, oldest first; Latest —
// every item with a work movement, newest first, each
// standing by its latest movement's plain line where the
// record carries one. Directions are never work
// movements here, as everywhere on the page: an item
// whose movements are directions alone stands in none of
// these views. An item's workLatest is its latest work
// event; its moment is the event's own time.
function boardViews(folded, now) {
  const wl = (i) => i.workLatest
    ? tsMs(i.workLatest.occurred_at) : 0;
  const open = [], closed = [], waiting = [], latest = [];
  if (folded) {
    for (const item of folded.items.values()) {
      const lt = item.latest
        ? normType(item.latest.type) : "";
      if (item.kind === "issue" && itemOpen(item)) {
        open.push(item);
      }
      if (stateClass(item) === "terminal" && wl(item) > 0 &&
          now - wl(item) <= 3600000) {
        closed.push(item);
      }
      if (item.workLatest) latest.push(item);
      const opened = lt === "issue opened" ||
        lt === "issue reopened";
      if (!item.worker &&
          (stateClass(item) === "wait" ||
           stateClass(item) === "blocked" || opened)) {
        waiting.push(item);
      }
    }
  }
  open.sort((a, b) => wl(b) - wl(a));
  closed.sort((a, b) => wl(b) - wl(a));
  waiting.sort((a, b) => wl(a) - wl(b));
  latest.sort((a, b) => wl(b) - wl(a));
  return { open, closed, waiting, latest };
}
// One board line: the item's reference, its title, and
// its standing in plain words with its moment and its
// desk — the tiles' vocabulary, carried to the views.
// The Latest view's line is the item's own plain line
// where the record carries one (the movement's stated
// line), else the same standing form.
function boardLineFor(item, now, plainLine) {
  const li = el("li", "bline");
  const ref = el("span", "bref");
  ref.appendChild(refLink(
    { number: item.number, url: item.url }));
  li.appendChild(ref);
  li.appendChild(el("span", "btitle",
    item.title || kindName(item.kind)));
  let meta;
  if (plainLine && item.line) {
    meta = item.line;
  } else {
    meta = stateWord(item.latest.type) + " · " +
      ago(item.latest.occurred_at, now);
    if (item.desk) meta += " · " + item.desk;
  }
  li.appendChild(el("span", "bmeta", meta));
  return li;
}
// The Board panel's render: its monitors standing as
// cards — name and count each — and the selected
// monitor's lines under them, capped as their historical
// derivations capped them (Recently closed at eight with
// its more-line, Waiting at twelve with its, Latest at
// ten standing silent past the cap, Open issues standing
// whole in the panel's scroll). Working now is not among
// them: it stands as the work in hand, in the Work panel.
function renderBoard(feed, folded, now) {
  // The prepared life (GR #1732): while a prepared answer
  // stands, the Board binds it directly — the views over
  // the folded items do not run.
  if (preparedRecord) { renderBoardPrepared(now); return; }
  const views = boardViews(folded, now);
  const row = document.getElementById("boardrow");
  const cards = [];
  for (const mon of BOARD_MONITORS) {
    const isSel = selectedBoard === mon.key;
    const sec = el("section", "monitor" +
      (isSel ? " selected" : "") +
      (panelKey === "board" && panelStage === 2 && isSel
        ? " expanded" : ""));
    sec.dataset.monitor = mon.key;
    const head = el("div", "mhead");
    const stat = el("span", "mstat" +
      (views[mon.key].length === 0 ? " idle" : ""));
    stat.dataset.monitor = mon.key;
    stat.style.setProperty("--mc", mon.hue);
    stat.appendChild(el("span", "mname", mon.name));
    stat.appendChild(el("b", "mcount",
      String(views[mon.key].length)));
    head.appendChild(stat);
    sec.appendChild(head);
    sec.addEventListener("click", () => boardTap(mon.key));
    cards.push(sec);
  }
  row.replaceChildren(...cards);
  const slot = document.getElementById("boardslot");
  const list = views[selectedBoard];
  const caps = { open: Infinity, closed: 8, waiting: 12,
    latest: 10 };
  const cap = caps[selectedBoard];
  const empties = {
    open: "No open issues stand in the journal's window.",
    closed: "Nothing closed in the last hour.",
    waiting: "Nothing is waiting.",
    latest: "No movements stand in the window."
  };
  const children = [];
  if (!list.length) {
    children.push(el("div", "bempty", empties[selectedBoard]));
  } else {
    const ul = el("ul", "blines");
    for (const item of list.slice(0, cap)) {
      ul.appendChild(boardLineFor(item, now,
        selectedBoard === "latest"));
    }
    children.push(ul);
    if (list.length > cap && cap !== Infinity) {
      children.push(el("div", "bmore",
        "+ " + (list.length - cap) + " more"));
    }
  }
  slot.replaceChildren(...children);
}
// A tap on a board monitor: a tap on another moves the
// selection; a tap on the selected expands it (the panel
// stands taller around its lines); a tap on the expanded
// unwinds a stage — the Agents monitors' discipline,
// carried to the Board panel's own monitors.
function boardTap(key) {
  if (panelKey !== "board") return;
  if (key !== selectedBoard) {
    selectedBoard = key;
  } else if (panelStage === 1) {
    panelStage = 2;
    pushStage();
  } else {
    unwindStage();
    return;
  }
  applyPanelState();
  if (lastFeed) render(lastFeed);
}
// The strip's widgets (GR #1351): one per panel, each
// differentiated by its colour styling — the Agents
// widget widest, its face the selected monitor's widget
// (its name and count over its own trace, in its colour;
// the writeup's heart monitors, a reading inactive and
// flat when there is nothing to monitor); the others
// carry their name and their panel's headline count —
// the work in hand's workers, the open issues standing,
// the standing triggers. A widget's tap is the panel act
// (widgetTap): it opens its panel, and while its panel
// stands the tap is Back.
function renderWidgets(values, series, folded, now) {
  const wrap = document.getElementById("monitorwidgets");
  const views = boardViews(folded, now);
  // The prepared life (GR #1732): the Work and Board
  // widgets' counts bind the prepared document's own
  // extents while a prepared answer stands — never the
  // fold's (the GR #1704 specimen's cure on this path).
  const prep = preparedCounts();
  const widgets = [];
  for (const p of PANELS) {
    const b = el("button", "mwidget" +
      (p.key === "agents" ? " face" : ""));
    b.type = "button";
    b.dataset.panel = p.key;
    b.setAttribute("aria-label", p.name + " panel");
    let label = p.name, count = null, hue = p.hue;
    if (p.key === "agents") {
      const mon = monitorOf(selectedMonitor);
      label = mon.name;
      count = values[mon.key];
      hue = mon.hue;
      b.dataset.identity = "agents:" + mon.key;
    } else if (p.key === "work") {
      count = prep ? prep.workers : values.workers;
      b.dataset.identity = "work";
    } else if (p.key === "board") {
      count = prep ? prep.open : views.open.length;
      b.dataset.identity = "board";
    } else {
      // The triggers' number is the standing rows' count
      // (GR #1860): the table's own extent in the domain
      // life, the census's in the journal lives — the
      // same rows the panel states, read through the one
      // accessor, so the number and the panel agree by
      // construction.
      count = triggerRows().length;
      b.dataset.identity = "triggers";
    }
    b.style.setProperty("--mc", hue);
    if (count === null || count === 0) {
      b.classList.add("idle");
    }
    b.appendChild(el("span", "mwname", label));
    b.appendChild(el("span", "mwcount",
      count === null ? "—" : String(count)));
    if (p.key === "agents") {
      const mini = el("span", "mchart");
      mini.appendChild(chartSvg(series,
        monitorOf(selectedMonitor)));
      b.appendChild(mini);
    }
    const key = p.key;
    b.addEventListener("click", () => widgetTap(key));
    widgets.push(b);
  }
  wrap.replaceChildren(...widgets);
}
// The monitors' render (GR #1351): the strip's widgets,
// the Agents panel's three independent monitors — each
// with its counter and its own chart, the selected one
// marked, the expanded one carrying its labels and scrub
// — the Board panel's restored views, and the movement
// figures housed in the Agents panel under the monitors
// (#1165's corrected form, carried into the derivation) —
// rates the journal states from its own events, each
// figure labelled in plain words with its window (the
// window is stated at movementFigures). An empty journal
// states no figures — the row stands hidden rather than
// zeroed.
function renderMonitors(events, feed, now, counts, folded) {
  if (typeof feed.viewers === "number") {
    const at = tsMs(feed.served_at) || now;
    const last = viewerSamples[viewerSamples.length - 1];
    if (last && last.at === at) last.v = feed.viewers;
    else viewerSamples.push({ at, v: feed.viewers });
  }
  const values = {
    users: typeof feed.viewers === "number" ? feed.viewers : null,
    desks: counts.desks,
    workers: counts.workers
  };
  const series = monitorSeries(events, feed);
  renderWidgets(values, series, folded, now);
  document.getElementById("monitorsrow").replaceChildren(
    ...MONITORS.map(mon =>
      monitorCard(mon, values, series, folded, feed)));
  renderBoard(feed, folded, now);
  const figstrip = document.getElementById("figstrip");
  const figures = feed.state
    ? stateFigures(feed.state.figures, feed.state.windowEvents)
    : movementFigures(events, now);
  figstrip.hidden = figures.length === 0;
  figstrip.replaceChildren(...figures.map(f =>
    widget(f.label, f.value, f.hue)));
  renderTriggers(feed);
  applyPanelState();
}

// The work-in-hand tiles (the Author's witness finding,
// item 11 on #1219: "make sure the issue/pr tiles are
// accessible from one of those bottom menu things"). The
// derivation stands on the issue's face: the tiles live in
// the panel as their own section — after the figures,
// before the triggers slot, whose last place §6.6 fixes —
// one tile per standing worker, carrying the worker's item
// in hand (its number and title), its head PR's state in
// words with the node's own mark class (prMarkClass — the
// same state the scene's disc shows), and the worker's
// name and desk. A tap opens the worker's flyout — the
// same detail the scene's tap on that worker opens — so
// the detail is reachable without returning to the scene.
// Rendered from the laid-out nodes (nodeById stands by the
// time render calls this, after the tree), so a tile and
// its node can never disagree about the work.
function renderTiles(now) {
  // The prepared life (GR #1732): while a prepared answer
  // stands, the Work panel binds it directly — the tiles'
  // fold-derived form does not run.
  if (preparedRecord) { renderWorkPrepared(now); return; }
  const slot = document.getElementById("tilesslot");
  const workers = [];
  for (const n of nodeById.values()) {
    if (n.kind === "worker") workers.push(n);
  }
  const head = el("div", "tileshead", "The work in hand");
  if (!workers.length) {
    slot.replaceChildren(head,
      el("div", "tilesempty", "No work in hand."));
    return;
  }
  const tiles = el("div", "tiles");
  for (const n of workers) {
    const item = (n.w.items || []).find(i => i.kind === "issue") ||
      (n.w.items || [])[0] || null;
    const pr = (n.prs || [])[0] || null;
    const tile = el("button", "tile");
    tile.type = "button";
    tile.style.setProperty("--wc", edgeColour(n));
    tile.appendChild(el("span", "tdot"));
    const main = el("span", "tmain");
    const ref = item ? itemLabel(item) : n.w.name;
    main.appendChild(el("span", "tref", ref));
    if (item && item.title && item.number != null) {
      main.appendChild(el("span", "ttitle", item.title));
    }
    main.appendChild(el("span", "tby",
      n.w.name + " · " + n.desk.name));
    tile.appendChild(main);
    const chipText = !pr ? "No PR yet" :
      "PR #" + pr.number + " · " + (pr.prState || "in review");
    tile.appendChild(el("span",
      "tchip " + prMarkClass(pr), chipText));
    tile.addEventListener("click", () => showPanel(n, now));
    tiles.appendChild(tile);
  }
  slot.replaceChildren(head, tiles);
}


function firingClause() {
  const fired = (currentEvidence && currentEvidence.fired) || [];
  let best = 0;
  for (const f of fired) {
    const ms = tsMs(f.at);
    if (ms > best) best = ms;
  }
  if (!best) return "no firing recorded";
  return "last firing " + fmtDay.format(best);
}
function noteFace(text) {
  const feedline = document.getElementById("feedline");
  feedline.textContent = text;
  if (livenessLog[livenessLog.length - 1] !== text) livenessLog.push(text);
}
function showReconnecting() {
  reconnecting = true;
  noteFace("Reconnecting");
  const stale = document.getElementById("stale");
  stale.hidden = false;
  stale.textContent = "Reconnecting";
  setStatusDot("stale");
}
function clearReconnecting() {
  reconnecting = false;
  reconnectFlight = false;
}
// Quiet, behind, or reconnecting (GR #1493). The numbers
// are the ones the load already holds: the last firing
// from the evidence, the gap between the journal's mark
// and the seq this page has applied. A gap of zero with
// a fresh serve reads quiet and names the last firing.
// A gap reads as a fault and never as quiet. A stale
// serve is the reconnect (#1511): the face says
// reconnecting until a current answer is applied, and
// the dot stays the one circle, yellow.
function paintLiveness(feed, now) {
  const stale = document.getElementById("stale");
  if (feed.domain) {
    // The domain life (GR #1818): no journal stands behind
    // this viewing, so the journal's marks cannot speak for
    // it — liveness is the document's own freshness: the
    // newest answer's served moment, kept by the prepared
    // poll whether the answer moved the generation or not.
    // A serving older than the stale bar reads as the
    // reconnect it is; the poll's next answer clears it.
    if (reconnecting) {
      showReconnecting();
      return;
    }
    const freshest = Math.max(tsMs(feed.served_at) || 0,
      tsMs(domainServedAt) || 0);
    if (freshest && now - freshest > STALE_MS) {
      showReconnecting();
      return;
    }
    noteFace("Live · " + firingClause() + " · gap 0");
    stale.hidden = true;
    setStatusDot("live");
    return;
  }
  const events = feed.events || [];
  const hasJournal = feed.state
    ? (feed.state.windowEvents || 0) > 0
    : events.length > 0;
  if (!hasJournal) {
    noteFace("The journal is empty — no movements recorded yet.");
    stale.hidden = true;
    setStatusDot("");
    return;
  }
  // The legacy life consumes the feed it was handed.
  // The state life keeps the marks the answers set, so
  // a specimen can move the mark and render again.
  if (!feed.state) {
    let mark = 0;
    for (const e of events) {
      if (typeof e.seq === "number" && e.seq > mark) mark = e.seq;
    }
    journalMark = mark;
    consumedSeq = mark;
  }
  if (reconnecting) {
    showReconnecting();
    return;
  }
  const gap = Math.max(0, (journalMark || 0) - (consumedSeq || 0));
  const clause = firingClause();
  const age = feed.served_at ? now - tsMs(feed.served_at) : 0;
  if (gap > 0) {
    const fault = "Behind · gap " + gap + " · " + clause;
    noteFace(fault);
    stale.hidden = false;
    stale.textContent = fault;
    setStatusDot("behind");
    return;
  }
  if (feed.served_at && age > STALE_MS) {
    showReconnecting();
    if (reconnectForServed !== String(feed.served_at)) {
      reconnectForServed = String(feed.served_at);
      beginReconnect();
    }
    return;
  }
  noteFace("Quiet · " + clause + " · gap 0");
  stale.hidden = true;
  setStatusDot("live");
}
function render(feed) {
  lastFeed = feed;
  const now = Date.now();
  renderNow = now;
  const events = (feed.events || []).slice();
  const folded = feed.state ? stateToFold(feed.state) : fold(events);
  // The view scope honored (GR #1323, by GR #1344): a
  // desk the scope does not name does not stand in this
  // drawing — not in the scene, not in the counts below,
  // not in the work-in-hand tiles, and its homed points
  // and convenings go with it. The fold itself is
  // untouched and the record is served whole; the scope
  // narrows the drawing alone. The frame is not
  // desk-scoped: the Orchestrator always stands, and the
  // house's shared machinery — the lane, the chains off
  // the root — stands as it stands.
  if (viewScope) {
    const scoped = new Map();
    for (const [name, d] of folded.desks) {
      if (viewScope.indexOf(name) >= 0) scoped.set(name, d);
    }
    folded.desks = scoped;
  }
  const { items, desks } = folded;
  lastItems = items;
  currentEvidence = feed.state
    ? stateEvidence(feed.state.triggers)
    : triggerEvidence(events);
  currentTriggerRows = (feed.state && feed.state.triggers &&
    feed.state.triggers.rows) || null;
  currentJournal = feed.state
    ? stateJournal(feed.state.journal, feed.state.windowEvents)
    : journalEvidence(events, feed.journalTotal);
  paintLiveness(feed, now);
  // Desk-level in-hand work: items a desk owns that no worker
  // holds — a PR in review on the desk's repo, an issue its
  // movement opened. They stand in the desk's panel, so a desk
  // whose work arrives as GitHub movement does not read idle
  // while it works (#951: the third movement kind). Items no
  // desk owns stand under the null key — the Orchestrator's
  // own place (deskItemsOf). Built before the monitors: the
  // work count reads desks standing with work in hand
  // (deskHasWork) — the empty state's measure, kept apart
  // from the drawing's standing, which is the population's
  // (GR #1436).
  const deskItems = deskItemsOf(items);
  let workDesks = 0;
  for (const d of desks.values()) {
    if (deskHasWork(d, deskItems.get(d.name))) workDesks += 1;
  }
  // Counters — the monitors (§6.2). In the state life the
  // figures are the served record's own counts — the fold's
  // figures, carried whole in every state answer and
  // refreshed whole by every patch — read, never re-derived
  // (GR #1478). The page's subjects are a reconstruction of
  // the state: a bounded slice at the first paint, a patch
  // accumulation after it. A figure re-counted from the
  // reconstruction reads the reconstruction, and its gaps
  // moved the headline — 2 over a state counting 13 — while
  // the state's count stood in the same record, unread. The
  // count the record carries is the desk workers alone
  // (GR #1365), the stale aging applied over it: the same
  // figure /state serves, by construction. Two lives keep a
  // derivation, honestly: a view scope standing (GR #1323) —
  // the figure is the scope's own, counted over the scoped
  // drawing it headlines, a count no served figure carries;
  // and the legacy life, where the page's own fold is the
  // only state there is. Both count seats with work in hand
  // — the open set, the only workers on the page: a finished
  // worker dissolved into the work it did and stands nowhere
  // here (#951, as corrected by the Author). A job holder's
  // standing is machinery, not a seat, and a stale worker —
  // aged out by its silence — stands in the graph aged, not
  // in the count as running.
  const servedCounts = (!viewScope && feed.state &&
    feed.state.counts) ? feed.state.counts : null;
  let workerTotal, standingDesks;
  if (servedCounts) {
    workerTotal = servedCounts.workers;
    standingDesks = servedCounts.desks;
  } else {
    workerTotal = 0;
    for (const d of desks.values()) {
      for (const w of d.workers) {
        if (w.open && !w.jobHolder && !w.stale && !w.flagStop) {
          workerTotal += 1;
        }
      }
    }
    standingDesks = desks.size;
  }
  // The monitors: the bar's widgets, the panel the widgets
  // open, and the movement figures housed in the panel. The
  // dock's form and the scene's fit are one surface (§6.10):
  // the monitors render before the tree, so the dock stands
  // in its new state's height when the tree's area is
  // measured against the scene box that remains.
  renderMonitors(events, feed, now,
    { desks: standingDesks, workers: workerTotal }, folded);
  // The tree — the page's main area now.
  renderTree(folded, deskItems, events, now);
  // The panel's tiles render from the laid-out nodes, so
  // they follow the tree (item 11 on #1219).
  renderTiles(now);
  // The empty state follows presence, as the tree does: the
  // house reads empty when no desk stands with work in hand
  // and the channel carries nothing — settled history alone
  // does not people the page.
  const gpu = folded.gpu;
  const sceneEmpty = workDesks === 0 && !gpu.tenant &&
    gpu.staged.length === 0;
  document.getElementById("empty").hidden = !sceneEmpty;
  // The dock's heart monitors go inactive with the empty
  // picture (GR #1335): the counts stay — the population
  // is still nine desks — and the widgets dim, as a
  // monitor with no one to monitor.
  if (document.getElementById("tree").classList
      .contains("empty-scene")) {
    document.querySelectorAll(
      "#monitorwidgets .mwidget, #monitorsrow .mstat")
      .forEach(n => n.classList.add("idle"));
  }

}

// ------------------------------------------------------------------
// The tree (#951). Parentage as stated: the root is the
// Orchestrator (the role, not a product name — the Author's
// ruling, 2026-12-17: "That should be Orchestrator or something
// not Muse specific."); desks hang under it; a desk's
// workers hang under the desk. No event carries a parent beyond
// the desk, so three levels is the honest depth. A worker node
// stands only while its work is in hand (the open set); a
// finish first observed in a render shows the node settled —
// the reference's white core — and from the next render the
// worker is gone — it dissolves into the work it did. A desk
// node stands only while the desk has work in hand (deskStands)
// — the same rule, one level up: settled movement folds away
// and the desk with it, and a desk standing on desk-level work
// alone shows that work on its face. The root's and the desks'
// names stand at their squares. A worker carries two standing
// marks and no more: its little "#NNNN" tag (workerTag — the
// number only, the desk's colour carrying the repo; the plain
// fallback where no reference stands) and its PR/CI indicator
// (ciMark — the state at a glance, no expansion). A worker's
// text beyond the tag does NOT stand (the Author's direction
// of 2026-12-17, superseding the first-paint label form): it
// pops up when an update arrives, travelling from its source
// to the worker (showTravelers) with the message's own content
// (popupTextFor), and it stands in the worker's flyout on a
// tap — the worker's own label where its record carries one,
// else the issue reference its record carries, plainly a
// reference and never dressed as a label, else the plain
// fallback. The panel is a flyout anchored at the tapped node
// (anchorPanel), never a scroll away. Orientation is the
// grouped dealing (layoutTree, GR #1350): the tidy tree
// lays out each place's inside — a desk's workers as a
// chain in their standing order, arranged by the stacking
// law — and the layout then deals the root's children as
// blocks into grouped rows, each block offset vertically
// past the one before it, so the desks stand grouped and
// offset, never in a horizontally aligned line; and the
// whole tree is fitted to its area by a view transform
// (computeFit), so it stands entire on the screen at once
// and the tree never scrolls in either direction. A node's place derives from its
// identity (startThenId, the desks' table order,
// slotMemory), never from arrival or recomputation, so a
// refresh cannot deal the tree out in a new order — and a
// rescale cannot either: the fit transforms the view of the
// places, never the places. And a worker whose work is in hand carries the
// working state (nodeGroup): one named, sustained animation
// for the whole time the work is in hand, on a halo's opacity
// only (the Author's choppiness cure of 2026-12-17) — starts
// and finishes are transitions into and out of it, not the
// only motion on the page. The GPU pipeline stands as its
// own branch off the root (buildTree): the channel, its
// tenant or its rest, and the feeder's staged work behind
// the tenant.
// No verifier node or link is drawn, and the legend carries no
// Verifier entry: the category stands removed until verification
// movement by a distinct actor exists in the journal to earn the
// slot back (the Author's ruling, 2026-12-17: "Take the Verifier
// entry off the legend until something earns it.").
// ------------------------------------------------------------------
const SVGNS = "http://www.w3.org/2000/svg";
function svgEl(tag, attrs) {
  const node = document.createElementNS(SVGNS, tag);
  for (const k in attrs) node.setAttribute(k, attrs[k]);
  return node;
}
// The head's name (GR #1461; the Author's word,
// 2026-12-19: "Orchestrator is a label for an agent
// surface, so it should read as Muse for this house
// and as the correct things for other agent surfaces").
// The root point is this house's agent surface, and it
// reads under the surface's own name — Muse — never
// under the role title. The legend carries that name.
// The depth bar names the writeup's three levels
// (GR #1335): Main Chat, Main Chat plus desks, Main
// Chat plus desks plus workers. Main Chat is this
// house's root desk; the point itself still reads
// Muse. The desk seam is a
// different question and stands as GR #1367 left it:
// the main desk's style row and the journal's retired
// stamps key on the role name still, folding to Main
// Chat (DESK_ALIASES, mainDeskOf).
const SURFACE_NAME = "Muse";
function mainDeskOf(desks) {
  for (const d of desks.values()) {
    if (d.style.label === "Orchestrator") return d;
  }
  return null;
}
// A worker's standing order within its phase band (#951, the
// Author's finding of 2026-12-17: nodes swapped positions
// seemingly at random between refreshes): its start, then
// its id — a place derived from the worker's identity, never
// from when its latest movement happened to land, so a
// refresh cannot deal the tree out in a new order. The bands
// themselves stand in the loop's order above this one
// (#1079: buildTree's visibleWorkers, layoutTree's slot
// walk). The desks stand in their table's order for the
// same reason.
function workerSortStart(w) {
  // The state life carries the read as a field (#1260),
  // computed by the host's fold in this function's own form.
  if (typeof w.sortStart === "number") return w.sortStart;
  let start = null;
  for (const lc of w.lifecycles.values()) {
    if (lc.startedAt && (start === null || lc.startedAt < start)) {
      start = lc.startedAt;
    }
  }
  if (start !== null) return start;
  return w.direct.length ? tsMs(w.direct[0].occurred_at) : 0;
}
function startThenId(a, b) {
  const sa = workerSortStart(a), sb = workerSortStart(b);
  if (sa !== sb) return sa - sb;
  return a.name < b.name ? -1 : a.name > b.name ? 1 : 0;
}
// A desk's open-work accounting: its open workers' states plus
// its own unheld items' standing states — comments state
// neither (#951 D1/D2).
function deskOpenState(d, ownItems) {
  let mv = 0, wt = 0, bk = 0;
  for (const w of d.workers) {
    if (!w.open) continue;
    const st = workerState(w);
    if (st.cls === "move") mv += 1;
    if (st.cls === "wait") wt += 1;
    if (st.cls === "blocked") bk += 1;
  }
  for (const i of ownItems || []) {
    const c = stateClass(i);
    if (c === "move") mv += 1;
    if (c === "wait") wt += 1;
    if (c === "blocked") bk += 1;
  }
  return { mv, wt, bk, open: mv + wt + bk };
}
// An item stands open while its standing state is work in
// hand — moving, waiting, or blocked. A settled item (a
// merged or closed PR, a closed issue, a finished job) is
// history: it stands nowhere on the page, and holds
// nothing up.
function itemOpen(item) {
  const c = stateClass(item);
  return c === "move" || c === "wait" || c === "blocked";
}
// Desk presence is the population's (GR #1436, the
// Author's ruling on #1436's face, superseding #951's
// work-in-hand presence): a desk stands in the tree
// because it exists — the fold carries the house's
// declared desks (HOUSE_DESKS), each standing drawn
// while the house runs, working or not, plus any
// foreign desk standing on its workers' lifecycles
// (GR #1323's automatic presence) — and no other; a
// desk whose last worker finishes stands drawn,
// empty. The workers' rule is untouched: a finished
// worker still dissolves into the work it did. What a
// desk holds in hand is read from its face
// (deskOpenState), never from its standing. The
// repo-to-desk attribution is not in question: repos
// and desks are separated by the naming table
// (REPO_DESKS, the desk table) and that stands; only
// the presence rule changed.
function deskStands(d, ownItems) {
  return true;
}

// A desk standing with work in hand (GR #1436): the
// drawing's question is settled by existence, above; this
// is the work question the empty state and its kin ask —
// a desk counts here on an open worker or an open item it
// holds, and on nothing else.
function deskHasWork(d, ownItems) {
  return (d.workers || []).some(w => w.open) ||
    (ownItems || []).some(itemOpen);
}
// Inactive boards and quiet triggers (GR #1470) take the
// stale worker's form (GR #1365): dimmed, dashed, still
// present. A desk with work in hand never dims (#1436).
// A firing or a work item inside the quiet age stands
// the node full on the next render, and the edge is
// redrawn with it. Root, workers, and the GPU chain
// keep their own forms.
function nodeQuiet(n) {
  if (!n) return false;
  if (n.forceQuiet) return true;
  if (n.kind === "desk") {
    if (deskHasWork(n.desk, n.deskItems)) return false;
    const last = n.desk && n.desk.last;
    if (!last) return true;
    return renderNow - tsMs(last) > QUIET_MS;
  }
  if (n.kind === "trigger") {
    const f = n.trig && n.trig.f;
    if (!f || !f.at) return true;
    return renderNow - tsMs(f.at) > QUIET_MS;
  }
  return false;
}
// An item's short form for a desk's face: the number and the
// short title — the repo rides the desk's colour, as with
// the workers' tags. A queue job's short form is its title,
// the name its own record carries; a job with no title
// names its kind plainly (#1425).
function itemShortForm(item) {
  let s;
  if (item.kind === "job") s = String(item.title || kindName(item.kind));
  else {
    s = "#" + item.number +
      (item.title ? " " + shortTitle(item.title) : "");
  }
  return s.length > 36 ? s.slice(0, 35) + "…" : s;
}
function buildTree(folded, deskItems, settlingKeys, events, now) {
  const { desks } = folded;
  const byId = new Map();
  const mainDesk = mainDeskOf(desks);
  // The root's own face carries the main desk's unheld work
  // and the work no desk owns (deskItemsOf's null key):
  // what needs the Author stands at the Orchestrator's
  // place (§6.3), on its face and in its flyout.
  const rootItems = [
    ...(mainDesk ? (deskItems.get(mainDesk.name) || []) : []),
    ...(deskItems.get(null) || [])];
  const root = { id: "root", kind: "root", label: SURFACE_NAME,
    desk: mainDesk,
    deskItems: rootItems,
    openItems: [], children: [] };
  byId.set(root.id, root);
  function visibleWorkers(d) {
    if (depthLevel < 3) return [];
    // A worker's place in its desk's column reads its door
    // first, then its phase (#1162, composing #1079): the
    // door bands stand in the order the desk dispatched
    // them — a door's place derives from its earliest
    // standing worker's standing order (start, then id),
    // its name breaking a tie — the phase bands stand in
    // the loop's order within a door (Gather nearest the
    // desk, Prove farthest), the standing order holds
    // within a phase, and workers carrying no door stand
    // ungrouped after the named doors. A place still
    // derives from identity, never from arrival. The
    // layout's slot walk reads the same bands (layoutTree).
    const phases = new Map();
    const bandOf = w => {
      const p = phases.get(w.key);
      return p ? PHASE_BAND[p.phase] : PHASE_BAND.implement;
    };
    const standing = d.workers
      .filter(w => (w.open || settlingKeys.has(w.key)) &&
        // The job holders layer (GR #1464): a holder is
        // machinery standing in a worker's place, and its
        // own switch governs it — off, a holder is not
        // drawn as a worker and not drawn at all. The
        // counts' separation is the fold's, untouched:
        // a hidden holder is hidden, not finished.
        (layerOn.holders || !w.jobHolder))
      .map(w => { phases.set(w.key, workerPhase(w, folded.items)); return w; });
    const doorFirstStart = new Map();
    for (const w of standing) {
      const door = workerDoor(w);
      if (!door) continue;
      const s = workerSortStart(w);
      if (!doorFirstStart.has(door) || s < doorFirstStart.get(door)) {
        doorFirstStart.set(door, s);
      }
    }
    const doorOrder = [...doorFirstStart.keys()].sort((a, b) => {
      const sa = doorFirstStart.get(a), sb = doorFirstStart.get(b);
      if (sa !== sb) return sa - sb;
      return a < b ? -1 : a > b ? 1 : 0;
    });
    const doorRank = new Map(doorOrder.map((door, i) => [door, i]));
    const rankOf = w => {
      const door = workerDoor(w);
      return door ? doorRank.get(door) : doorOrder.length;
    };
    return standing
      .sort((a, b) => (rankOf(a) - rankOf(b)) ||
        (bandOf(a) - bandOf(b)) || startThenId(a, b))
      .map(w => {
        const face = workerFace(w);
        const tag = workerTag(w);
        const ph = phases.get(w.key);
        const n = { id: "worker:" + w.key, kind: "worker",
          label: face.label || face.ref || face.name,
          labelKind: face.label ? "label"
            : face.ref ? "ref"
            : face.name === "Worker" ? "plain" : "label",
          tag, tagText: tag,
          prs: workerPrs(w, folded.items),
          phase: ph ? ph.phase : "",
          phaseSource: ph ? ph.source : "",
          door: workerDoor(w),
          doorRank: rankOf(w),
          w, desk: d,
          settling: settlingKeys.has(w.key) && !w.open,
          children: [] };
        byId.set(n.id, n);
        return n;
      });
  }
  if (depthLevel >= 2) {
    const ordered = [...desks.values()]
      .filter(d => d !== mainDesk)
      .sort((a, b) => (a.style.ord - b.style.ord) ||
        (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
    // Every desk's standing worker nodes, the
    // Orchestrator's own among them, computed once: the
    // convening read below deals from the same nodes the
    // desks stand with, so a participant is one node in
    // one place, never two.
    const standingNodes = new Map();
    for (const d of ordered) {
      standingNodes.set(d, visibleWorkers(d));
    }
    if (mainDesk) {
      standingNodes.set(mainDesk, visibleWorkers(mainDesk));
    }
    // Convened groupings (GR #1350, stage 2 of #1336;
    // the Author's direction: the layout reimagined "to
    // dynamically accommodate and display something like
    // a Covening" — a session that convenes participants
    // from across desks around a proceeding of its own).
    // The journal names a convening by the shared work:
    // a proceeding — an item that is not a queue job —
    // held open at once by standing workers of two or
    // more desks. While that holding stands, the layout
    // gives the convening a place of its own and the
    // participants stand drawn together under it, in
    // their own desks' colours, the proceeding on its
    // face; when the holding ends, the convening
    // dissolves and the participants stand under their
    // own desks again — the desks' places never depended
    // on it, and read back as they were. The rule is the
    // one rule for every convening the journal can name
    // this way: a Covening is its type case, not a
    // special case in the code.
    const convened = new Set();
    const formations = [];
    if (depthLevel >= 3) {
      const holds = new Map();
      for (const [d, nodes] of standingNodes) {
        for (const n of nodes) {
          for (const [lk, lc] of n.w.lifecycles) {
            if (lc.last !== "worker started" || !lk) continue;
            const item = folded.items.get(lk);
            if (!item || item.kind === "job") continue;
            if (!holds.has(lk)) holds.set(lk, []);
            holds.get(lk).push({ node: n, desk: d,
              at: lc.startedAt || lc.at || 0 });
          }
        }
      }
      const convenings = [];
      for (const [lk, hs] of holds) {
        if (new Set(hs.map(h => h.desk.name)).size < 2) {
          continue;
        }
        convenings.push({ key: lk, item: folded.items.get(lk),
          holds: hs,
          at: Math.min(...hs.map(h => h.at)) });
      }
      convenings.sort((a, b) => (a.at - b.at) ||
        (a.key < b.key ? -1 : a.key > b.key ? 1 : 0));
      for (const cv of convenings) {
        // A worker stands in one place: where it holds
        // more than one convening, the earliest-convened
        // takes it — the convenings stand in that order,
        // and the item key breaks a tie — and it stands
        // in the later ones not at all. A convening left
        // holding fewer than two desks by that dealing
        // does not stand.
        const parts = cv.holds
          .filter(h => !convened.has(h.node.id));
        const partDesks = [...new Map(
          parts.map(h => [h.desk.name, h.desk])).values()]
          .sort((a, b) => (a.style.ord - b.style.ord) ||
            (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
        if (partDesks.length < 2) continue;
        parts.sort((a, b) => startThenId(a.node.w, b.node.w));
        const node = { id: "formation:" + cv.key,
          kind: "formation",
          label: itemShortForm(cv.item), item: cv.item,
          style: FORMATION_STYLE,
          partDesks: partDesks.map(d =>
            ({ name: d.name, label: d.style.label })),
          faceTexts: partDesks.map(d => d.style.label),
          desk: null, deskItems: [], openItems: [],
          children: parts.map(h => h.node) };
        for (const h of parts) convened.add(h.node.id);
        formations.push(node);
      }
    }
    for (const d of ordered) {
      const ownItems = deskItems.get(d.name) || [];
      const vw = (standingNodes.get(d) || [])
        .filter(n => !convened.has(n.id));
      // Presence (deskStands): every desk the fold
      // carries stands, by existence (GR #1436) — the
      // skip below never fires on a population desk; it
      // stands in the form as the rule's own read, so
      // the drawing and the counts state one rule.
      if (!deskStands(d, ownItems) && !vw.length) continue;
      // The desk tier (GR #1818, the truth pass,
      // retiring GR #1464's boards layer): a desk node
      // stands at the workers' depth as the tree's
      // tier, with its workers beneath it — the tier
      // is the tree's structure, not a switchable
      // layer, and no view the tree picture draws
      // re-homes a desk's workers to the root. The
      // desks' depth stands as it stood (GR #1335):
      // at the desks' depth the squares stand
      // childless, and depth still organizes what
      // stands. The desk's homed trigger points stand
      // in their home or not at all (the standing law
      // at TRIG_CHAINS: a point homed in a desk stands
      // when its desk stands).
      const n = { id: "desk:" + d.name, kind: "desk",
        label: d.style.label, desk: d,
        deskItems: ownItems,
        openItems: ownItems.filter(itemOpen),
        children: vw };
      byId.set(n.id, n);
      // The desk's homed trigger points (GR #1343): the
      // desk's own repo's webhook, and its extra keys —
      // the points stand in the desk's place beside its
      // workers, at the workers' depth, as the queue
      // poller stands in the lane's (the homes and their
      // reasons are stated at TRIG_CHAINS). The triggers
      // layer switch governs them as a class (GR #1344):
      // switched off, no point stands in any home. The
      // homes are the census's geography: where the
      // record carries the standing table's rows (GR
      // #1860), no census point homes in a desk — the
      // rows stand as the chain's own, below.
      if (depthLevel >= 3 && layerOn.triggers &&
          !currentTriggerRows) {
        for (const p of deskTriggerPoints(d.name,
            events || [], now || Date.now())) {
          // The point's home, for its drawn link: the
          // layout chains it behind the desk's workers,
          // but its link runs to the desk it serves, as
          // a worker's runs to its desk — never to the
          // worker the layout chained it behind.
          p.home = n;
          byId.set(p.id, p);
          n.children.push(p);
        }
      }
      root.children.push(n);
    }
    for (const f of formations) {
      byId.set(f.id, f);
      root.children.push(f);
    }
    root.openItems = rootItems.filter(itemOpen);
    if (mainDesk) {
      for (const n of (standingNodes.get(mainDesk) || [])) {
        if (!convened.has(n.id)) root.children.push(n);
      }
    }
  }
  // The GPU pipeline's region (#951): the channel is its own
  // branch off the root — not a desk, not a monitor. Its
  // tenant stands first under it (or its rest, or the
  // idle-with-work-waiting defect), and the feeder's staged
  // work stands behind the tenant in the order it queued.
  // The lanes layer switch governs the block as a class
  // (GR #1344): switched off, the lane does not stand and
  // the dealing re-forms without it. The GPU chain's own
  // switch (GR #1464) stands in series with it, separate
  // from the general lanes switch: the chain stands only
  // when both stand, and its own switch is off by
  // default, so a fresh view carries no GPU block.
  if (depthLevel >= 2 && layerOn.lanes && layerOn.gpu) {
    const gst = { h: 262, s: 45, l: 62 };
    const gn = { id: "gpu", kind: "gpu", label: "GPU pipeline",
      style: gst, gpu: folded.gpu, desk: null, children: [] };
    byId.set(gn.id, gn);
    if (depthLevel >= 3) {
      const g = folded.gpu;
      const addGpu = (kind, label, job) => {
        const n = { id: "gpu:" + kind + (job ? ":" + job.id : ""),
          kind, label, style: gst, gpu: g, job: job || null,
          tagText: job ? gpuTag(job) : "",
          desk: null, children: [] };
        byId.set(n.id, n);
        gn.children.push(n);
      };
      if (g.tenant) {
        addGpu("gpu-tenant", g.tenant.title, g.tenant);
      } else if (g.held) {
        addGpu("gpu-held", "Held in the feeder", null);
      } else {
        addGpu("gpu-rest", "At rest", null);
      }
      for (const j of g.staged) addGpu("gpu-staged", j.title, j);
      // The queue poller stands in the lane's own column
      // behind the staged work (#1270's placement): the
      // queue it reads is the lane's feeder, so its point
      // stands where its function lives — a trigger point
      // in the lane's chain, in the triggers' own form.
      // It is a trigger point homed in the lane, so the
      // triggers switch governs it (GR #1344): triggers
      // off leaves the lane standing without its point;
      // lanes off — or the GPU chain's own switch off
      // (GR #1464) — takes the point with its home. The
      // poller's home is census geography likewise (GR
      // #1860): where the record carries the standing
      // rows, the lane stands without a census point.
      if (layerOn.triggers && !currentTriggerRows) {
        for (const p of laneTriggerPoints(events || [], now)) {
          byId.set(p.id, p);
          gn.children.push(p);
        }
      }
    }
    root.children.push(gn);
  }
  // The triggers in the flow (GR #1343): no branch
  // stands over them. The chains and the Author's own
  // point stand as blocks among the desks in the
  // dealing, each point a censused trigger with its
  // state folded from the journal, placed where its
  // function lives (the homes and their reasons are
  // stated at TRIG_CHAINS); the desk-homed points stand
  // in their desks' places (the desk loop above), and
  // the queue poller in the lane's (above). The points
  // stand at the workers' depth, as they always have —
  // below it the scene carries their homes alone. The
  // points are the scene's own nodes: the layout chains
  // them down their chains and the fit takes them as it
  // takes every point, so the graph grows down its area
  // instead of standing short over dark room. The
  // triggers layer switch governs the chains and the
  // root's own point with the rest of the class (GR
  // #1344).
  //
  // The chains, the Author's point and the journal are
  // the chain's own (GR #1461): shared infrastructure
  // every surface uses, attached to the chain — the
  // journal its sink — and not to any surface. They
  // stand in root.children for the dealing alone, each
  // carrying the chainOwn mark, and the layout's place
  // walk draws no lineage line from any of them to the
  // head: their parentage in the layout tree is the
  // dealing's device, never a descent the page draws.
  // A chain's own internal lines stand — each point
  // links from the point before it in its chain, the
  // order the chain itself states.
  if (depthLevel >= 3 && layerOn.triggers) {
    const at = now || Date.now();
    const register = n => {
      byId.set(n.id, n);
      for (const c of n.children) register(c);
    };
    // Where the record carries the standing table's rows
    // (GR #1860), the rows stand as the chain's own in
    // the census chains' place — one chain in the table's
    // order, stated at standingTriggerPoints — and no
    // census chain or root point stands beside them: one
    // generation of the scene's triggers, never two.
    if (currentTriggerRows) {
      for (const head of standingTriggerPoints(
          events || [], at)) {
        register(head);
        head.chainOwn = true;
        root.children.push(head);
      }
    } else {
      for (const head of triggerChains(events || [], at)) {
        register(head);
        head.chainOwn = true;
        root.children.push(head);
      }
      for (const p of rootTriggerPoints(events || [], at)) {
        byId.set(p.id, p);
        p.chainOwn = true;
        root.children.push(p);
      }
    }
    // The journal's own point (GR #1515) stands with
    // the Author's point as the chain's own (GR #1461):
    // the record every firing lands in, attached to
    // the chain it terminates, homed at no desk and no
    // surface. It stands with the trigger points whose
    // routes it terminates — with the triggers layer
    // off, no journal-routed firing stands to arrive,
    // and the sink stands down with its traffic. In the
    // domain life (GR #1818) no journal stands behind
    // the page at all, and the point stands down with
    // it: the chain terminates at the layer's own rows.
    if (!domainLife) {
      const jn = journalPoint();
      byId.set(jn.id, jn);
      jn.chainOwn = true;
      root.children.push(jn);
    }
  }
  return { root, byId };
}
function nodeState(n) {
  if (n.kind === "gpu") {
    const g = n.gpu;
    if (g.tenant) {
      return gpuClassWord(g.tenant) === "productive"
        ? { cls: "move", word: "working" }
        : { cls: "wait", word: "background" };
    }
    if (g.held) return { cls: "wait", word: "held in the feeder" };
    return { cls: "idle", word: "at rest" };
  }
  if (n.kind === "gpu-tenant") {
    return gpuClassWord(n.job) === "productive"
      ? { cls: "move", word: "working" }
      : { cls: "wait", word: "background" };
  }
  if (n.kind === "gpu-staged") return { cls: "wait", word: "staged" };
  if (n.kind === "gpu-held") {
    return { cls: "wait", word: "held in the feeder" };
  }
  if (n.kind === "gpu-rest") return { cls: "idle", word: "at rest" };
  if (n.kind === "trigger") {
    const sc = n.trig.scene;
    return { cls: sc.cls, word: sc.word };
  }
  if (n.kind === "journal") {
    // The journal's state is its intake's tense (GR
    // #1515): entries landing within the head's trailing
    // hour read as the record receiving; a window with
    // entries but a quiet last hour stands at rest; an
    // empty window has taken nothing yet.
    const j = n.journal;
    if (!j || !j.total) {
      return { cls: "idle", word: "no entries yet" };
    }
    if (j.lastHour > 0) return { cls: "move", word: "receiving" };
    return { cls: "idle", word: "at rest" };
  }
  if (n.kind === "worker") {
    if (!n.w.open) return { cls: "idle", word: "finished" };
    return workerState(n.w);
  }
  if (n.kind === "formation") {
    // A convening reads its participants as a desk reads
    // its workers (GR #1350): blocked first, then moving,
    // then waiting — the convening's state is its
    // people's, and its word names the convening itself.
    let mv = 0, wt = 0, bk = 0;
    for (const c of n.children) {
      if (c.kind !== "worker") continue;
      const st = workerState(c.w);
      if (st.cls === "move") mv += 1;
      if (st.cls === "wait") wt += 1;
      if (st.cls === "blocked") bk += 1;
    }
    if (bk) return { cls: "blocked", word: "blocked" };
    if (mv) return { cls: "move", word: "convened" };
    if (wt) return { cls: "wait", word: "waiting" };
    return { cls: "idle", word: "convened" };
  }
  const d = n.desk;
  if (!d) return { cls: "idle", word: "no signal yet" };
  const os = deskOpenState(d, n.deskItems);
  if (os.bk) return { cls: "blocked", word: "blocked", os };
  if (os.mv) return { cls: "move", word: "working", os };
  if (os.wt) return { cls: "wait", word: "waiting", os };
  return { cls: "idle", word: "nothing in hand", os };
}
const SLOT_W = 104, TOP_PAD = 30,
  SIDE_PAD = 16, LABEL_CHARS = 16;
// The vertical pitches of the columns form, by the pair they
// join: the root's drop to its row, a desk's drop to its
// first worker (the desk's square, its name beneath it, and
// its face lines stand in it), and a worker's pitch down its
// column. The GPU lane shares them (GR #1344): its head
// drops to its first point by the desks' drop, and its
// points pitch by the shared pitch within their stacking's
// rows — the lane's private pitch set (GPU_DROP,
// GPU_TENANT_DROP, GPU_ROW_PITCH) is retired, its wrapped
// labels standing in the points' own extents as the
// triggers' do.
const ROOT_DROP = 92, DESK_DROP = 100, ROW_PITCH = 46,
  COL_PAD = 10;
// The grouped dealing's measures (GR #1350): the air a
// block's dealing leaves between two blocks standing side
// by side, the gap between one dealing row and the next,
// and the vertical offset each block in a row takes past
// the one before it — half a desk's drop, so a row's
// blocks read as a grouping at stepped heights, never as
// a line of tops.
const BLOCK_PAD = 28, BLOCK_ROW_GAP = 44, BLOCK_STAGGER = 50;
// A trigger point's pitch down its chain (#1270): the
// point carries its name and, under it, its routing class
// in its own line — the label stands taller than the
// lane's, and the pitch gives it its room.
const TRIG_ROW_PITCH = 76;
// A door band's label stands in layout room of its own at
// the band's head (#1162): the drop into a band's first
// standing worker grows by this much, and the label stands
// in the room it makes. The room is layout, not drawing —
// it stands at every scale, and only the label's text
// thins in the fit's order (detailFor).
const DOOR_LABEL_DROP = 18;
// The stacking law (#1177, the Author's rendering of
// 2026-12-18 — eleven panels, counts 1–11, measured off
// the drawing by the batch seat and recorded on the
// issue's face): how a group of workers arranges in its
// place. A group is one band of the standing composition
// (door first, then phase — the banded sequence slotify
// deals): the law governs the arrangement inside the
// group, never its membership or its order, which the
// composition states. The rows for a count, top-down:
// balanced rows at the drawn widths for 3–9 (width 2
// through 6, width 3 for 7–9 — rows descending, differing
// by at most one), the taper at 10 and the taper with
// its last row doubled at 11, both standing as drawn.
// Every row is centered on the column's axis — the
// drawing's horizontal law, exact under measurement.
// Counts past 11 extend provisionally (named on the
// issue's face, a question routed with the measurements):
// the width steps up as the families grow, rows balanced
// descending as in the 7–9 family. A group steps across
// by the page's slot measure and down by its worker pitch.
const STACK_STEP = SLOT_W;
// The lane's stacking step (GR #1344): a lane point's
// centred name runs wider than a worker's halo — its
// extent is the triggers' measure (62 a side) — so the
// lane's rows step by the labels' own measure, two
// extents and their air. The law's form is the desks'
// own; only the step is the points'.
const LANE_STEP = 128;
function stackRowsFor(count) {
  if (count <= 1) return [1];
  if (count === 2) return [1, 1];
  if (count <= 9) {
    const w = count <= 6 ? 2 : 3;
    const r = Math.ceil(count / w);
    const base = Math.floor(count / r), big = count % r;
    return Array.from({ length: r }, (_, i) => base + (i < big ? 1 : 0));
  }
  if (count === 10) return [4, 3, 2, 1];
  if (count === 11) return [4, 3, 2, 2];
  const w = Math.max(4, Math.ceil(count / 4));
  const r = Math.ceil(count / w);
  const base = Math.floor(count / r), big = count % r;
  return Array.from({ length: r }, (_, i) => base + (i < big ? 1 : 0));
}
// The layout is d3-hierarchy's tidy tree — the established
// library, vendored and pinned in-tree (tools/vendor/
// d3-hierarchy-3.0.1.min.js, inlined by the generator; no CDN,
// the page stays one self-contained file). Everything drawn
// from a place — the shapes, the labels, the pop-ins, the
// settled cores — is the page's own grammar, as is everything
// the place is computed from (the fold, the depth levels, the
// honest states).
//
// Orientation is the grouped dealing (GR #1350, stage 2
// of #1336; the Author's direction of 2026-12-19: "Your
// current desk layout is a horizontally aligned line.
// They should be offset vertically so they can be better
// grouped for visibility."): the desks no longer spread
// in a row under the Orchestrator. The tidy tree still
// lays out every place's inside — a desk's workers
// threaded as a chain in their standing order, arranged
// by the stacking law, so each place's subtree is a
// single leaf path whose places the library deals,
// crossing nothing by construction — and then the
// layout deals the root's children as BLOCKS into
// grouped rows (dealBlocks): each block measured whole
// from its own laid-out subtree, the blocks dealt in
// their standing order into rows of the square-root
// count, each block in a row offset down past the one
// before it by BLOCK_STAGGER, the rows stacked with
// their own gap, and the Orchestrator centred over the
// dealing. No two blocks share a top line, in a row or
// across rows: the offsets only grow in dealing order.
// A desk and its workers read as a place, the places
// read as a house at a glance, and the arrangement is
// computed from what stands — a block arriving or
// dissolving re-deals the rows, and a block that keeps
// its row and its place in it keeps its place. Her
// earlier clarifications stand inside the places,
// untouched: the workers stacked under their own desk
// by the stacking law (#951, #1177, #1219), never every
// worker in one column regardless of desk (the spine
// form her original complaint named), and the chain a
// layout device only — the links the page draws run
// from each worker to its own desk (her witness
// findings, #1219: "You have the workers wired to each
// other instead of their desks"), so a desk reads as
// one body of work hanging from it, every worker wired
// home. The GPU branch stands as a block of its own,
// and a convening (buildTree) stands as a block among
// the desks by the same dealing — no special case in
// the layout for any block's kind.
//
// Within the desk's place, the whole banded sequence
// arranges by the stacking law (#1177, the Author's
// rendering): the sequence takes the drawing's rows for
// its whole count, centered on the desk's axis, and the
// pitch walk drops nothing within a row and one pitch
// into the next row. The law arranges; the composition
// (door, then phase, slots within) decides the order the
// sequence stands in — neither overrides the other.
//
// The room policy is the fit (#951, the Author's finding of
// 2026-12-17: "You had to scroll to see this but somehow
// didn't figure out that's unacceptable.", as corrected by
// her witness findings, #1219): the tree never scrolls, in
// either direction. The layout stands at its own size in
// layout space, and a fit transform (computeFit) scales
// the whole tree — root, desks, workers, the GPU branch —
// into the tree's area on the screen at once, recomputed
// at every render and animated on the transform, the
// compositor's own property, so the smoothness cure
// stands. The fit uses the area whole: it scales up as
// readily as down, and it anchors at the top — the
// Orchestrator stands at the top of the page, and no dead
// screen stands above the scene. Position stability is
// untouched — the fit is a view transform over the layout,
// never a re-layout, so a worker's place survives every
// rescale.
function wrapLabel(text, per) {
  const words = String(text || "").split(/\\s+/).filter(Boolean)
    .map(w => w.length > per ? w.slice(0, per - 1) + "…" : w);
  const lines = [];
  let i = 0;
  while (i < words.length && lines.length < 2) {
    let line = words[i++];
    while (i < words.length &&
        (line + " " + words[i]).length <= per) {
      line += " " + words[i++];
    }
    lines.push(line);
  }
  if (i < words.length && lines.length) {
    const last = lines[lines.length - 1];
    if (!last.endsWith("…")) {
      lines[lines.length - 1] =
        (last.length >= per ? last.slice(0, per - 1) : last) + "…";
    }
  }
  return lines.length ? lines : [""];
}
function layoutTree(root) {
  // Slots stand (#951): a worker keeps the slot it first took
  // for the life of the page. A joiner takes the lowest free
  // slot under its parent or the next at the end; a leaver's
  // slot stands empty in its desk's grid — the grid keeps
  // its shape — rather than dealing every worker after it a
  // new place. Memory of a worker the tree no longer carries
  // is pruned, so its slot frees for a later joiner.
  //
  // The chain is fed the slots banded by door, then phase
  // (#1162, composing #1079): a worker's distance from its
  // desk reads its door first — the dispatch structure's
  // bands, in the order the desk dispatched them — and its
  // GUIP phase within the door's band, so the desk's
  // sequence stands in the loop's order inside each door —
  // Gather nearest the desk, Prove farthest — the slots
  // order the workers within a phase, and workers carrying
  // no door stand ungrouped after the named doors. That
  // composition is where their stability now lives: a
  // worker's place moves when its door or its phase does,
  // and that movement means the line or the step it
  // crossed; within a band nothing re-deals. An empty slot
  // stands in the band of the standing worker above it (or
  // below it, where none stands above), so a gap widens its
  // own band's stretch and no other. The first standing
  // worker of a named door's band carries the band's label
  // (doorHead): the label stands in layout room of its own
  // at the band's head (chainDrop), drawn by that worker's
  // group.
  const presentIds = new Set();
  (function collect(n) {
    if (n.kind === "worker") presentIds.add(n.id);
    for (const c of n.children) collect(c);
  })(root);
  for (const k of [...slotMemory.keys()]) {
    if (!presentIds.has(k)) slotMemory.delete(k);
  }
  (function slotify(n) {
    if (n.kind === "gpu") {
      // The lane's standing work (GR #1344): the tenant,
      // then the staged work in queue order — the lane's
      // sequence, arranged by the stacking law as a
      // desk's workers are arranged in theirs, in the one
      // band, dealt fresh from the standing order at
      // every render (no slots: the lane's points hold no
      // places across folds, as a convening's do not).
      // The queue poller is no part of the sequence: it
      // chains behind the work as a desk's homed points
      // chain behind its workers.
      const points = n.children.filter(
        c => c.kind.indexOf("gpu-") === 0);
      if (points.length) {
        const rows = stackRowsFor(points.length);
        let k = 0;
        rows.forEach((width, r) => {
          for (let c = 0; c < width; c++, k++) {
            points[k].stackCell = "seq:gpu";
            points[k].stackRow = r;
            points[k].stackDx =
              (c - (width - 1) / 2) * LANE_STEP;
          }
        });
        let placed = false;
        const next = [];
        for (const c of n.children) {
          if (c.kind.indexOf("gpu-") === 0) {
            if (!placed) { next.push(...points); placed = true; }
          } else next.push(c);
        }
        n.children = next;
      }
    }
    const workers = n.children.filter(c => c.kind === "worker");
    if (workers.length) {
      // A convening's sequence (GR #1350): the
      // participants stand in their own standing order —
      // start, then id — across the whole formation.
      // Their slots are their desks' places, not the
      // formation's, and their doors and phases are their
      // homes' composition, not its bands: the
      // formation's sequence is dealt fresh from identity
      // at every render, in the one band, under no door's
      // label, and the stacking law below arranges it as
      // it arranges any sequence.
      let entries = null;
      if (n.kind === "formation") {
        entries = [...workers]
          .sort((a, b) => startThenId(a.w, b.w))
          .map((nd, i) => ({ slot: i, node: nd, band: 0 }));
      }
      if (!entries) {
      // A worker's slot is its place in its own desk's
      // band, and the memory keeps it there. A band
      // that is not the worker's home — a convening's
      // band, which gathers workers from across desks
      // into one sequence — deals its slots
      // fresh for the gathering, as a convening's band
      // deals fresh, and writes nothing to the memory:
      // the gathering is a view, and a view does not
      // move a place. (The root's gathering of every
      // desk's workers stood in this form while the
      // boards layer re-homed them there; that form
      // retired with the layer, GR #1818's truth
      // pass, and the root's band now holds the main
      // desk's own workers alone.)
      const slotOf = new Map();
      const used = new Set();
      for (const w of workers) {
        if (slotMemory.has(w.id)) used.add(slotMemory.get(w.id));
      }
      for (const w of workers) {
        const home = n.id !== "root" ||
          !!(n.desk && w.desk === n.desk);
        if (!home) continue;
        if (!slotMemory.has(w.id)) {
          let s = 0;
          while (used.has(s)) s++;
          slotMemory.set(w.id, s);
          used.add(s);
        }
        slotOf.set(w.id, slotMemory.get(w.id));
      }
      for (const w of workers) {
        if (slotOf.has(w.id)) continue;
        let s = 0;
        while (used.has(s)) s++;
        used.add(s);
        slotOf.set(w.id, s);
      }
      const bySlot = new Map(
        workers.map(w => [slotOf.get(w.id), w]));
      const maxSlot = Math.max(...bySlot.keys());
      // The band is composite (#1162): the door's rank
      // within its desk, dealt in eights over the phase
      // band, so a door's whole band stands together and
      // the phases order inside it; the ungrouped rank
      // (buildTree's count of the named doors) stands the
      // door-less after them.
      const bandOfNode = nd => (nd.doorRank || 0) * 8 +
        (PHASE_BAND[nd.phase] !== undefined
          ? PHASE_BAND[nd.phase] : PHASE_BAND.implement);
      entries = [];
      for (let s = 0; s <= maxSlot; s++) {
        const nd = bySlot.get(s);
        entries.push({ slot: s, node: nd || null,
          band: nd ? bandOfNode(nd) : null });
      }
      // An empty slot's band is its neighbours': the nearest
      // standing worker above it, else the nearest below.
      for (let i = 0; i < entries.length; i++) {
        if (entries[i].band !== null) continue;
        let band = null;
        for (let j = i - 1; j >= 0 && band === null; j--) {
          band = entries[j].band;
        }
        for (let j = i + 1; j < entries.length && band === null; j++) {
          band = entries[j].band;
        }
        entries[i].band = band === null ? PHASE_BAND.implement : band;
      }
      // The band sort is stable: within a band the entries
      // stand in slot order, exactly as the slots state.
      entries.sort((a, b) => a.band - b.band);
      // The band's label rides its first standing worker
      // (#1162): the first node of each named door's band
      // is marked its head, and chainDrop gives the place
      // the label's room. An emptied band — slots standing,
      // no worker — draws no label: the label names
      // standing work, and the gap is the desk's, as an
      // empty slot is.
      let prevDoor = null;
      for (const en of entries) {
        if (!en.node) continue;
        const door = en.node.door || "";
        if (door && door !== prevDoor) en.node.doorHead = true;
        prevDoor = door;
      }
      }
      // The stacking (#1177): the desk's whole banded
      // sequence — every entry under the desk, empty slots
      // standing in their band as entries among the
      // workers — takes the drawing's arrangement for its
      // whole count. The composition (door, then phase)
      // decides the order the sequence stands in; the law
      // arranges that whole count into its rows, each row
      // centered on the desk's axis, positions filled in
      // reading order in the sequence's standing order.
      // Every entry in the sequence carries the sequence's
      // own cell — one cell per sequence, never a band's:
      // the pitch walk reads the cell to tell a row's
      // places from the next row's, and a cell shared with
      // another sequence would deal its drops wrong. The
      // arrangement is a place, like the banding: it
      // stands at every scale.
      const rows = stackRowsFor(entries.length);
      let k = 0;
      rows.forEach((width, r) => {
        for (let c = 0; c < width; c++, k++) {
          entries[k].stackCell = "seq:" + (n.id || n.kind || "");
          entries[k].stackRow = r;
          entries[k].stackDx =
            (c - (width - 1) / 2) * STACK_STEP;
        }
      });
      const seq = entries.map(en => {
        const nd = en.node ||
          { placeholder: true, kind: "slot", children: [] };
        nd.stackCell = en.stackCell;
        nd.stackRow = en.stackRow;
        nd.stackDx = en.stackDx;
        return nd;
      });
      let placed = false;
      const next = [];
      for (const c of n.children) {
        if (c.kind === "worker") {
          if (!placed) { next.push(...seq); placed = true; }
        } else next.push(c);
      }
      n.children = next;
    }
    for (const c of n.children) {
      if (!c.placeholder) slotify(c);
    }
  })(root);
  // The places' insides, fed to the tidy tree as chains: a
  // node's worker children (its slot sequence, placeholders
  // among them) parent one to the next in their standing
  // order, so the subtree under a desk — or a convening —
  // is a single leaf path, one slot wide, and the library
  // deals each path's internal places, crossing nothing by
  // construction. The Orchestrator's own workers are a path
  // of their own, the GPU branch likewise (its tenant
  // first, the staged work chained behind it). A desk's
  // homed trigger points chain behind its worker sequence
  // in the same way (GR #1343), and a trigger chain's
  // points parent one to the next. Non-worker children
  // otherwise keep their parentage. The chain is a layout
  // device only: the links the page draws are not the
  // chain — each worker's link runs to its own desk, or
  // to the convening it stands in (the pitch walk collects
  // them so, #1219), and a desk-homed point's link runs to
  // its desk likewise. Where a block stands is the dealing's
  // (dealBlocks, below); the y is the page's pitch walk
  // over the chain (chainDrop), with the block's dealt
  // offset added at its head.
  function toLayout(n) {
    const ln = { data: n, kids: [] };
    let chainTail = null;
    const gpuBranch = n.kind === "gpu" ||
      n.kind.indexOf("gpu-") === 0 ||
      n.kind === "trigger";
    for (const c of n.children) {
      const cl = toLayout(c);
      // A desk's homed trigger points chain behind its
      // worker sequence (GR #1343), as the queue poller
      // chains behind the lane's staged work: the desk's
      // subtree stays the one leaf path it always was, so
      // the desk keeps its axis over its workers and the
      // points stand in its column beneath them. At the
      // root a trigger child is a chain of its own — a
      // block, never a link in the root's worker path.
      if (c.kind === "worker" || c.placeholder || gpuBranch ||
          (c.kind === "trigger" && n.kind !== "root")) {
        if (chainTail) chainTail.kids.push(cl);
        else ln.kids.push(cl);
        chainTail = cl;
      } else {
        ln.kids.push(cl);
        chainTail = null;
      }
    }
    return ln;
  }
  const hierarchy = d3.hierarchy(toLayout(root), d => d.kids);
  hierarchy.each(h => { h.data.data.depth = h.depth; });
  const laid = d3.tree().nodeSize([SLOT_W, ROW_PITCH])(hierarchy);
  // The blocks' dealing (GR #1350): where each of the
  // root's children stands. The tidy tree has dealt every
  // block's inside; the dealing now measures each block
  // whole — its nodes' own extents, a band label's half
  // measured from its head's offset place, its height
  // walked by the pitch drops — and deals the blocks, in
  // their standing order, into rows of the square-root
  // count: side by side by their measured widths with
  // BLOCK_PAD of air (the air the columns' separation
  // used to guarantee after the fact is the dealing's
  // own, by construction), each block offset down past
  // the one before it in its row by BLOCK_STAGGER, the
  // rows stacked with BLOCK_ROW_GAP between them. A
  // block moves as one rigid body: its internal places
  // never re-deal. The Orchestrator centres over the
  // dealt arrangement. Every measure is a function of
  // the standing blocks' extents and order alone, never
  // of arrival, so position stability stands: a block
  // arriving or dissolving re-deals the rows, and a
  // block that keeps its row and its place in it keeps
  // its place.
  (function dealBlocks() {
    const blocks = (laid.children || []).map(head => {
      let l = Infinity, r = -Infinity, b = 0;
      (function measure(h, depth) {
        const n = h.data.data;
        if (!n.placeholder) {
          const dx = n.stackDx || 0;
          let nl = h.x + dx - leftExt(n);
          let nr = h.x + dx + rightExt(n);
          if (n.doorHead) {
            // The band's label stands at its head's own
            // place — centred on the head, not on the
            // desk's axis — so its extent is the label's
            // half measured from the head's offset place.
            const half = doorLabelHalf(n);
            nl = Math.min(nl, h.x + dx - half);
            nr = Math.max(nr, h.x + dx + half);
          }
          if (nl < l) l = nl;
          if (nr > r) r = nr;
          const bot = depth + bottomExt(n);
          if (bot > b) b = bot;
        }
        for (const k of h.children || []) {
          measure(k, depth + chainDrop(n, k.data.data));
        }
      })(head, 0);
      return { head, l, r, w: r - l, h: b, dx: 0, dy: 0 };
    });
    const perRow = Math.max(1,
      Math.ceil(Math.sqrt(blocks.length)));
    let rowTop = 0;
    for (let i = 0; i < blocks.length; i += perRow) {
      const row = blocks.slice(i, i + perRow);
      let cursor = 0, rowH = 0;
      row.forEach((blk, j) => {
        blk.dx = cursor - blk.l;
        blk.dy = rowTop + j * BLOCK_STAGGER;
        cursor += blk.w + BLOCK_PAD;
        rowH = Math.max(rowH, j * BLOCK_STAGGER + blk.h);
      });
      rowTop += rowH + BLOCK_ROW_GAP;
    }
    let totalW = 0;
    for (const blk of blocks) {
      totalW = Math.max(totalW, blk.dx + blk.r);
      (function shiftBlock(h) {
        h.x += blk.dx;
        for (const k of h.children || []) shiftBlock(k);
      })(blk.head);
      blk.head.blockDy = blk.dy;
    }
    laid.x = totalW / 2;
  })();
  // The pitch walk: each node's y is its parent's plus the
  // drop the pair states — and, at a block's head, the
  // block's dealt offset (dealBlocks), so a block's whole
  // inside rides its dealing down by the one amount.
  // Links are collected in the same walk — and they are
  // the lineage, not the chain (her witness findings,
  // #1219): each worker links from its own desk — the
  // nearest standing ancestor that is not itself a
  // worker, a convening standing in that place for the
  // workers convened in it — never from the worker the
  // layout chained it behind; every other standing node
  // links from its nearest standing ancestor, and a
  // placeholder is never a link's end. A desk's links fan
  // from the desk to its workers, through the empty slots
  // standing among them.
  const edges = [];
  (function place(h, y, realParent, deskParent) {
    const n = h.data.data;
    n.x = h.x + (n.stackDx || 0);
    n.y = y;
    if (n.doorHead) n.doorLabelX = n.x;
    let src = realParent;
    let desk = deskParent;
    if (!n.placeholder) {
      // A desk-homed trigger point's link runs to its
      // home (buildTree's p.home), not to the worker the
      // layout chained it behind — the same law as the
      // workers', one family over (GR #1343).
      const from = n.kind === "worker" ? deskParent
        : n.kind === "trigger" && n.home ? n.home
        : realParent;
      // A chain-own point (GR #1461: a chain's head,
      // the Author's point, the journal) draws no
      // lineage line: it stands in the dealing as the
      // chain's own block, attached to the chain, and
      // its layout parentage under the root is the
      // dealing's device — never a descent from the
      // head the page draws. A chain's internal points
      // carry no mark: each links from the point
      // before it, as the chain's order states.
      if (from && !n.chainOwn) edges.push([from, n]);
      src = n;
      if (n.kind !== "worker") desk = n;
    }
    for (const k of h.children || []) {
      place(k, y + chainDrop(n, k.data.data) +
        (k.blockDy || 0), src, desk);
    }
  })(laid, TOP_PAD, null, null);
  // The layout's extent: every standing node's own extent —
  // its shape, its centred name and face lines (a desk's),
  // its tag running right (a worker's), its wrapped label
  // (the GPU branch's) — so nothing the layout stands is
  // clipped by the layout's own edges before the fit is even
  // computed.
  let rawL = Infinity, rawR = -Infinity, rawB = 0;
  laid.each(h => {
    const n = h.data.data;
    if (n.placeholder) return;
    rawL = Math.min(rawL, n.x - leftExt(n));
    rawR = Math.max(rawR, n.x + rightExt(n));
    if (n.doorHead && n.doorLabelX !== undefined) {
      const half = doorLabelHalf(n);
      rawL = Math.min(rawL, n.doorLabelX - half);
      rawR = Math.max(rawR, n.doorLabelX + half);
    }
    rawB = Math.max(rawB, n.y + bottomExt(n));
  });
  const shift = SIDE_PAD - rawL;
  laid.each(h => {
    h.data.data.x += shift;
    if (h.data.data.doorLabelX !== undefined) {
      h.data.data.doorLabelX += shift;
    }
  });
  const width = rawR - rawL + SIDE_PAD * 2;
  const height = rawB + 8;
  return { width, height, edges };
}
// The drop between a node and the next in its chain, by the
// pair's kinds: what stands between the two places — a
// desk's name and face lines, a wrapped label — sets
// the room, and a plain worker's pitch is the tightest.
function chainDrop(p, c) {
  let drop;
  if (p.kind === "root") drop = ROOT_DROP;
  else if (p.kind === "desk" || p.kind === "formation") {
    drop = DESK_DROP;
  }
  // The lane's head drops to its first point by the
  // desks' drop (GR #1344): its square and its name
  // beneath it stand in the room, as a desk's do. Its
  // points pitch by the shared pitch — within their
  // stacking's rows the cell rule below deals the drop,
  // as it deals a desk's workers'.
  else if (p.kind === "gpu") drop = DESK_DROP;
  else if (c.kind === "trigger") drop = TRIG_ROW_PITCH;
  else drop = ROW_PITCH;
  if (p.stackCell !== undefined && c.stackCell !== undefined) {
    // Both ends stand in one worker sequence's stacking
    // (#1177): the drop is the arrangement's — nothing
    // within a row, one pitch into the next row. The cell
    // is the sequence's own: ends from two sequences never
    // share it, so their pair keeps the plain pitch.
    drop = (p.stackCell === c.stackCell &&
      p.stackRow === c.stackRow) ? 0 : ROW_PITCH;
  }
  if (c.doorHead) drop += DOOR_LABEL_DROP;
  return drop;
}
// How far a node's drawing reaches left and right of its
// place, and below it — the layout's extent is computed from
// these, per kind, from the same forms nodeGroup draws.
// A door band's label (#1162): the door's name, wrapped to
// the desk's measure — the same lines nodeGroup draws at
// the band's head, so the extents below and the drawing
// read one form. A band head's label is centred at its
// head's own place, and its half-width counts in the
// extents from that place (the dealing's measure in
// dealBlocks, and the placed extent in layoutTree), so
// the blocks are dealt air for it and the fit never
// clips it.
const DOOR_LABEL_CHARS = 20;
function doorLabelLines(n) {
  return n.doorHead && n.door
    ? wrapLabel(n.door, DOOR_LABEL_CHARS) : [];
}
function doorLabelHalf(n) {
  let half = 0;
  for (const ln of doorLabelLines(n)) {
    half = Math.max(half, ln.length * 3.1);
  }
  return half;
}
function leftExt(n) {
  if (n.kind === "desk" || n.kind === "formation" ||
      n.kind === "gpu") {
    return deskHalf(n);
  }
  // A trigger point's label, measured on the rendered
  // page, runs to 100 units at its widest line — and its
  // routing line (#1270) runs wider, to some 120 units
  // ("reaches the evaluator" at the route line's own
  // size) — the points' extent is the wider measure
  // halved, with margin, not the GPU rows' measure.
  if (n.kind === "trigger") return 62;
  // The journal's lines run to the trigger points'
  // measure: its name and the two intake lines under it.
  if (n.kind === "journal") return 62;
  if (n.kind === "gpu-tenant" || n.kind === "gpu-staged" ||
      n.kind === "gpu-rest" || n.kind === "gpu-held") return 62;
  // A worker's own left reach is its halo; a door band's
  // label stands at its head's place, and both extent
  // passes account it there (the dealing's measure, and
  // the placed extent in layoutTree) — not on the
  // worker's own reach here.
  return 21;
}
function rightExt(n) {
  if (n.kind === "desk" || n.kind === "formation") {
    return deskHalf(n);
  }
  if (n.kind === "root") {
    return 23 + (n.label ? n.label.length * 7.4 : 0);
  }
  if (n.kind === "gpu") return deskHalf(n);
  if (n.kind === "worker") {
    return 19 + Math.min((n.tagText || "").length, 22) * 5.8;
  }
  if (n.kind === "trigger") return 62;
  if (n.kind === "journal") return 62;
  if (n.kind === "gpu-tenant" || n.kind === "gpu-staged" ||
      n.kind === "gpu-rest" || n.kind === "gpu-held") return 62;
  return 21;
}
function deskHalf(n) {
  let half = Math.max(16, (n.label ? n.label.length * 7.4 : 0) / 2);
  // A convening's face lines are its convening desks'
  // names (faceTexts), where a desk's are its open items'
  // short forms — the one measure for both, read from
  // whichever face the node carries.
  const texts = n.kind === "formation"
    ? (n.faceTexts || [])
    : (n.openItems || []).map(item => itemShortForm(item));
  for (const t of texts.slice(0, 2)) {
    half = Math.max(half, t.length * 3.1);
  }
  if (texts.length > 2) half = Math.max(half, 50);
  return half;
}
function bottomExt(n) {
  if (n.kind === "desk" || n.kind === "formation" ||
      n.kind === "gpu") {
    // The lane's head (GR #1344) carries no face lines:
    // its extent is the bare head's — square and name.
    const open = n.kind === "formation"
      ? (n.faceTexts || []) : (n.openItems || []);
    if (!open.length) return 36;
    const lines = Math.min(open.length, 2) + (open.length > 2 ? 1 : 0);
    return 42 + lines * 13 + 4;
  }
  if (n.kind === "gpu-tenant" || n.kind === "gpu-staged" ||
      n.kind === "gpu-rest" || n.kind === "gpu-held") return 46;
  // A trigger point's label stands taller (#1270): its
  // name's lines and the routing line under them.
  if (n.kind === "trigger") return 62;
  // The journal's label stands taller still (GR #1515):
  // its name and the two intake lines under it.
  if (n.kind === "journal") return 76;
  if (n.kind === "worker") return 22;
  return 20;
}
// The fit (#951, as corrected by the Author's witness
// findings, #1219): the tree, laid out at its own size, is
// scaled whole into the tree's area — the smaller of the
// two axis ratios, in either direction: the scene uses the
// screen's real estate, growing a small tree to fill the
// area as readily as it shrinks a large one — and it is
// anchored at the area's top, the Orchestrator standing at
// the top of the page, centred only across the width. No
// compressed band floats in a middle with dead screen
// above and below it: what the area gives, the scene
// takes, from the top down. The area is the main area the
// page leaves the tree at render: the scene box's own box,
// read whole. The column's flex carries the coupling the
// fit names (§6.10, #1207): the dock in its standing
// state — the panel shut, open, or expanded — takes its
// height first, and the scene's box is what remains, so
// the panel's form and the scene's fit are one surface
// measured, not two surfaces reconciled. The box is
// floored at FIT_AREA_MIN — below the floor the area does
// not grow into a scroll; the tree shrinks further instead.
// That is the trade the fit states, and its legibility floor is
// FIT_FLOOR: the scale at which the smallest standing marks
// (the tag's text, the indicator disc) reach the edge of
// readable. Past it the fit still holds — the whole tree
// on the screen outranks any single mark — and what thins
// is stated in detailFor's order, never a node's place:
// degradation draws less, it never re-lays out.
const FIT_AREA_MIN = 240, FIT_FLOOR = 0.3;
// The vertical fill's cap (#1234): the layout's drops
// stretch by at most this much to take the area's
// height. Past it the composition's own measures — drops
// sized for the labels standing in them — would sprawl
// past recognition; the cap is the fill's stated limit,
// and a tree that reaches it has still grown threefold
// into the room it was given.
const FILL_CAP = 3;
let treeFit = { s: 1, tx: 0, ty: 0 };
let fitDetail = { deskItems: true, gpuSecondLine: true, tagChars: 22,
  phaseMotion: true, doorLabels: true };
function treeArea() {
  const box = document.getElementById("tree");
  return { w: box ? box.clientWidth : 0,
    h: Math.max(FIT_AREA_MIN, box ? box.clientHeight : 0) };
}
function computeFit(w, h, aw, ah) {
  if (!w || !h || !aw || !ah) return { s: 1, tx: 0, ty: 0 };
  const s = Math.min(aw / w, ah / h);
  return { s, tx: (aw - w * s) / 2, ty: 0 };
}
// The vertical fill (#1234; the Author's direction of
// 2026-12-18 14:30 CST, standing on the issue's face:
// the vertical space was to be utilized, and the fit's
// whole-tree scale left it standing dark under a short
// tree whenever the width bound the scale). The scene's
// layout is derived against the whole of its area: when
// the fit's scale — the width's ratio, where it binds —
// leaves the area's height standing unused, the layout's
// drops stretch by the one factor that takes the height
// whole, capped at FILL_CAP. The stretch is a function
// of the laid-out tree and the area alone: a node's
// column, its band, and its order never change — only
// the air between the rows breathes — so position
// stability stands as it stood under the fit, and the
// shapes at the places are the layout's own, undistorted
// (the stretch moves places; it never scales a drawing).
// A tree already taller than its area keeps its layout
// whole: the fit's scale and the reader's navigation
// (#1239) are its room.
function fillVertical(root, laid, area) {
  if (!laid.width || !laid.height || !area.w || !area.h) {
    return laid.height;
  }
  const s0 = Math.min(area.w / laid.width,
    area.h / laid.height);
  if (!(s0 > 0) || laid.height * s0 >= area.h) {
    return laid.height;
  }
  const fill = Math.min(FILL_CAP,
    (area.h / s0) / laid.height);
  if (fill <= 1) return laid.height;
  let bottom = 0;
  (function stretch(n) {
    n.y = TOP_PAD + (n.y - TOP_PAD) * fill;
    if (!n.placeholder) {
      bottom = Math.max(bottom, n.y + bottomExt(n));
    }
    for (const c of n.children) stretch(c);
  })(root);
  return bottom + 8;
}
// What thins as the view's scale shrinks, in order (the
// floor's stated order): first the prose-like extras — a
// desk's face lines and the GPU labels' second line, the
// longest text on the tree, at 0.62 — and with them the
// door bands' labels (#1162), text of the same kind
// standing over the columns; the banding itself is a
// place, not text, and never thins. Then the fallback
// name tags' length at 0.45, and with them the working
// motion's per-phase character (#1079): past 0.45 every
// working halo breathes the one standing motion, the
// phase's own rate and depth being prose-like detail of
// the same kind. A desk's and the root's names, the
// workers' number tags, and the PR/CI discs stand at
// every scale: they are the tree's identity and state,
// the glanceable core, and are never the trade. All of it
// stands whole in the flyout at any scale. The scale the
// table reads is the view whole (GR #1344): the fit's
// scale and the reader's zoom together — the effective
// scale — so a zoom into a deep-fitted tree restores the
// dress the fit had thinned, and a zoom out sheds it,
// and no zoom ever moves a place: the layout never reads
// the scale, so within a standing layer set only the
// dress changes.
function detailFor(s) {
  return {
    deskItems: s >= 0.62,
    gpuSecondLine: s >= 0.62,
    doorLabels: s >= 0.62,
    tagChars: s >= 0.45 ? 22 : 10,
    phaseMotion: s >= 0.45
  };
}
// The tier's signature: the zoom's crossing test. A zoom
// or a reset re-renders only when the tier it lands in
// differs from the tier standing — within a tier the
// transform alone changes, so a zoom never re-deals the
// scene under the reader's hand.
let detailSig = "";
function detailSignature(d) {
  return [d.deskItems, d.gpuSecondLine, d.doorLabels,
    d.tagChars, d.phaseMotion].join("|");
}
function refreshDetailTier() {
  const sig = detailSignature(
    detailFor(treeFit.s * viewNav.k));
  if (sig !== detailSig && lastFeed) render(lastFeed);
}
function edgeId(id) {
  return "edge-" + id.replace(/[^a-zA-Z0-9]+/g, "-");
}
function edgeColour(n) {
  if (n.style && (n.kind.indexOf("gpu") === 0 ||
      n.kind.indexOf("trigger") === 0 ||
      n.kind === "journal")) {
    const s = n.style;
    return "hsl(" + s.h + ", " + s.s + "%, " + s.l + "%)";
  }
  if (n.kind === "formation") return "#ece9e0";
  const s = n.desk.style;
  if (n.kind === "desk") {
    return "hsl(" + s.h + ", " + s.s + "%, " + s.l + "%)";
  }
  return "hsl(" + s.h + ", " + s.s + "%, " + n.w.shade + "%)";
}
// A worker's PR/CI indicator (#951, the Author's direction
// of 2026-12-17: "The PR and CI indicators shouldn't need
// expansion at all."): the state stands on the node itself,
// at a glance — a small disc on the triangle's lower-right
// shoulder, beside the tag, readable with no tap, hover, or
// expansion. The stated form:
// - no PR tied to the work: a hollow grey ring — no PR yet,
//   as its own plain mark, never a blank to interpret;
// - a PR standing merged: a green disc with a white tick;
// - a PR in review: an amber disc with white pause bars —
//   CI still running is its standing read until the live
//   read replaces it: the mark is born at the journal's
//   state and the live CI read (resolveLive, pr-verify's
//   semantics) repaints it through its data-ci-mark-for key;
// - CI red, or a PR closed unmerged: a red disc with a
//   white exclamation — the red names itself by glyph as
//   well as colour, so it reads at a glance, colour-blind
//   or not.
// The disc names the worker's head PR — the newest
// the journal ties to the work, the same PR that rides the
// pop-up's meta line. The detail (the failing checks named,
// the PR list, the line) stands one tap away in the flyout;
// the state never is. A failed live read leaves the mark at
// its journal state; nothing is invented.
function prMarkClass(pr) {
  if (!pr) return "ci-none";
  if (pr.prState === "merged") return "ci-green";
  if (pr.prState === "closed") return "ci-red";
  return "ci-running";
}
function ciMark(n) {
  const pr = (n.prs || [])[0] || null;
  const g = svgEl("g", { "class": "cimark " + prMarkClass(pr),
    transform: "translate(" + (n.x + 12) + " " + (n.y + 12) + ")" });
  if (pr && pr.prState !== "merged" && pr.prState !== "closed") {
    g.setAttribute("data-ci-mark-for",
      pr.repo + "#" + pr.number);
  }
  g.appendChild(svgEl("circle", { "class": "markdot", r: 7.5 }));
  const tick = svgEl("path", { "class": "glyph g-tick",
    d: "M -3.2 .2 L -1.1 2.3 L 3.4 -2.3" });
  g.appendChild(tick);
  const bars = svgEl("path", { "class": "glyph g-bars",
    d: "M -2 -2.6 V 2.6 M 2 -2.6 V 2.6" });
  g.appendChild(bars);
  const bangLine = svgEl("path", { "class": "glyph g-bang",
    d: "M 0 -3.1 V .7" });
  g.appendChild(bangLine);
  g.appendChild(svgEl("circle", { "class": "bangdot", cy: 2.7, r: 1.05 }));
  return g;
}
// The quiet duration a stale flag states (GR #1891):
// the span from the seat's last-movement stamp to the
// drawing's moment, in the viewer's units — minutes
// under the hour, hours and minutes under the day,
// days and hours past it — so the flag reads as the
// measure it is, its basis attached. No stamp, no
// suffix: the bare flag stands as it stood, the page
// stating what the layer states and no more.
function quietSuffix(staleSince) {
  const since = tsMs(staleSince);
  if (!since) return "";
  const mins = Math.max(0, Math.floor((Date.now() - since) / 60000));
  if (mins < 1) return ", quiet under a minute";
  if (mins < 60) return ", quiet " + mins + "m";
  const hours = Math.floor(mins / 60);
  if (hours < 24) return ", quiet " + hours + "h " + (mins % 60) + "m";
  return ", quiet " + Math.floor(hours / 24) + "d " +
    (hours % 24) + "h";
}
// The quiet's ground, stated beside the duration
// (GR #1931): the wait's kind in plain words and its
// object, as the layer states them on the row — so
// the stale flag never stands bare over working
// work. No ground on the row, no suffix: the page
// states what the layer states and no more.
function quietGround(w) {
  if (!w || !w.quietKind) return "";
  const object = w.quietObject ? " — " + w.quietObject : "";
  switch (w.quietKind) {
    case "direction": return ", awaiting direction" + object;
    case "host-queue": return ", in the host queue" + object;
    case "ci": return ", waiting on CI" + object;
    case "merge": return ", awaiting merge" + object;
    case "local-course": return ", on its local course" + object;
    default: return "";
  }
}

function nodeGroup(n) {
  const st = nodeState(n);
  // The working state (#951, the Author's direction of
  // 2026-12-17): a worker whose work is in hand and moving
  // breathes — one named, sustained animation for the whole
  // time the work is in hand, calm at a glance among many.
  // Starts pop into it and finishes settle out of it; the
  // blips are transitions now, not the only motion on the
  // page. Its phase derives from the worker's own identity,
  // so no two neighbours breathe in lockstep and a refresh
  // restarts nothing.
  //
  // The phase step (#1079, her direction of the same day)
  // differentiates the one named state: the breathe quickens
  // and deepens as the loop advances — Gather slowest and
  // shallowest, then Understand, Implement at the standing
  // rate, Prove quickest and deepest — the rates and peaks
  // stated in the stylesheet beside the standing
  // workpulse. The character is detail of the fit's kind:
  // under a deep fit (detailFor's phaseMotion) every working
  // halo breathes the one standing motion again. The node
  // carries its phase and the read's kind as data attributes
  // — the same facts its flyout names in plain words — and
  // its door likewise (#1162), where its desk stated one.
  const staleW = n.kind === "worker" && !!n.w.stale;
  const flagW = n.kind === "worker" && !!n.w.flagStop;
  const quietN = nodeQuiet(n);
  const working = n.kind === "worker" && n.w.open && !staleW &&
    !flagW && st.cls === "move";
  const phaseCls = working && n.phase && fitDetail.phaseMotion
    ? " phase-" + n.phase : "";
  // A trigger point's label carries its routing beside
  // its state (#1246, made visible on the graph by
  // #1270): the point names where its firing goes in its
  // own label — the route line under its name, drawn
  // below — as it names its state there.
  // A standing row carries no route word (GR #1860):
  // its aria states its name and its state alone, as
  // its panel card does — no route is invented for it.
  const aria = n.kind === "trigger"
    ? n.label + (n.trig.row.route
        ? " — " + n.trig.row.route : "") + " — " + st.word
    : n.label + " — " + st.word;
  const g = svgEl("g", {
    "class": "tnode" + (st.cls === "blocked" ? " blocked" : "") +
      (working ? " working" : "") +
      ((staleW || flagW || quietN) ? " stale" : "") +
      (n.kind === "worker" && n.w.readonly ? " readonly" : "") +
      phaseCls,
    "data-node": n.id, tabindex: "0", role: "button",
    "aria-label": aria });
  if (n.kind === "worker" && n.phase) {
    g.setAttribute("data-phase", n.phase);
    g.setAttribute("data-phase-source", n.phaseSource || "");
  }
  if (n.kind === "worker" && n.door) {
    g.setAttribute("data-door", n.door);
  }
  if (n.kind === "worker" && n.w.jobHolder) {
    // The holder's machinery standing, readable off the
    // node itself (GR #1408): its diamond form, and this
    // mark for anything reading the scene.
    g.setAttribute("data-holder", "1");
  }
  if (n.kind === "worker" && n.w.readonly) {
    // The read-only standing, readable off the node
    // itself (GR #1455): its hollow form, and this mark
    // for anything reading the scene.
    g.setAttribute("data-readonly", "1");
    g.setAttribute("aria-label", aria + " — read-only");
  }
  if (staleW) {
    // The aged standing (GR #1365): the node stands in the
    // graph dimmed under a dashed halo — present, visibly
    // not running — and names its state to the reader,
    // with the quiet duration from its stamp standing
    // beside the name (GR #1891) and the quiet's ground
    // beside the duration (GR #1931): the flag states its
    // basis and what the seat waits on, never a verdict
    // standing alone.
    g.setAttribute("data-stale", "1");
    g.setAttribute("aria-label",
      aria + " — stale" + quietSuffix(n.w.staleSince) +
      quietGround(n.w));
  }
  if (flagW) {
    // The flag stop (GR #1693): the node stands in the
    // graph in the aged form — present, visibly not
    // running — under its own mark, naming the stop and
    // its species to the reader.
    g.setAttribute("data-flag-stop", n.w.flagStop.species || "1");
    g.setAttribute("aria-label",
      aria + " — stopped on a flag (" +
      (n.w.flagStop.species || "flag") + ")");
  }
  if (quietN) {
    g.setAttribute("data-quiet", "1");
    g.setAttribute("aria-label", aria + " — quiet");
  }
  const title = svgEl("title", {});
  title.textContent = n.kind === "trigger" ? aria : n.label;
  g.appendChild(title);
  g.appendChild(svgEl("circle", { "class": "halo",
    cx: n.x, cy: n.y, r: 21 }));
  let shape;
  if (n.kind === "root") {
    // The Orchestrator's own form (GR #1344): the circle
    // its table has always named — dark with its
    // light edge, at the root's standing size — so the
    // root, a convening (the dark square), and a desk
    // (its colour's square) stand as three forms,
    // separable at a glance.
    shape = svgEl("circle", { "class": "shape",
      cx: n.x, cy: n.y, r: 17,
      fill: "#0b0b0d", stroke: "#ece9e0", "stroke-width": 1.5 });
  } else if (n.kind === "desk") {
    const s = n.desk.style;
    shape = svgEl("rect", { "class": "shape",
      x: n.x - 14, y: n.y - 14, width: 28, height: 28, rx: 4,
      fill: "hsl(" + s.h + ", " + s.s + "%, " + s.l + "%)" });
  } else if (n.kind === "formation") {
    // A convening's place (GR #1350): a desk-sized square
    // in the Orchestrator's treatment — dark, light-edged —
    // a house-level place, not a desk: no desk's colour
    // fills it, and its participants keep their own desks'
    // colours beneath it, which is how the grouping reads
    // as cross-desk at a glance.
    shape = svgEl("rect", { "class": "shape",
      x: n.x - 14, y: n.y - 14, width: 28, height: 28, rx: 4,
      fill: "#0b0b0d", stroke: "#ece9e0", "stroke-width": 1.5 });
  } else if (n.kind === "gpu") {
    // The lane's head takes the place-head form (GR
    // #1344): a square in its own colour, desk-sized —
    // the form every other place's head carries, its
    // colour and its name beneath it carrying which
    // place it is. The diamond it used to wear passes to
    // the job holders (below).
    shape = svgEl("rect", { "class": "shape",
      x: n.x - 14, y: n.y - 14, width: 28, height: 28, rx: 4,
      fill: "hsl(262, 45%, 62%)" });
  } else if (n.kind === "journal") {
    // The journal's form (GR #1515): a ledger — a page
    // of the record, standing taller than wide, in the
    // house places' treatment (dark with its light edge,
    // as the root and a convening stand), its ruled
    // lines etched across it. No other point carries
    // the form: the chain's sink reads as its own thing
    // at a glance, as every standing form reads as its
    // own.
    const book = svgEl("g", { "class": "shape" });
    book.appendChild(svgEl("rect", {
      x: n.x - 11, y: n.y - 15, width: 22, height: 30,
      rx: 3, fill: "#0b0b0d", stroke: "#ece9e0",
      "stroke-width": 1.5 }));
    for (const dy of [-5, 1, 7]) {
      book.appendChild(svgEl("line", {
        x1: n.x - 6, x2: n.x + 6, y1: n.y + dy,
        y2: n.y + dy, stroke: "#ece9e0",
        "stroke-width": 1.2, opacity: ".4" }));
    }
    shape = book;
  } else if (n.kind === "trigger") {
    // A trigger point: a circle whose form carries its
    // state, in the forms the lane's points speak (see
    // triggerSceneState). The name stands beneath it,
    // wrapped, as the lane's points carry theirs.
    const form = n.trig.scene.form;
    const hue = "hsl(" + TRIG_STYLE.h + ", " + TRIG_STYLE.s +
      "%, " + TRIG_STYLE.l + "%)";
    if (form === "firing") {
      shape = svgEl("circle", { "class": "shape",
        cx: n.x, cy: n.y, r: 11, fill: "#43b581" });
    } else if (form === "latched") {
      shape = svgEl("circle", { "class": "shape",
        cx: n.x, cy: n.y, r: 11, fill: hue });
    } else if (form === "failed") {
      shape = svgEl("circle", { "class": "shape",
        cx: n.x, cy: n.y, r: 11, fill: "#e0524d" });
    } else if (form === "quiet") {
      shape = svgEl("circle", { "class": "shape",
        cx: n.x, cy: n.y, r: 11, fill: "none",
        stroke: hue, "stroke-width": 2 });
    } else if (form === "stale") {
      shape = svgEl("circle", { "class": "shape",
        cx: n.x, cy: n.y, r: 11, fill: "none",
        stroke: "#e0a52e", "stroke-width": 2 });
    } else {
      shape = svgEl("circle", { "class": "shape",
        cx: n.x, cy: n.y, r: 11, fill: "none",
        stroke: "#7a8191", "stroke-width": 2 });
    }
  } else if (n.kind === "gpu-tenant") {
    shape = svgEl("circle", { "class": "shape",
      cx: n.x, cy: n.y, r: 12,
      fill: gpuClassWord(n.job) === "productive"
        ? "#43b581" : "#e0a52e" });
  } else if (n.kind === "gpu-staged") {
    shape = svgEl("circle", { "class": "shape",
      cx: n.x, cy: n.y, r: 8, fill: "none",
      stroke: "hsl(262, 45%, 62%)", "stroke-width": 2 });
  } else if (n.kind === "gpu-rest" || n.kind === "gpu-held") {
    shape = svgEl("circle", { "class": "shape",
      cx: n.x, cy: n.y, r: 11, fill: "none",
      stroke: n.kind === "gpu-held" ? "#e0a52e" : "#7a8191",
      "stroke-width": 2 });
  } else if (n.kind === "worker" && n.w.jobHolder) {
    // A job holder's form (GR #1408, composed by GR
    // #1344): the diamond — machinery standing in its
    // desk's place, in its desk's colour, at a worker's
    // size. A triangle is a seat and a diamond is not:
    // the glance separates them, and the drawing's
    // triangle count is the header's worker count by
    // construction. Its halo, tag, and PR/CI disc stand
    // as a worker's do (below) — its state is as
    // glanceable as any seat's.
    const s = n.desk.style;
    shape = svgEl("polygon", { "class": "shape",
      points: n.x + "," + (n.y - 13) + " " + (n.x + 12) + "," +
        n.y + " " + n.x + "," + (n.y + 13) + " " +
        (n.x - 12) + "," + n.y,
      fill: "hsl(" + s.h + ", " + s.s + "%, " + n.w.shade + "%)",
      opacity: n.w.open ? "1" : ".55" });
  } else if (n.kind === "worker" && n.w.readonly) {
    // A read-only worker's form (GR #1455): the seat's
    // own triangle, hollow — the desk's colour as an
    // outline at the worker's shade, nothing filled in.
    // It stands in the scene as a seat stands, and the
    // glance separates it from a counted worker as the
    // diamond separates a job holder: present, and
    // visibly not a seat at work. Its halo, tag, and
    // PR/CI disc stand as a worker's do (below).
    const s = n.desk.style;
    shape = svgEl("polygon", { "class": "shape",
      points: n.x + "," + (n.y - 13) + " " + (n.x + 12) + "," +
        (n.y + 10) + " " + (n.x - 12) + "," + (n.y + 10),
      fill: "none",
      stroke: "hsl(" + s.h + ", " + s.s + "%, " + n.w.shade + "%)",
      "stroke-width": 2,
      opacity: n.w.open ? "1" : ".55" });
  } else {
    const s = n.desk.style;
    shape = svgEl("polygon", { "class": "shape",
      points: n.x + "," + (n.y - 13) + " " + (n.x + 12) + "," +
        (n.y + 10) + " " + (n.x - 12) + "," + (n.y + 10),
      fill: "hsl(" + s.h + ", " + s.s + "%, " + n.w.shade + "%)",
      opacity: n.w.open ? "1" : ".55" });
  }
  if (working) {
    // The working motion's cure (#951, the Author's reading
    // of 2026-12-17: "that animation is still choppy"): the
    // breathe that scaled the shape itself forced a repaint
    // of the shape on every frame. The motion now lives on a
    // dedicated halo and animates opacity only — the one
    // property the compositor can carry without per-frame
    // layout or paint of the node — and the shape stands
    // still. Its phase derives from the worker's own
    // identity, so no two neighbours pulse in lockstep and a
    // refresh restarts nothing.
    let hash = 0;
    for (const ch of n.w.key) {
      hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
    }
    const halo = svgEl("circle", { "class": "workhalo",
      cx: n.x, cy: n.y, r: 20, fill: "none",
      stroke: edgeColour(n), "stroke-width": 2, opacity: ".08" });
    halo.style.animationDelay = "-" + (hash % 2400) + "ms";
    g.appendChild(halo);
  }
  g.appendChild(shape);
  if (n.kind === "worker") {
    // A door band's label (#1162): the band's first standing
    // worker carries its door's name at its own place, in
    // the room chainDrop made at the band's head — the
    // dispatch structure's line drawn visible, the name in
    // plain words as the dispatching desk stated it. The
    // label is text, and thins with the desk face lines in
    // the fit's order (detailFor's doorLabels); the banding
    // it names is a place, and stands at every scale.
    if (fitDetail.doorLabels) {
      const lines = doorLabelLines(n);
      const labelX = n.doorLabelX !== undefined ? n.doorLabelX : n.x;
      lines.forEach((ln, i) => {
        const t = svgEl("text", { "class": "tlabel doorlabel",
          x: labelX, y: n.y - 24 - (lines.length - 1 - i) * 13 });
        t.textContent = ln;
        g.appendChild(t);
      });
    }
    // A worker's standing tag (#951, the Author's direction
    // of 2026-12-17): the little "#NNNN" beside the node —
    // the issue number only, the desk's colour carrying the
    // repo. Where the record carries no reference, the tag
    // stands empty (#1179): the gap is shown as a gap, and
    // no label or title fragment stands in its place. The
    // worker's text beyond the tag does not stand: it pops
    // up when an update arrives, travelling to the worker
    // (showTravelers), and it stands in the worker's flyout
    // on a tap.
    const tag = svgEl("text", { "class": "tlabel tag",
      x: n.x + 17, y: n.y + 3.5 });
    tag.textContent = n.tagText.length > fitDetail.tagChars
      ? n.tagText.slice(0, fitDetail.tagChars - 1) + "…"
      : n.tagText;
    g.appendChild(tag);
    g.appendChild(ciMark(n));
  } else if (n.kind === "gpu-tenant" || n.kind === "gpu-staged" ||
      n.kind === "gpu-rest" || n.kind === "gpu-held" ||
      n.kind === "trigger" || n.kind === "journal") {
    // A lane point's standing tag (#1241): the issue
    // number its job's record carries, beside the point
    // where the workers' tags stand — the same place, the
    // same form, the same thinning at a deep fit — while
    // the job's name keeps its place beneath the point, as
    // the lane's points carry theirs. A job whose record
    // states no issue stands with an empty tag: the gap
    // shown as a gap, as the workers' gaps stand.
    if (n.kind === "gpu-tenant" || n.kind === "gpu-staged") {
      const tag = svgEl("text", { "class": "tlabel tag",
        x: n.x + 17, y: n.y + 3.5 });
      tag.textContent = n.tagText.length > fitDetail.tagChars
        ? n.tagText.slice(0, fitDetail.tagChars - 1) + "…"
        : n.tagText;
      g.appendChild(tag);
    }
    const nameLines = wrapLabel(shortTitle(n.label),
      LABEL_CHARS + 4)
      .slice(0, fitDetail.gpuSecondLine ? 2 : 1);
    nameLines.forEach((ln, i) => {
        const t = svgEl("text", { "class": "tlabel plain",
          x: n.x, y: n.y + 27 + i * 14 });
        t.textContent = ln;
        g.appendChild(t);
      });
    if (n.kind === "journal") {
      // The journal's intake, on the graph itself (GR
      // #1515), in the route line's place and form: what
      // landed, and at what rate — the count in the
      // window and the count in its last hour, in two
      // short lines under the name, legible at scene
      // scale with no tap, as a trigger's routing stands
      // in its own line.
      const j = n.journal;
      const lines = j && j.total
        ? [j.total + " entries",
           (j.lastHour != null ? j.lastHour : 0) +
             " in the last hour"]
        : ["no entries yet"];
      lines.forEach((ln, i) => {
        const rt = svgEl("text", { "class": "tlabel route",
          x: n.x, y: n.y + 27 + nameLines.length * 14 + 2 +
            i * 14 });
        rt.textContent = ln;
        g.appendChild(rt);
      });
    }
    if (n.kind === "trigger" && n.trig.row.route) {
      // The point's routing, on the graph itself (#1270;
      // the Author's question of 2026-12-18 18:42 CST:
      // "What good does it do me to state their routing
      // in a journal without showing it on the graph?"):
      // the census's short word for where the firing goes
      // stands in the point's own label, under its name,
      // in its own line and its own style — legible at
      // scene scale, no tap needed, as the point's state
      // is legible in its form. The route line is the
      // class's carrier, not prose: it stands at every
      // scale the fit deals (the name's second line, the
      // prose-like line, thins before it ever would).
      // A standing row carries no route (GR #1860), and
      // no line stands for it: the point's label is its
      // name and its state, as its card's is.
      const rt = svgEl("text", { "class": "tlabel route",
        x: n.x, y: n.y + 27 + nameLines.length * 14 + 2 });
      rt.textContent = n.trig.row.route;
      g.appendChild(rt);
    }
  } else if (n.kind === "desk" || n.kind === "formation" ||
      n.kind === "gpu") {
    // A desk's name stands centred under its square — the
    // columns form gives a desk one slot of width, and a
    // side label would run into the next column. A
    // convening's name — its proceeding's short form —
    // stands in the same place (GR #1350). The lane's
    // head stands in the same form (GR #1344): its name
    // centred beneath its square, and no face lines — the
    // lane's work stands as its points, below.
    const t = svgEl("text", { "class": "tlabel deskname",
      x: n.x, y: n.y + 30 });
    t.textContent = n.label;
    g.appendChild(t);
    // A desk standing on desk-level work alone shows that
    // work on its face (#951): its open items in their own
    // short form under its name — so a desk working through
    // PRs does not read bare in the tree while its panel
    // carries the detail. Two lines stand, and a count of
    // the rest. Under a deep fit the lines thin first
    // (detailFor): they are the tree's longest text, and
    // they stand whole in the desk's flyout at any scale.
    // A convening's face carries its convening desks'
    // names in the same form and the same thinning: who
    // convened is the glanceable fact of the place.
    const faceTexts = n.kind === "formation"
      ? (n.faceTexts || [])
      : (n.openItems || []).map(item => itemShortForm(item));
    const open = fitDetail.deskItems ? faceTexts : [];
    open.slice(0, 2).forEach((text, i) => {
      const lt = svgEl("text", { "class": "tlabel deskitem",
        x: n.x, y: n.y + 46 + i * 13 });
      lt.textContent = text;
      g.appendChild(lt);
    });
    if (open.length > 2) {
      const lt = svgEl("text", { "class": "tlabel deskitem",
        x: n.x, y: n.y + 46 + 2 * 13 });
      lt.textContent = "+ " + (open.length - 2) +
        (n.kind === "formation" ? " more desks" : " more in hand");
      g.appendChild(lt);
    }
  } else {
    const t = svgEl("text", { "class": "tlabel side",
      x: n.x + 23, y: n.y + 4 });
    t.textContent = n.label;
    g.appendChild(t);
  }
  if (n.kind === "worker" && !n.w.open) {
    // Settled: the reference's white core — the finish's mark,
    // in the render that first observes it only.
    g.appendChild(svgEl("rect", { x: n.x - 4, y: n.y - 2,
      width: 8, height: 8, fill: "#ffffff" }));
  }
  g.addEventListener("click", () => togglePanel(n.id));
  g.addEventListener("keydown", (ev) => {
    if (ev.key === "Enter" || ev.key === " ") {
      ev.preventDefault(); togglePanel(n.id);
    }
  });
  return g;
}
// The empty picture (GR #1335): a journal with no signal
// yet draws the house's desks as inactive monitors on a
// mostly black scene. The desks are not removed — the
// fold still seeded them, and this drawing reads the
// same declaration (HOUSE_DESKS). Main Chat is the root.
// A finished worker is not drawn; none is connected.
function emptyMonitorTree() {
  const root = { id: "root", kind: "root", label: SURFACE_NAME,
    desk: null, deskItems: [], openItems: [], children: [],
    forceQuiet: true };
  const byId = new Map([[root.id, root]]);
  const rows = [];
  for (const name of HOUSE_DESKS) {
    const style = deskStyle(name);
    if (style.label === "Orchestrator") continue;
    rows.push({ name, style });
  }
  rows.sort((a, b) => (a.style.ord - b.style.ord) ||
    (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
  for (const row of rows) {
    const d = { name: row.name, style: row.style, workers: [],
      last: null };
    const n = { id: "desk:" + row.name, kind: "desk",
      label: row.style.label, desk: d, deskItems: [],
      openItems: [], children: [], forceQuiet: true };
    byId.set(n.id, n);
    root.children.push(n);
  }
  return { root, byId };
}
// The domain life's presence (GR #1818 QA): the folded
// record carries standing work — a worker standing open
// under a desk, an item standing, or the channel
// carrying a tenant or staged work. An empty record
// reads at rest, and the scene takes its resting form.
function domainStanding(folded) {
  if (!folded) return false;
  for (const d of folded.desks.values()) {
    for (const w of d.workers) if (w.open) return true;
  }
  if (folded.items && folded.items.size) return true;
  const g = folded.gpu;
  return !!(g && (g.tenant || (g.staged && g.staged.length)));
}
function renderTree(folded, deskItems, events, now) {
  // The resting state (§6.1, GR #1335): before the
  // deployment's first signal the scene is mostly black,
  // the house's desks stand as inactive monitors, and
  // the empty sentence stands over them. The desks are
  // drawn, not deleted. Presence of workers, triggers,
  // and the channel is earned by the first signal. In
  // the state life the events list carries only a
  // patch's transients, so presence reads the state
  // record instead: the record's window count, not the
  // transient list. The domain life carries neither an
  // events list nor a window count — its feed object
  // holds events empty by construction — so presence
  // reads the folded record itself (domainStanding):
  // the journal lives' tests read this life as no
  // signal yet on every render, and the scene stood
  // in its empty form over a full record, its workers
  // nowhere, for the whole of the QA watch (GR #1818).
  const standing = (lastFeed && lastFeed.domain)
    ? domainStanding(folded)
    : stateLife
    ? !!(lastFeed && lastFeed.state &&
         (lastFeed.state.windowEvents || 0) > 0)
    : events.length > 0;
  const treeEl = document.getElementById("tree");
  let root, byId, openKeys, settlingKeys;
  if (!standing) {
    treeEl.classList.add("empty-scene");
    const built = emptyMonitorTree();
    root = built.root;
    byId = built.byId;
    openKeys = new Set();
    settlingKeys = new Set();
    prevNodeIds = new Set();
    prevOpenKeys = new Set();
    events = [];
    folded = null;
  } else {
    treeEl.classList.remove("empty-scene");
    openKeys = new Set();
    for (const d of folded.desks.values()) {
      for (const w of d.workers) if (w.open) openKeys.add(w.key);
    }
    settlingKeys = new Set();
    if (prevOpenKeys) {
      for (const k of prevOpenKeys) {
        if (!openKeys.has(k) && !settleShown.has(k)) settlingKeys.add(k);
      }
    }
    for (const k of openKeys) settleShown.delete(k);
    const built = buildTree(folded, deskItems, settlingKeys,
      events, now);
    root = built.root;
    byId = built.byId;
  }
  nodeById = byId;
  const laidOut = layoutTree(root);
  const edges = laidOut.edges;
  const width = laidOut.width;
  // The fit, applied: the tree's area is set to the height
  // the page leaves it (treeArea), the layout first takes
  // the area's whole height (the vertical fill, #1234),
  // and the tree is scaled whole into that area on the
  // wrapper's transform — the wrapper's transition animates
  // a rescale between renders on the compositor's
  // property, and the box itself holds nothing to scroll.
  // What the scale thins is settled
  // before anything is drawn (detailFor), and it never moves
  // a place. The reader's navigation (#1239) composes
  // outside the fit on the same transform (applyView).
  const box = document.getElementById("tree");
  const area = treeArea();
  const height = fillVertical(root, laidOut, area);
  treeBoxW = width;
  treeBoxH = height;
  treeFit = computeFit(width, height, area.w, area.h);
  // The level of detail reads the view whole (GR #1344):
  // the fit's scale and the reader's zoom together —
  // the effective scale. A zoom into a deep-fitted tree
  // restores the dress the fit had thinned, exactly as
  // a shallower fit would have dealt it, and no place
  // moves: the layout never reads the scale.
  fitDetail = detailFor(treeFit.s * viewNav.k);
  detailSig = detailSignature(fitDetail);
  const wrap = document.getElementById("treefit");
  wrap.style.width = width + "px";
  wrap.style.height = height + "px";
  applyView();
  const svg = svgEl("svg", { viewBox: "0 0 " + width + " " + height,
    width, height, role: "img",
    "aria-label": "The house as a tree: Muse, its desks, their workers, the GPU channel, and the signal triggers" });
  svg.addEventListener("click", (ev) => {
    if (ev.target === svg) closePanel();
  });
  for (const [p, c] of edges) {
    const drop = c.y - p.y;
    svg.appendChild(svgEl("path", {
      "class": "tedge" + (nodeQuiet(c) ? " quiet" : ""),
      id: edgeId(c.id), stroke: edgeColour(c),
      d: "M " + p.x + " " + (p.y + 16) +
        " C " + p.x + " " + (p.y + drop * 0.45) +
        ", " + c.x + " " + (c.y - drop * 0.45) +
        ", " + c.x + " " + (c.y - 15) }));
  }
  const nodeIds = new Set();
  (function draw(n) {
    if (n.placeholder) return;
    nodeIds.add(n.id);
    svg.appendChild(nodeGroup(n));
    for (const c of n.children) draw(c);
  })(root);
  wrap.replaceChildren(svg);
  if (animOn && prevNodeIds) {
    for (const id of nodeIds) {
      if (!prevNodeIds.has(id)) {
        const g = svg.querySelector('[data-node="' + id + '"]');
        if (g) g.classList.add("pop");
      }
    }
  }
  prevNodeIds = nodeIds;
  for (const k of settlingKeys) settleShown.add(k);
  prevOpenKeys = openKeys;
  applyFlowMarks(svg);
  showTravelers(events, byId, folded);
  showFlow(events, byId, folded);
  if (selectedId) {
    if (byId.has(selectedId)) {
      showPanel(byId.get(selectedId), now);
    } else {
      selectedId = null;
      document.getElementById("nodepanel").hidden = true;
    }
  }
}
// The graph's navigation (#1239; the Author's direction
// of 2026-12-18 15:31 CST: "the ability to reposition
// and zoom the graph area of the signal page like can be
// done on the Theoviralogy graph"). The prior art is
// that graph's own camera, adopted: a view transform
// {x, y, k} the reader drives directly — a drag
// repositions, the wheel zooms about the pointer, a
// two-finger pinch zooms about its midpoint, the zoom
// clamped to the art's own span (0.3 to 3) — composing
// OUTSIDE the fit, so the settled initial view is the
// composed scene exactly as the fit deals it, and
// navigation is how a reader reaches beyond it. The
// frame never moves: the legend, the strip, the bar and
// the panel stand outside the navigable area, as the
// standing scene law holds. A tap is a tap, not a small
// drag: the art's six-pixel threshold separates them,
// and a tap restores the view it found, so taps never
// drift the scene by their own micro-movement (the one
// named departure from the art, whose camera has no
// render cycle to drift against). The settings surface
// carries the reset: a button naming its act, "Reset
// view", returning the camera to the settled view.
let viewNav = { k: 1, x: 0, y: 0 };
function applyView() {
  const wrap = document.getElementById("treefit");
  if (!wrap) return;
  wrap.style.transform =
    "translate(" + viewNav.x + "px, " + viewNav.y + "px) " +
    "scale(" + viewNav.k + ") " +
    "translate(" + treeFit.tx + "px, " + treeFit.ty + "px) " +
    "scale(" + treeFit.s + ")";
}
function resetView() {
  viewNav = { k: 1, x: 0, y: 0 };
  applyView();
  // The reset returns the view to the fit's own scale:
  // if the zoom had carried the scene into a richer
  // tier, the dress returns to the fit's tier with it
  // (GR #1344) — places untouched either way.
  refreshDetailTier();
}
function zoomViewAt(mx, my, f) {
  const nk = Math.max(0.3, Math.min(3, viewNav.k * f));
  const s = nk / viewNav.k;
  viewNav.x = mx - (mx - viewNav.x) * s;
  viewNav.y = my - (my - viewNav.y) * s;
  viewNav.k = nk;
  applyView();
  // A zoom that crosses a detail tier re-renders the
  // scene in the new tier's dress (GR #1344); within a
  // tier the transform alone changes and nothing is
  // re-dealt under the reader's hand.
  refreshDetailTier();
}
(function wireTreeNav() {
  const box = document.getElementById("tree");
  if (!box) return;
  const pointers = new Map();
  let downAt = null, navMoved = false, navBefore = null,
    lastPinch = 0;
  box.addEventListener("pointerdown", ev => {
    box.setPointerCapture(ev.pointerId);
    pointers.set(ev.pointerId,
      { x: ev.clientX, y: ev.clientY });
    if (pointers.size === 1) {
      downAt = { x: ev.clientX, y: ev.clientY };
      navMoved = false;
      navBefore = { k: viewNav.k, x: viewNav.x, y: viewNav.y };
    }
    box.classList.add("navdrag");
  });
  box.addEventListener("pointermove", ev => {
    if (!pointers.has(ev.pointerId)) return;
    const prev = pointers.get(ev.pointerId);
    const dx = ev.clientX - prev.x, dy = ev.clientY - prev.y;
    pointers.set(ev.pointerId,
      { x: ev.clientX, y: ev.clientY });
    if (downAt && Math.hypot(ev.clientX - downAt.x,
        ev.clientY - downAt.y) > 6) navMoved = true;
    if (pointers.size === 2) {
      const pts = [...pointers.values()];
      const d = Math.hypot(pts[0].x - pts[1].x,
        pts[0].y - pts[1].y);
      if (lastPinch) {
        const r = box.getBoundingClientRect();
        zoomViewAt((pts[0].x + pts[1].x) / 2 - r.left,
          (pts[0].y + pts[1].y) / 2 - r.top, d / lastPinch);
      }
      lastPinch = d;
      return;
    }
    viewNav.x += dx;
    viewNav.y += dy;
    applyView();
  });
  const endPointer = ev => {
    pointers.delete(ev.pointerId);
    if (pointers.size < 2) lastPinch = 0;
    if (pointers.size) return;
    box.classList.remove("navdrag");
    if (!navMoved && navBefore) {
      viewNav = navBefore;
      applyView();
    }
    navBefore = null;
    if (navMoved) {
      // The click this drag ends in is not a tap: it is
      // suppressed in the capture listener below, which
      // reads this flag before the timeout clears it.
      setTimeout(() => { navMoved = false; }, 80);
    }
  };
  box.addEventListener("pointerup", endPointer);
  box.addEventListener("pointercancel", endPointer);
  box.addEventListener("click", ev => {
    if (navMoved) {
      ev.stopPropagation();
      ev.preventDefault();
      navMoved = false;
    }
  }, true);
  box.addEventListener("wheel", ev => {
    ev.preventDefault();
    const r = box.getBoundingClientRect();
    zoomViewAt(ev.clientX - r.left, ev.clientY - r.top,
      ev.deltaY < 0 ? 1.08 : 0.93);
  }, { passive: false });
})();
// Text travels to its recipient (#951, the Author's
// directions of 2026-12-17 17:22–17:24 CST): a worker's text
// does not stand on its node. When a poll brings a movement
// the page has not seen, the movement's text for that worker
// is shown MOVING to the worker it updates — entering from
// its source (the worker's desk; the Orchestrator for a
// desk's own movement) along the direct path between the two
// nodes' places, so the routing is visible as movement: who
// sent what to whom. The stated form: the travel takes
// POPUP_TRAVEL_MS on the compositor's properties (transform
// and opacity only — no per-frame layout), the text then
// stands at the worker for POPUP_HOLD_MS, and fades over
// POPUP_FADE_MS. A second update for the same worker while
// its text stands replaces the text and restarts the hold.
// With animations stilled, no travel happens: the text
// appears at the worker for the hold and fades. The first
// render travels nothing — standing state is not an update.
// The text is the message's own content under the standing
// supply (popupTextFor: the authored line, else the screen
// text where it stands fresh, else the work label, else the
// current activity, else the movement's own summary — never
// the bare reference, which is the standing tag's job), with
// its associated PR named where the journal ties one to it.
// The screen text joins at exactly this function (#1169):
// the activity poller — an agent-mediated poll of the
// runtime's activity records, on a stated five-minute
// cadence — carries per-agent title and status keyed by
// agent id into the journal as worker screen events, and
// where one names a worker, its title takes the place of
// the fallback supply below the authored line (the label,
// the activity, the movement's own summary) — never the
// place of an authored line, which is the worker's own word
// for its movement. The join is popupTextFor, and no other
// code changes.
const POPUP_TRAVEL_MS = 900, POPUP_HOLD_MS = 2400,
  POPUP_FADE_MS = 450;
let travelerByTarget = new Map();
function popupTextFor(e, node, folded) {
  let text = e.line || "";
  let name = node.label;
  if (node.kind === "worker") {
    const face = workerFace(node.w);
    name = face.name;
    // The pop-up carries the message (#951, the Author's
    // direction of 2026-12-17: pop-ups should "say something
    // relevant about the message being sent instead of just
    // repeating the issue #"): the text is the update's own
    // content — the worker's authored line, else its screen
    // text where it stands fresh (the activity poller's
    // supply, #1169: the app screen's title for the worker,
    // the runtime's generated presentation of the work),
    // else its work label, else its current activity in the
    // journal's own words, else the movement's own summary.
    // The screen text takes the place of the fallback
    // supplies only: an authored line, the movement's or the
    // worker's, always stands ahead of it. The bare
    // reference is never the text: the reference is the
    // standing tag's job now. A movement whose richest
    // content IS the reference alone, with no screen text
    // standing for its worker, still has nothing to say here
    // and shows nothing, rather than the number being
    // papered over as a message.
    if (!text) {
      text = face.line || face.screen || face.label ||
        face.activity || "";
    }
    if (text && face.ref && text === face.ref) text = "";
    const prs = workerPrs(node.w, folded.items);
    if (prs.length) {
      return { text: text ||
          (name && name !== "Worker" ? name : ""),
        meta: "PR #" + prs[0].number + " — " +
          (prs[0].prState || "in review") };
    }
    if (!text) text = e.summary || "";
    return { text, meta: "" };
  }
  if (!text) text = e.summary || name;
  return { text, meta: "" };
}
function showTravelers(events, byId, folded) {
  const fresh = [];
  if (seenEventIds) {
    for (const e of events) {
      if (e.event_id && !seenEventIds.has(e.event_id)) fresh.push(e);
    }
  }
  if (!seenEventIds) seenEventIds = new Set();
  for (const e of events) if (e.event_id) seenEventIds.add(e.event_id);
  if (!fresh.length) return;
  const wrap = document.getElementById("treefit");
  const layer = el("div", "travel-layer");
  // The layer spans the tree's whole laid-out extent, in the
  // layout's own coordinates, inside the fit wrapper: the
  // wrapper's transform carries it with the tree, so a text
  // travelling to its worker flies the path as drawn, at the
  // tree's fitted scale.
  layer.style.width = treeBoxW + "px";
  layer.style.height = treeBoxH + "px";
  wrap.appendChild(layer);
  // The last six movements travel; a principal event is
  // not a movement in that traffic and never competes
  // with it for the slice (#1401): in the state life a
  // patch batches everything the journal did while the
  // patch was being computed, and a direction or a
  // facepalm landing mid-batch fell off the slice
  // unseen — the Author's word dropped by the crowd it
  // arrived in. Every fresh principal event travels,
  // under the mode gate below; the cap binds the
  // ordinary movements alone.
  const isPrincipal = e =>
    normType(e.type) === "principal directed" ||
    normType(e.type) === "principal facepalm";
  const capped = new Set(
    fresh.filter(e => !isPrincipal(e)).slice(-6));
  const travelling = fresh.filter(
    e => isPrincipal(e) || capped.has(e));
  for (const e of travelling) {
    // A direction event (#1082) travels only under
    // livestream mode, live — the same gate the moves
    // carry it under. With the mode off, or for a moment
    // before the mode was set in this viewing, it does
    // not travel: off means absent, everywhere on the
    // page. A facepalm (#1488) travels under the same
    // gate, as part of the mode's rendering, and stands
    // nowhere when the mode is off. It is not a trigger.
    const directed = normType(e.type) === "principal directed";
    const facepalm = normType(e.type) === "principal facepalm";
    const principalLive = directed || facepalm;
    if (principalLive && (!liveOn || tsMs(e.occurred_at) < liveSince)) {
      continue;
    }
    const desk = deskFor(e, itemRef(e));
    let target = null;
    if (e.worker && desk) {
      target = byId.get("worker:" + desk + "|" + e.worker) || null;
    }
    if (!target && principalLive && desk &&
        deskStyle(desk).label === "Orchestrator") {
      target = byId.get("root") || null;
    }
    if (!target && normType(e.type).indexOf("pr ") === 0) {
      const key = itemKey(e);
      for (const n of byId.values()) {
        if (n.kind !== "worker") continue;
        if (workerPrs(n.w, folded.items)
            .some(pr => pr.key === key)) { target = n; break; }
      }
    }
    if (!target && desk && desk !== "Orchestrator" &&
        !byId.get("worker:" + desk + "|" + (e.worker || ""))) {
      target = byId.get("desk:" + desk) || null;
    }
    // A facepalm lands where she landed it. Where that
    // desk does not stand in the tree, it stands at the
    // root: a marker that arrived is shown to have
    // arrived. No trigger node and no edge of its own.
    if (!target && facepalm) {
      target = byId.get("root") || null;
    }
    if (!target) continue;
    // A direction travels from the root: the Author stands
    // above the desks, and her word arrives from there,
    // not from the recipient's own desk.
    const source = principalLive ? byId.get("root")
      : (target.kind === "worker"
      ? (byId.get("desk:" + target.desk.name) || byId.get("root"))
      : byId.get("root"));
    if (!source) continue;
    const { text, meta } = popupTextFor(e, target, folded);
    if (!text) continue;
    const old = travelerByTarget.get(target.id);
    if (old) old.remove();
    const t = el("div", "traveler");
    if (directed) t.classList.add("direction");
    if (facepalm) t.classList.add("facepalm");
    t.appendChild(document.createTextNode(text));
    const targetName = target.kind === "worker"
      ? workerFace(target.w).name : target.label;
    const metaLine = (principalLive ? "The Author"
      : (source.kind === "root" ? SURFACE_NAME
      : source.label)) + " → " + targetName +
      (meta ? " · " + meta : "");
    t.appendChild(el("span", "trav-meta", metaLine));
    const place = (x, y) =>
      "translate(" + x + "px, " + y + "px) translate(-50%, -135%)";
    t.style.transform = place(
      flowOn ? source.x : target.x, flowOn ? source.y : target.y);
    layer.appendChild(t);
    travelerByTarget.set(target.id, t);
    if (flowOn) {
      requestAnimationFrame(() => {
        t.style.transform = place(target.x, target.y);
      });
    }
    const hold = (flowOn ? POPUP_TRAVEL_MS : 0) + POPUP_HOLD_MS;
    setTimeout(() => { t.style.opacity = "0"; }, hold);
    setTimeout(() => {
      t.remove();
      if (travelerByTarget.get(target.id) === t) {
        travelerByTarget.delete(target.id);
      }
    }, hold + POPUP_FADE_MS);
  }
}
// The flow layer (GR #1345, stage 4 of #1336; the
// Author's words on #1336's face: "they should
// dynamically visualize the i/o of the signal", and
// #1335's item 3 in her writeup's words: "little pulses
// that appear to show communication travelling between
// workers and such" — "animations and visualizations
// that let the user view issues and PRs being assigned
// and merged and such"). Where the travelling text
// carries a movement's words to its worker, the flow
// layer carries the signal's own movement between the
// scene's points: a trigger's firing travels from its
// point to the point its routing names (the row's
// `flow`, read from the census row at each render — the
// per-fold relation of #1343, never a second routing);
// an assignment travels from the assigner point to the
// worker the shadow computed it for; a PR's merge
// travels from the repo's webhook point to the worker
// holding the PR, and the item closes in the scene as
// it lands. The layer is driven by the journal's
// standing event forms alone — trigger.fired receipts,
// assignment.shadow computations, pr merged events —
// nothing is invented for the page.
//
// The settings surface's animation switch governs the
// layer, as it governs every motion on the page: with
// animations on, a pulse flies the direct path between
// the two points' places on the compositor's properties
// (transform and opacity only), over FLOW_TRAVEL_MS,
// and the receiving point takes the flowed form — its
// halo lit in the flow's colour — for FLOW_HOLD_MS. The
// mark is carried in the page's own accounting across
// renders for its hold: a render rebuilds the scene
// whole, and a form that stood only on the rebuilt
// group would live and die inside one render's span —
// in the state life, where patches land as they are
// computed, that span can close before the eye arrives.
// The mark therefore stands as state the render itself
// re-applies, like the settle and the pops' accounting,
// and lifts when its hold expires. A
// firing whose act is where it fires rings its own
// point instead of travelling. With animations stilled,
// nothing travels: both points take the flowed form at
// once, so the same events read from the points' states
// alone — who fired, who received, in the flow's colour
// for its kind. The first render flows nothing —
// standing state is not an update, as the travellers
// hold. An endpoint that does not stand in the current
// view (its depth not dealt, its layer switched off)
// carries no flow: the event's fact stands in the
// points' standing forms and the panel's cards, as
// before. The acts — assignments and merges — always
// flow; the firings share a render's cap, as the
// travellers' movements do (#1401's lesson: the act
// never falls off the slice for the traffic around it).
const FLOW_TRAVEL_MS = 900, FLOW_HOLD_MS = 2400,
  FLOW_FADE_MS = 450;
let seenFlowIds = null;
const flowMarks = new Map();
function applyFlowMarks(svg) {
  const now = Date.now();
  for (const [id, mark] of flowMarks) {
    if (mark.until <= now) {
      flowMarks.delete(id);
      continue;
    }
    const g = svg.querySelector(
      '[data-node="' + id + '"]');
    if (!g) continue;
    g.classList.add("flowed");
    if (mark.kind !== "firing") {
      g.classList.add("flowed-" + mark.kind);
    }
  }
}
function flowMark(node, kind, delay) {
  const at = () => {
    flowMarks.set(node.id, {
      kind, until: Date.now() + FLOW_HOLD_MS });
    const g = document.querySelector(
      '#treefit svg [data-node="' + node.id + '"]');
    if (g) {
      g.classList.add("flowed");
      if (kind !== "firing") g.classList.add("flowed-" + kind);
    }
    setTimeout(() => {
      const cur = flowMarks.get(node.id);
      if (cur && cur.until <= Date.now()) {
        flowMarks.delete(node.id);
        const g2 = document.querySelector(
          '#treefit svg [data-node="' + node.id + '"]');
        if (g2) {
          g2.classList.remove("flowed");
          g2.classList.remove("flowed-" + kind);
        }
      }
    }, FLOW_HOLD_MS + 50);
  };
  if (delay) setTimeout(at, delay); else at();
}
function flowRowFor(e) {
  const key = e.refs && e.refs.trigger;
  if (!key) return null;
  let match = null;
  // The flow's row match reads the surfaces' one source
  // (GR #1860): a firing names its trigger against the
  // rows the page stands — the standing table's rows in
  // the domain life, the census in the journal lives.
  for (const row of triggerRows()) {
    if (row.key !== key) continue;
    if (!row.repo) { match = row; break; }
    if (e.repo && shortRepo(e.repo) === row.repo) {
      match = row; break;
    }
    if (!e.repo && (e.refs.outcome === "refused" ||
        e.refs.outcome === "failed")) match = row;
  }
  return match;
}
function showFlow(events, byId, folded) {
  const fresh = [];
  if (seenFlowIds) {
    for (const e of events) {
      if (e.event_id && !seenFlowIds.has(e.event_id)) {
        fresh.push(e);
      }
    }
  }
  if (!seenFlowIds) seenFlowIds = new Set();
  for (const e of events) if (e.event_id) seenFlowIds.add(e.event_id);
  if (!fresh.length) return;
  const acts = [];
  const firings = [];
  for (const e of fresh) {
    const t = normType(e.type);
    if (t === "assignment shadow" && e.refs &&
        e.refs.form === "computed") {
      const source = byId.get("trigger:assigner");
      if (!source) continue;
      const desk = deskFor(e, null);
      let target = null;
      if (e.refs.assigned != null && e.refs.landing_worker &&
          desk) {
        target = byId.get(
          "worker:" + desk + "|" + e.refs.landing_worker) || null;
      }
      if (!target && desk) {
        target = byId.get("desk:" + desk) || null;
      }
      if (!target) target = byId.get("root") || null;
      if (target) acts.push({ source, target, kind: "assignment" });
    } else if (t === "pr merged") {
      let target = null;
      const key = itemKey(e);
      if (key) {
        for (const n of byId.values()) {
          if (n.kind !== "worker") continue;
          if (workerPrs(n.w, folded.items)
              .some(pr => pr.key === key)) { target = n; break; }
        }
      }
      if (!target) {
        const desk = deskFor(e, itemRef(e));
        if (desk) target = byId.get("desk:" + desk) || null;
      }
      if (!target) continue;
      let source = null;
      const repo = shortRepo(e.repo || "");
      if (repo) {
        source = byId.get("trigger:webhook:" + repo) || null;
      }
      if (!source && target.kind === "worker") {
        source = byId.get("desk:" + target.desk.name) || null;
      }
      if (!source) source = byId.get("root") || null;
      if (source) acts.push({ source, target, kind: "merge" });
    } else if (t === "trigger fired") {
      const row = flowRowFor(e);
      if (!row || !row.flow) continue;
      const source = byId.get("trigger:" + row.key +
        (row.repo ? ":" + row.repo : ""));
      if (!source) continue;
      let target = null;
      if (row.flow === "self") target = source;
      else if (row.flow === "root") {
        target = byId.get("root") || null;
      } else if (row.flow === "journal") {
        target = byId.get("journal") || null;
      } else {
        target = byId.get("trigger:" + row.flow) || null;
      }
      if (target) firings.push({ source, target, kind: "firing" });
    }
  }
  const flows = acts.concat(firings.slice(-6));
  if (!flows.length) return;
  const wrap = document.getElementById("treefit");
  const layer = el("div", "flow-layer");
  layer.style.width = treeBoxW + "px";
  layer.style.height = treeBoxH + "px";
  wrap.appendChild(layer);
  const place = (x, y, s) => "translate(" + x + "px, " + y +
    "px) translate(-50%, -50%) scale(" + s + ")";
  for (const f of flows) {
    if (!flowOn) {
      flowMark(f.source, f.kind, 0);
      if (f.target !== f.source) flowMark(f.target, f.kind, 0);
      continue;
    }
    if (f.target === f.source) {
      const ring = el("div", "flowring");
      ring.style.transform = place(f.source.x, f.source.y, 0.4);
      ring.style.opacity = "0.9";
      layer.appendChild(ring);
      requestAnimationFrame(() => {
        ring.style.transform = place(f.source.x, f.source.y, 1.7);
        ring.style.opacity = "0";
      });
      setTimeout(() => ring.remove(), FLOW_TRAVEL_MS + 100);
      flowMark(f.source, f.kind, 0);
      continue;
    }
    const dot = el("div", "flowpulse " + f.kind);
    dot.style.transform = place(f.source.x, f.source.y, 1);
    layer.appendChild(dot);
    requestAnimationFrame(() => {
      dot.style.transform = place(f.target.x, f.target.y, 1);
    });
    flowMark(f.target, f.kind, FLOW_TRAVEL_MS);
    setTimeout(() => { dot.style.opacity = "0"; },
      FLOW_TRAVEL_MS);
    setTimeout(() => dot.remove(),
      FLOW_TRAVEL_MS + FLOW_FADE_MS);
  }
}
// The flyout (#951, the Author's direction of 2026-12-17:
// "When tapping a node, can the info open in a flyout/popout
// window so the user doesn't have to scroll to see it?"): a
// tap opens the node's panel as a popout anchored at the
// node itself — the panel's content (its line, its PRs with
// CI, its state) rendered at the tap, in a fixed window
// clamped inside the screen at phone width, dismissible by
// its close button, a second tap on the node, a tap on the
// tree's background, or Escape. The page never scrolls to
// show it. The anchor is computed from the node's layout
// place under the current fit (anchorPanel), so it follows
// the fitted coordinates at any scale; a re-render re-anchors
// it to its node's place under the new fit. The bottom panels
// and monitors stand as they are — the flyout is the node's
// own surface, not their replacement.
function closePanel() {
  selectedId = null;
  document.getElementById("nodepanel").hidden = true;
}
function anchorPanel(n) {
  const panel = document.getElementById("nodepanel");
  const box = document.getElementById("tree");
  if (!box) return;
  // The node's place on the screen is its layout place under
  // the fit: the tree box's own rect, plus the fit's
  // translation, plus the place scaled by the fit's scale.
  // The scale is an input here, not a measurement — the
  // anchor follows the fitted coordinates exactly, at any
  // depth of fit.
  const br = box.getBoundingClientRect();
  const f = treeFit || { s: 1, tx: 0, ty: 0 };
  const cx = br.left + f.tx + n.x * f.s;
  const cy = br.top + f.ty + n.y * f.s;
  const reach = 20 * f.s + 8;
  const pw = panel.offsetWidth, ph = panel.offsetHeight;
  const vw = window.innerWidth, vh = window.innerHeight;
  let left = cx + reach + 2;
  if (left + pw > vw - 8) left = cx - reach - pw - 2;
  if (left < 8) left = Math.max(8, vw - pw - 8);
  let top = cy - 6;
  if (top + ph > vh - 8) top = vh - ph - 8;
  if (top < 8) top = 8;
  panel.style.left = left + "px";
  panel.style.top = top + "px";
}
function togglePanel(id) {
  const panel = document.getElementById("nodepanel");
  if (selectedId === id && !panel.hidden) {
    closePanel();
    return;
  }
  selectedId = id;
  const n = nodeById.get(id);
  if (n) showPanel(n, Date.now());
}
function showPanel(n, now) {
  const panel = document.getElementById("nodepanel");
  const st = nodeState(n);
  panel.hidden = false;
  const style = n.kind === "root"
    ? { h: 45, s: 72, l: 46 } : (n.style || n.desk.style);
  panel.style.setProperty("--dh", style.h);
  panel.style.setProperty("--ds", style.s + "%");
  panel.style.setProperty("--dl", style.l + "%");
  const head = el("div", "npanel-head");
  // The card's figure carries the node's own form (GR
  // #1344): the Orchestrator's circle, a seat's triangle,
  // a job holder's diamond, a place head's square — the
  // lane's head with the desks' — and the points'
  // circles.
  const fig = el("span",
    "fig " + (n.kind === "root" ? "circle"
      : n.kind === "journal" ? "ledger"
      : n.kind === "worker"
        ? (n.w.jobHolder ? "diamond"
          : n.w.readonly ? "tri hollow" : "tri")
        : n.kind === "gpu" ? "square"
          : n.kind.indexOf("gpu") === 0 ||
            n.kind.indexOf("trigger") === 0
            ? "circle" : "square"));
  if (n.kind === "worker") {
    fig.style.setProperty("--wl", n.w.shade + "%");
  }
  if (n.kind === "root") {
    fig.style.background = "#0b0b0d";
    fig.style.border = "1px solid #ece9e0";
  }
  if (n.kind === "journal") {
    // The ledger's treatment, as on its point (GR #1515).
    fig.style.background = "#0b0b0d";
    fig.style.border = "1px solid #ece9e0";
  }
  head.appendChild(fig);
  head.appendChild(el("span", "npanel-name", n.label));
  // No role word in the head (#1242): the figure and the
  // name already say what the point is; the word stood as
  // furniture on every card, and its place in the row is
  // part of what pushed the state word past the card's
  // edge on the finding's capture.
  head.appendChild(el("span", "state " + st.cls, st.word));
  const close = el("button", "npanel-close", "×");
  close.type = "button";
  close.setAttribute("aria-label", "Close panel");
  close.addEventListener("click", closePanel);
  head.appendChild(close);
  panel.replaceChildren(head);
  panel.appendChild(n.kind === "worker"
    ? workerPanelBody(n, now)
    : n.kind === "formation"
      ? formationPanelBody(n, now)
      : n.kind.indexOf("gpu") === 0
        ? gpuPanelBody(n, now)
        : n.kind.indexOf("trigger") === 0
          ? triggerPanelBody(n, now)
          : n.kind === "journal"
            ? journalPanelBody(n, now)
            : deskPanelBody(n, now));
  anchorPanel(n);
}
// A trigger point's flyout (#1233): the card's facts —
// its standing state, its last firing, its cadence, its
// routing (#1246) — one tap away in the scene, as the
// lane's points carry their channel's account.
function triggerPanelBody(n, now) {
  const box = el("div");
  const { row, f } = n.trig;
  const st = nodeState(n);
  box.appendChild(el("p", "counts",
    "Standing as: " + st.word + (f
      ? " — last firing " + ago(f.at, now) + " · " +
        fmtDay.format(new Date(tsMs(f.at)))
      : " — no firing recorded")));
  if (f && f.detail) {
    box.appendChild(el("p", "counts", f.detail));
  }
  box.appendChild(el("p", "counts", row.cadence));
  box.appendChild(el("p", "counts", row.routing));
  if (row.note) box.appendChild(el("p", "counts", row.note));
  return box;
}
// The journal point's flyout (GR #1515): the record's
// own account of itself — how much landed in the
// window, at what rate, what landed last, and of what
// kinds — the intake its face carries in short, in
// full here, as the lane's points carry their channel's
// account.
function journalPanelBody(n, now) {
  const box = el("div");
  const j = n.journal || { total: 0, window: 0, lastHour: 0,
    latest: null, kinds: [] };
  box.appendChild(el("p", "counts",
    "The chain's record: every firing, movement and " +
    "receipt the house's work leaves stands written " +
    "here, in the order it landed. The routes the " +
    "census names as journal only land at this point."));
  box.appendChild(el("p", "counts",
    j.total
      ? j.total + " entries — " +
        (j.window != null ? j.window : j.total) +
        " in the last 24 hours · " +
        j.lastHour + " in the last hour"
      : "No entries yet."));
  if (j.latest) {
    box.appendChild(el("p", "counts",
      "Latest: " + j.latest.type + " — " +
      ago(j.latest.at, now) + " · " +
      fmtDay.format(new Date(tsMs(j.latest.at)))));
  }
  if (j.kinds && j.kinds.length) {
    const list = el("ul");
    for (const k of j.kinds) {
      const li = el("li");
      li.appendChild(document.createTextNode(
        k.type + " — " + k.count));
      list.appendChild(li);
    }
    box.appendChild(list);
  }
  return box;
}
function gpuPanelBody(n, now) {
  const box = el("div");
  const g = n.gpu;
  // The channel in plain words (#951): who holds it and on
  // what class, what stands staged behind the tenant, and —
  // at rest — what the journal itself says about the rest.
  // The journal carries no wait identity for a rest: that is
  // a named supply gap, recorded on #951, and the panel
  // says so rather than inventing a name for the wait.
  if (g.queueRead && g.queueRead.state === "unreadable") {
    box.appendChild(el("p", "counts",
      "The queue read failed" +
      (g.queueRead.at ? " " + ago(g.queueRead.at, now) : "") +
      " — the channel's tenant is unknown, not idle." +
      (g.queueRead.summary ? " " + g.queueRead.summary : "")));
  } else if (g.tenant) {
    box.appendChild(el("p", "counts",
      "On the channel: " + g.tenant.title + " — " +
      gpuClassWord(g.tenant) + " work" +
      (g.tenant.startedAt
        ? ", on it for " + span(g.tenant.startedAt / 1000, now) : "") +
      // The job's issue where its record states one; the
      // case stated where it does not (#1241) — the same
      // statement the staged list makes below.
      (g.tenant.issue ? " · " + g.tenant.issue
        : " · its record names no issue for this work")));
  } else if (g.held) {
    box.appendChild(el("p", "counts",
      "No tenant, and work stands staged in the feeder, " +
      "not running. Whether the feeder holds it on a live " +
      "wait or it waits unfed, the journal does not say — " +
      "the wait's identity is a supply gap, recorded on " +
      "#951. An idle lane with work waiting unfed is the " +
      "defect the standing GPU rule names; a feeder holding " +
      "on a live wait is a rest. The graph shows the staged " +
      "work and the still lane; it does not choose between " +
      "those readings on evidence it does not carry."));
  } else {
    box.appendChild(el("p", "counts",
      "At rest: no tenant, nothing staged." +
      (g.idle && g.idle.summary
        ? " The journal's own read: " + g.idle.summary + "." : "") +
      " The journal names no wait for this rest — that " +
      "identity is a supply gap, recorded on #951."));
  }
  if (g.staged.length) {
    const list = el("ul");
    for (const j of g.staged) {
      const li = el("li");
      li.appendChild(document.createTextNode(
        "Staged: " + j.title + " — " + gpuClassWord(j) +
        (j.issue ? " · " + j.issue
          : " · its record names no issue for this work")));
      list.appendChild(li);
    }
    box.appendChild(list);
  }
  return box;
}
function deskPanelBody(n, now) {
  const box = el("div");
  const d = n.desk;
  if (!d && !(n.deskItems || []).length) {
    box.appendChild(el("p", "counts",
      "No signal from this desk in the journal yet."));
    return box;
  }
  // The root may carry work no desk owns (deskItemsOf's
  // null key): its accounting then stands on the items
  // alone, with no desk's workers or last movement to name.
  const os = deskOpenState(d || { workers: [] }, n.deskItems);
  const openWorkers = d ? d.workers.filter(w => w.open) : [];
  box.appendChild(el("p", "counts",
    openWorkers.length +
    (openWorkers.length === 1 ? " worker" : " workers") +
    " with work in hand" +
    (os.mv ? " · " + os.mv + " moving" : "") +
    (os.wt ? " · " + os.wt + " waiting" : "") +
    (os.bk ? " · " + os.bk + " blocked" : "") +
    (d && d.last ? " · last movement " + ago(d.last, now) : "")));
  const list = el("ul");
  for (const w of openWorkers) {
    const li = el("li");
    const face = workerFace(w);
    li.appendChild(document.createTextNode(face.name + " — "));
    if (face.item) {
      li.appendChild(itemLine(face.item));
    } else if (face.activity) {
      li.appendChild(document.createTextNode(face.activity));
    } else {
      li.appendChild(document.createTextNode("nothing in hand"));
    }
    const past = linePastLabel(face.name, face.line);
    if (past) li.appendChild(el("span", "vline", past));
    list.appendChild(li);
  }
  for (const i of n.deskItems || []) {
    const c = stateClass(i);
    if (c !== "move" && c !== "wait" && c !== "blocked") continue;
    if (i.kind === "job") continue;
    const li = el("li");
    li.appendChild(itemLine(i));
    const vline = viewerLineEl(i);
    if (vline) li.appendChild(vline);
    li.appendChild(el("span", "meta",
      stateWord(stateType(i)) + " · " +
      ago(i.workLatest.occurred_at, now)));
    list.appendChild(li);
  }
  if (list.children.length) {
    box.appendChild(list);
  } else {
    box.appendChild(el("p", "counts",
      "Nothing in hand right now."));
  }
  return box;
}
// A convening's flyout (GR #1350): the proceeding it
// gathers around, the desks it gathers from, and the
// participants standing in it with their own faces — the
// same facts the graph draws, in words, one tap away as
// every node's detail stands.
function formationPanelBody(n, now) {
  const box = el("div");
  box.appendChild(el("p", "counts",
    "A convening — workers from across the house standing " +
    "together on one proceeding while the holding stands."));
  const pl = el("ul");
  const pli = el("li");
  pli.appendChild(itemLine(n.item));
  pl.appendChild(pli);
  box.appendChild(pl);
  box.appendChild(el("p", "counts",
    "From " + n.partDesks.length + " desks: " +
    n.partDesks.map(d => d.label).join(", ") + "."));
  const list = el("ul");
  for (const c of n.children) {
    if (c.kind !== "worker") continue;
    const li = el("li");
    const face = workerFace(c.w);
    li.appendChild(document.createTextNode(
      face.name + " — " + c.w.desk + " — "));
    if (face.item) {
      li.appendChild(itemLine(face.item));
    } else if (face.activity) {
      li.appendChild(document.createTextNode(face.activity));
    } else {
      li.appendChild(document.createTextNode("nothing in hand"));
    }
    const past = linePastLabel(face.name, face.line);
    if (past) li.appendChild(el("span", "vline", past));
    list.appendChild(li);
  }
  box.appendChild(list);
  return box;
}
function workerPanelBody(n, now) {
  const box = el("div");
  const w = n.w;
  const face = workerFace(w);
  // The card speaks in human terms (#951): the desk, the
  // viewer line, the current activity, and the work in hand —
  // in plain words throughout. An absence stands as a plain
  // state or as the activity that exists; the house's own
  // shorthand for its machinery never renders here.
  const start = w.open ? workerStart(w) : null;
  const segment = w.open ? workerSegment(w) : null;
  // The card's movement is the worker's own (#1222): the
  // newest event under its own name — the emissions, the
  // activity, the screen it carries — never the traffic of
  // the item in its hands, which is the work's movement and
  // stands on the item's own line below. The
  // 13:32 and 16:02 witnesses both read this line wrong the
  // other way: an item's latest event (another worker's
  // finish, an old comment) stood as the worker's movement
  // while the worker's own record stood current.
  const ownMove = face.lastMove || w.last;
  // workerStart's values stand in the fold's milliseconds;
  // span reads the raw form (the GPU tenant's call divides
  // the same way) — without the division the clock read
  // "under a minute" for every lifecycle worker, however
  // long it had stood at work (#1222, the duration item's
  // second half, found in this act's specimens).
  box.appendChild(el("p", "counts",
    w.desk +
    (w.open
      ? (start ? " · at work for " + span(start / 1000, now) : "") +
        (segment ? " · this segment " + span(segment / 1000, now) : "") +
        (ownMove ? " · last movement " + ago(ownMove, now) : "")
      : " · finished" + (ownMove
        ? " — last movement " + ago(ownMove, now) : ""))));
  // A job holder is named as what it is (GR #1408): the
  // machinery standing in its desk's place — the queue's
  // standing work, not a desk seat — and its diamond in
  // the scene says the same at a glance.
  if (w.jobHolder) {
    box.appendChild(el("p", "counts",
      "A job holder: machinery standing in " + w.desk +
      "'s place — the queue's work, not a desk seat."));
  }
  // A read-only worker is named as what it is (GR
  // #1455): the audit-and-registering class — it stands
  // in the scene in its hollow form, present on the
  // page and outside the pool's counted set, and its
  // card says the same in words.
  if (w.readonly) {
    box.appendChild(el("p", "counts",
      "A read-only worker: audits and registers — it " +
      "stands in the scene, outside the pool's counted " +
      "set."));
  }
  // A worker stopped on a flag is named as what it is
  // (GR #1693): the stop is a state on its record — the
  // flag's species, the act it blocked, the tree the seat
  // stood in — not a silence, and its card says the same
  // in words, with the span the stop has stood for.
  if (w.flagStop) {
    box.appendChild(el("p", "counts",
      "Stopped on a flag — " + w.flagStop.species +
      " · the act it blocked: " + w.flagStop.act +
      " · in " + w.flagStop.tree +
      " · stopped " + ago(w.flagStop.at, now) + "."));
  }
  // The worker's GUIP phase (#1079), named with the kind of
  // read it is: the worker's own statement, or the page's
  // coarse read of its standing work — the two are never
  // dressed as each other, here or anywhere on the page.
  if (w.open) {
    const ph = workerPhase(w, lastItems);
    if (ph) {
      box.appendChild(el("p", "counts",
        "Phase: " + PHASE_WORDS[ph.phase] +
        (ph.source === "stated"
          ? " — stated by the worker"
          : " — the page's read of its standing work")));
    }
  }
  // The worker's door (#1162), where its desk stated one:
  // the batch it was dispatched in, in plain words — the
  // dispatching desk's own statement, as the stated phase
  // is the worker's. A worker whose desk named no batch
  // has no line here: the absence is the record's, stated
  // by there being nothing to state.
  const door = workerDoor(w);
  if (door) {
    box.appendChild(el("p", "counts",
      "Door: " + door + " — stated by the dispatching desk"));
  }
  const past = linePastLabel(n.label, face.line);
  if (past) box.appendChild(el("span", "vline", past));
  // One saying of the same text (#1242): where the current
  // activity restates the worker's line — the same text, or
  // one standing inside the other — the card shows it once,
  // as the line; the "Now:" line stands when it says
  // something the line does not. (On the finding's capture
  // the card carried its text twice in full: the line, and
  // the activity restating it.)
  if (face.activity && !restatesLine(face.activity, face.line)) {
    box.appendChild(el("p", "activity", "Now: " + face.activity));
  }
  // The worker's screen text (#1169), where it stands fresh:
  // the app screen's title for the worker, with its thread's
  // status title where one stands and differs — the
  // runtime's generated presentation of the work, standing
  // as its own line beside the authored line and the
  // journal's activity, displacing neither.
  if (face.screen) {
    box.appendChild(el("p", "activity",
      "Screen: " + face.screen +
      (face.screenStatus && face.screenStatus !== face.screen
        ? " — " + face.screenStatus : "")));
  }
  if (face.item) {
    box.appendChild(itemLine(face.item));
    box.appendChild(el("span", "meta",
      "its last movement " + ago(face.item.latest.occurred_at, now) +
      " · " + stateWord(stateType(face.item) ||
        face.item.latest.type)));
  }
  // The worker's PRs and their CI (#951, the Author's
  // direction of 2026-12-17 18:07 CST): each associated PR
  // stands with its journal state, and its CI line is filled
  // by the live read (resolveLive) in pr-verify's semantics —
  // green, still running, or red with the failing checks
  // named. A worker the journal ties to no PR says so
  // plainly.
  const prs = workerPrs(w, lastItems);
  if (prs.length) {
    for (const pr of prs) {
      const line = el("span", "prline");
      line.appendChild(document.createTextNode(
        "PR #" + pr.number + " — " + (pr.prState || "in review") +
        " · "));
      if (pr.prState === "merged") {
        line.appendChild(el("span", "ci-green", "merged"));
      } else if (pr.prState === "closed") {
        line.appendChild(el("span", "ci-red", "closed unmerged"));
      } else {
        // Seeded from the last live read where one stands
        // (ciCache): a flyout opened after the read resolved
        // shows the verdict it already carries, not a
        // perpetual "reading…" the node's own mark
        // contradicts.
        const cached = ciCache.get(pr.repo + "#" + pr.number);
        const ci = cached
          ? el("span", cached.cls, cached.word)
          : el("span", "ci-running", "CI reading…");
        ci.dataset.ciFor = pr.repo + "#" + pr.number;
        line.appendChild(ci);
      }
      box.appendChild(line);
    }
  } else {
    box.appendChild(el("p", "counts",
      "No PR yet — the journal names none for this work."));
  }
  if (!face.item && !face.activity) {
    box.appendChild(el("p", "counts",
      w.open ? "Nothing in hand right now."
        : "The work it did stands in the journal."));
  }
  return box;
}

// An item's viewer line as its own element (#951): the plain-
// language sentence an outside viewer reads on the item's
// face — in its flyout, and travelling with its worker in
// the scene (§6.3's travelling text: the line lives with
// the worker, never collected into a feed of its own). The
// line's provenance stands in the feed (`line_source`) for
// any reader to check; the page does not badge it.
function viewerLineEl(item) {
  if (!item.line) return null;
  return el("span", "vline", item.line);
}
// An item's title in a line: the journal's own title where an
// opening movement carried one, shortened; where it carries
// none, the span stands empty under its data-title-for key
// until the live GitHub resolution fills it. A line never
// borrows an event's summary to fill the space (#951 D3).
function titleSpan(item) {
  const span = el("span", null,
    item.title ? " " + shortTitle(item.title) : "");
  span.dataset.titleFor = item.repo + "/" + item.number;
  return span;
}
// An in-hand line (#951 D3): repo, number, short title —
// nothing else. A queue job's line is its title, the name its
// own record carries; a job with no title names its kind
// plainly (#1425).
function itemLine(item) {
  const span = el("span");
  if (item.kind === "job") {
    span.appendChild(document.createTextNode(
      item.title || kindName(item.kind)));
    return span;
  }
  if (item.repo) span.appendChild(el("span", "repo", item.repo));
  span.appendChild(refLink({ number: item.number, url: item.url }));
  span.appendChild(titleSpan(item));
  span.appendChild(liveChip(item.repo + "/" + item.number));
  return span;
}

// A PR's CI verdict from its check runs, in pr-verify's
// semantics (#951): the newest cluster per check name — a
// cluster being one workflow run's runs of that name —
// failures dominating, settled runs only. Red names its
// failing checks; a name whose newest cluster still stands
// open reads as still running; no runs at all reads as no
// checks read, never as green.
function ciVerdict(runs) {
  const byName = new Map();
  for (const r of runs || []) {
    const m = /runs\\/(\\d+)/.exec(r.details_url || "");
    const cluster = m ? m[1] : String(r.started_at || "");
    if (!byName.has(r.name)) byName.set(r.name, new Map());
    const clusters = byName.get(r.name);
    if (!clusters.has(cluster)) clusters.set(cluster, []);
    clusters.get(cluster).push(r);
  }
  if (!byName.size) return { word: "CI: no checks read", cls: "" };
  const failing = [];
  let running = false;
  for (const [name, clusters] of byName) {
    let newest = null, newestAt = "";
    for (const [key, rs] of clusters) {
      const at = rs.map(r => r.started_at || "").sort().pop() || "";
      if (at >= newestAt) { newestAt = at; newest = rs; }
    }
    if (newest.some(r => ["failure", "timed_out",
        "action_required", "startup_failure"]
        .includes(r.conclusion))) {
      failing.push(name);
    } else if (newest.some(r => r.status !== "completed")) {
      running = true;
    }
  }
  if (failing.length) {
    return { word: "CI red — failing: " + failing.join(", "),
      cls: "ci-red" };
  }
  if (running) return { word: "CI still running", cls: "ci-running" };
  return { word: "CI green", cls: "ci-green" };
}

function resolveLive(items, folded) {
  const wanted = new Map();
  for (const item of items.values()) {
    // Only GitHub items resolve live; a queue job has no
    // GitHub state to read and must not be fetched as one.
    if (item.kind === "job" || item.number == null) continue;
    wanted.set(item.repo + "/" + item.number, item);
  }
  const keys = [...wanted.keys()];
  let settled = 0, read = 0;
  // The per-item chips carry the live read on the items
  // themselves; the page keeps one quiet freshness line (the
  // journal's), and no second summary line stands.
  const finish = () => {};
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
        if (data.title) {
          document.querySelectorAll('[data-title-for="' + key + '"]')
            .forEach(n => { n.textContent = " " + shortTitle(data.title); });
        }
      })
      .catch(() => { /* the line stands on the journal's record */ })
      .finally(() => { settled += 1; if (settled === keys.length) finish(); });
  }
  // The workers' PRs' CI (#951): for each PR the journal
  // ties to an open worker's work — and only those, so the
  // read stays the size of the open set — fetch the PR's
  // head and its check runs, and fill every CI line the
  // panels and pop-ups carry for it. A failed read leaves
  // the line at its journal state; nothing is invented.
  if (!folded || !folded.workers) return;
  const ciWanted = new Map();
  for (const w of folded.workers.values()) {
    if (!w.open) continue;
    for (const pr of workerPrs(w, items)) {
      if (pr.prState === "merged" || pr.prState === "closed") {
        continue;
      }
      ciWanted.set(pr.repo + "#" + pr.number, pr);
    }
  }
  for (const pr of ciWanted.values()) {
    const key = pr.repo + "#" + pr.number;
    fetch("https://api.github.com/repos/" + OWNER + "/" + pr.repo +
          "/pulls/" + pr.number,
          { headers: { "Accept": "application/vnd.github+json" } })
      .then(resp => { if (!resp.ok) throw new Error(resp.status); return resp.json(); })
      .then(data => fetch("https://api.github.com/repos/" + OWNER +
          "/" + pr.repo + "/commits/" + data.head.sha +
          "/check-runs?per_page=100",
          { headers: { "Accept": "application/vnd.github+json" } }))
      .then(resp => { if (!resp.ok) throw new Error(resp.status); return resp.json(); })
      .then(data => {
        const v = ciVerdict(data.check_runs || []);
        ciCache.set(key, v);
        document.querySelectorAll('[data-ci-for="' + key + '"]')
          .forEach(n => {
            n.textContent = v.word;
            n.className = v.cls;
          });
        // The same verdict repaints the worker's standing
        // indicator on its node (#951): the mark was born at
        // the journal's state, and the live read — pr-verify's
        // semantics, through ciVerdict — is what colours it.
        // A verdict with no class (no checks read) leaves the
        // mark at its journal state.
        if (v.cls) {
          document.querySelectorAll(
            '[data-ci-mark-for="' + key + '"]')
            .forEach(n => n.setAttribute(
              "class", "cimark " + v.cls));
        }
      })
      .catch(() => { /* the CI line stands at its journal state */ });
  }
}

// The settings are the settings surface's whole standing
// content (the re-derivation, #1167, as corrected by the
// witness findings, #1219): the Author's spec puts
// everything except the main panel inside the bottom UI
// controls, and the findings give those controls their
// standing form — the bottom row carries the monitor
// widget and the gear alone, and the gear's surface
// houses the animations switch and the depth buttons
// (#1080's chrome, housed). The legend stands behind
// its ? toggle at the top left, not in the dock and no
// longer in the scene. No header stands on the page: the
// feed's status stands as the tiny indicator in the top
// right (its wiring stands below, with the settings').
// No livestream control stands in this surface or
// anywhere on the page (#1449): the settings switch
// the #1400 cure housed here was the control's third
// form, and her correction of 2026-12-19 took the
// control off the page whole — the surface carries
// the animations switch and the depth buttons alone.
document.querySelectorAll(".depthbar button").forEach(btn => {
  btn.addEventListener("click", () => {
    setDepth(parseInt(btn.dataset.depth, 10), false);
    storePageSettings();
  });
});

// The layer switches (GR #1344) stand in the settings
// surface beside the depth bar, in the surface's switch
// form: the triggers switch governs every trigger point
// as a class — in its desk home, in the lane, off the
// root — the lanes switch governs the GPU lane's block,
// the GPU chain's own switch governs the chain within
// the lanes layer, and the job holders switch governs
// the holders' drawing. The desk tier carries no switch
// (GR #1818, the truth pass): the boards switch that
// governed the desk nodes' standing stands retired with
// the layer it governed. A switch changes the standing
// set, so the scene re-renders from the last feed and
// the dealing re-forms around what remains; the header's
// counts are untouched (a hidden class is hidden, not
// finished).
const trigSwitch = document.getElementById("trigswitch");
trigSwitch.addEventListener("change", () => {
  layerOn.triggers = trigSwitch.checked;
  storePageSettings();
  if (lastFeed) render(lastFeed);
});
const laneSwitch = document.getElementById("laneswitch");
laneSwitch.addEventListener("change", () => {
  layerOn.lanes = laneSwitch.checked;
  storePageSettings();
  if (lastFeed) render(lastFeed);
});
const gpuSwitch = document.getElementById("gpuswitch");
gpuSwitch.addEventListener("change", () => {
  layerOn.gpu = gpuSwitch.checked;
  storePageSettings();
  if (lastFeed) render(lastFeed);
});
const holderSwitch = document.getElementById("holderswitch");
holderSwitch.addEventListener("change", () => {
  layerOn.holders = holderSwitch.checked;
  storePageSettings();
  if (lastFeed) render(lastFeed);
});

// The settings surface (§6.5's form rule, #1207, as
// corrected by the witness findings, #1219): settings
// live in a settings surface, opened by the gear button
// standing in the bar's one row beside the monitor
// widget — the button names its act by its icon — and
// the surface carries the animations switch and the
// depth control, each setting's state showing in its
// own form. No control on the page carries a
// state-sentence: a button names its act, and state
// shows in the control's form (the depth control's
// standing stop, the switch's throw, the monitor widget
// become the panel). Animations stand off in the page's
// standing form (§6.7): the switch turns the motion
// layer on — the breathing, the pops, the travellers in
// flight — and nothing about the page's accounting
// changes with it.
const settingsBtn = document.getElementById("settingsbtn");
const settingsPanel = document.getElementById("settingspanel");
settingsBtn.addEventListener("click", () => {
  settingsPanel.hidden = !settingsPanel.hidden;
  settingsBtn.classList.toggle("on", !settingsPanel.hidden);
  if (lastFeed) render(lastFeed);
});

// The status indicator (the Author's witness findings,
// #1219): a tiny tappable dot in the top right of the
// screen — not a title block. Its colour is the feed's
// state (live, stale, down, or the muted standing dot
// before the first read and on an empty journal), and a
// tap opens the card that states the state in words —
// the feed line and, when it stands, the stale warning —
// over the scene's corner. The state is set where the
// feed line itself is set: render() at every poll, and
// load()'s failure paths.
const statusBtn = document.getElementById("statusbtn");
const statusPop = document.getElementById("statuspop");
const statusDot = document.getElementById("statusdot");
function setStatusDot(state) {
  statusDot.className = "statusdot" + (state ? " " + state : "");
}
statusBtn.addEventListener("click", () => {
  statusPop.hidden = !statusPop.hidden;
  statusBtn.classList.toggle("on", !statusPop.hidden);
});
// The legend's ? (GR #1342): the toggle stands at the
// top left, mirroring the status indicator at the top
// right; its act lives with the panel discipline above
// (toggleLegend — the tap IS Back form).
document.getElementById("legendbtn")
  .addEventListener("click", toggleLegend);
const animSwitch = document.getElementById("animswitch");
// The switch is the scene's master (GR #1494): it
// initializes from the flow state — the content motion
// is the motion it exists to still — and its act takes
// both classes with it, so one act stills the scene
// whole from the split default, and checking it wakes
// the whole motion layer as a chosen state.
animSwitch.checked = flowOn;
document.body.classList.toggle("noanim", !animOn);
document.body.classList.toggle("noflow", !flowOn);
animSwitch.addEventListener("change", () => {
  animOn = animSwitch.checked;
  flowOn = animSwitch.checked;
  document.body.classList.toggle("noanim", !animOn);
  document.body.classList.toggle("noflow", !flowOn);
  storePageSettings();
});
// The settings that keep the Author's choice (GR #1495).
// The census is the controls standing on the surface:
// the animations switch, the depth, and the four layer
// switches. (A stored setting carrying the retired
// boards key is read past: nothing applies it, and the
// next store writes the surface as it stands.) Reset
// view is an act, not a choice. The
// first view, with nothing stored, leaves the shipped
// defaults standing and writes nothing. Livestream mode
// is not a control and is not stored.
const PAGE_SETTINGS_KEY = "signal-page-settings";
function storePageSettings() {
  try {
    localStorage.setItem(PAGE_SETTINGS_KEY, JSON.stringify({
      anim: animSwitch.checked,
      depth: depthLevel,
      triggers: !!layerOn.triggers,
      lanes: !!layerOn.lanes,
      gpu: !!layerOn.gpu,
      holders: !!layerOn.holders
    }));
  } catch (err) { /* a private window keeps the session */ }
}
function applyPageSettings() {
  let data = null;
  try {
    const raw = localStorage.getItem(PAGE_SETTINGS_KEY);
    if (!raw) return;
    data = JSON.parse(raw);
  } catch (err) { return; }
  if (!data || typeof data !== "object") return;
  if (typeof data.anim === "boolean") {
    animSwitch.checked = data.anim;
    animOn = data.anim;
    flowOn = data.anim;
    document.body.classList.toggle("noanim", !animOn);
    document.body.classList.toggle("noflow", !flowOn);
  }
  if (data.depth === 1 || data.depth === 2 || data.depth === 3) {
    setDepth(data.depth, false);
  }
  const pairs = [
    ["triggers", trigSwitch], ["lanes", laneSwitch],
    ["gpu", gpuSwitch], ["holders", holderSwitch]];
  for (const [key, input] of pairs) {
    if (typeof data[key] !== "boolean") continue;
    layerOn[key] = data[key];
    input.checked = data[key];
  }
}
applyPageSettings();
// The graph view's reset (#1239): the settings surface
// houses it with the other view settings — the button
// names its act, and the camera returns to the settled
// initial view the fit deals.
document.getElementById("resetview")
  .addEventListener("click", resetView);


// The state record, rebuilt as the fold (GR #1260): the
// host's fold serializes its output in the fold's own
// vocabulary — items, workers, desks and the channel as
// keyed records — and this adapter stands the page's maps
// back up from them, cross-linked, so every view reads the
// same objects it read from the page's own fold. A worker's
// direct list stands on the host; the fields the views
// derived from it (the face's direct half, the reference
// scan, the sort start, the past-start read) ride the
// worker's record, and the reads above take them from there.
function stateToFold(record) {
  const items = new Map();
  for (const key of Object.keys(record.items || {})) {
    const r = record.items[key];
    items.set(key, { key: r.key, repo: r.repo,
      number: r.number, kind: r.kind, url: r.url || "",
      title: r.title || "", latest: r.latest,
      workLatest: r.workLatest, prState: r.prState || "",
      desk: r.desk, worker: r.worker, events: [],
      line: r.line || "", lineSource: r.lineSource || "",
      jobStartedAt: r.jobStartedAt });
  }
  const workers = new Map();
  for (const key of Object.keys(record.workers || {})) {
    const r = record.workers[key];
    const w = { key: r.key, desk: r.desk, name: r.name,
      items: [], direct: [], last: r.last, shade: r.shade,
      lifecycles: new Map(Object.entries(r.lifecycles || {})),
      open: !!r.open, jobHolder: !!r.jobHolder,
      readonly: !!r.readonly,
      // The flag stop (GR #1693), read from the record's
      // own field: the stop the worker stands under — its
      // species, the act it blocked, its tree, its moment
      // — or nothing, where no stop stands.
      flagStop: r.flagStop || null,
      stale: !!r.stale,
      staleSince: r.staleSince ?? null, openItem: null,
      statedPhase: r.statedPhase || "",
      statedDoor: r.statedDoor || "",
      // The read-only standing (GR #1453), read from the
      // record's field where it stands — the record
      // carries it since GR #1455 landed that leg — and
      // an unmarked worker reads active, as the record's
      // own truth states (GR #1351).
      readonly: !!r.readonly, face: r.face || null,
      scanRef: r.scanRef, sortStart: r.sortStart,
      directPastStart: r.directPastStart };
    w.items = (r.items || []).map(k => items.get(k))
      .filter(Boolean);
    w.openItem = r.openItem ? (items.get(r.openItem) || null)
      : null;
    workers.set(key, w);
  }
  const desks = new Map();
  for (const name of Object.keys(record.desks || {})) {
    const r = record.desks[name];
    const d = { name: r.name, style: r.style, workers: [],
      last: r.last };
    d.workers = (r.workers || []).map(k => workers.get(k))
      .filter(Boolean);
    desks.set(name, d);
  }
  const jobs = new Map();
  const gj = (record.gpu && record.gpu.jobs) || {};
  for (const key of Object.keys(gj)) jobs.set(key, gj[key]);
  const gpu = { jobs,
    tenant: record.gpu && record.gpu.tenant
      ? (jobs.get(record.gpu.tenant) || null) : null,
    staged: ((record.gpu && record.gpu.staged) || [])
      .map(k => jobs.get(k)).filter(Boolean),
    idle: record.gpu ? record.gpu.idle : null,
    rest: record.gpu ? record.gpu.rest : true,
    held: record.gpu ? record.gpu.held : false };
  return { items, desks, workers, gpu };
}

// The page's data path (#1223, the Author's mechanism
// direction of 2026-12-18 12:40 CST): staged gathers and
// delta gathers, never a whole-window fetch after the first
// staged load. The journal's sequence is the cursor: the
// endpoint serves each event's seq and the head seq as
// `latest`. The first load takes the newest slice and
// paints from it; backfill stages walk the window behind
// the paint until it stands whole; from then on a
// long-polled delta gather — the endpoint's wait form,
// woken by the journal's own appends — applies only the
// events since the cursor to the standing scene. An
// endpoint that does not yet serve the sequence (the
// standing deployment, until it upgrades onto this build)
// is read by its shape and the page lives the old
// whole-feed life against it, whole: the published page
// stays correct on either contract.
//
// The state life (GR #1260) stands ahead of that path: the
// first load asks the endpoint for its state form, and an
// endpoint that serves it is lived against the record —
// the first answer is the standing state whole, no backfill
// stands behind the paint, and staying current costs
// patches (the changed records, the removals, the fresh
// aggregates) plus the transient movements, on the same
// long-poll wake. An endpoint that does not serve the state
// form — the standing deployment, until it upgrades onto a
// release carrying this build — is read by its shape, and
// the page lives the staged/delta life below against it,
// whole: the legacy whole-feed life remains as the read of
// a deployment that does not yet serve the state form, in
// Batch A's stated fallback form.
const FIRST_SLICE = 1500;
const BACKFILL_STAGE = 4000;
const DELTA_WAIT = 20;
let feedMode = "start";       // start | domain-try | domain | state-try | state | staged | delta | legacy
let feedEvents = [];
let feedEventIds = new Set();
let feedCursor = 0;           // the highest seq applied
let feedEarliest = 0;         // the lowest seq held
let feedServedAt = null;
let feedViewers = null;
let deltaLoopId = 0;
// The state life's standing state: the record as applied,
// the journal sequence it stands at, the long series the
// expansion fetched (keyed by the cursor it was read at),
// and whether this viewing lives the state life at all.
// The state route stands on its own constant (GR #1818): it
// is the domain life's endpoint, not a derivation from the
// feed's — the domain deployment serves this route and
// refuses the feed, so a page that derived its state route
// from the journal's would hang over a healthy serve.
const STATE_URL = "https://vincentv-laptop.tail34b98c.ts.net/state";
let stateLife = false;
// The domain life's standing state (GR #1818): whether this
// viewing lives it, the presentation generation the page
// stands at, and the newest domain answer's served moment
// (the liveness read's freshness, kept by every answer the
// prepared poll takes, applied or not).
let domainLife = false;
let domainCursor = null;
let domainServedAt = null;
let stateRecord = null;
let stateCursor = 0;
let stateLong = null;
let stateLongFlight = false;
let stateLoopId = 0;
let scrubToken = 0;
function stateShapeOk(data) {
  return !!(data && data.envelope === "signaling-state/1" &&
    data.state && typeof data.latest === "number");
}
function fetchState(query) {
  return fetch(STATE_URL + (query || ""), { cache: "no-store" })
    .then(resp => {
      if (!resp.ok) throw new Error(resp.status);
      return resp.json();
    });
}
function fetchStatePoint(tMs) {
  return fetchState("?at=" + (tMs / 1000)).then(data => {
    if (!data || typeof data.desks !== "number" ||
        typeof data.workers !== "number") {
      throw new Error("the point answer is not in the shape the contract states");
    }
    return data;
  });
}
function fetchLongSeries() {
  if (!stateLife || stateLongFlight) return;
  if (stateLong && stateLong.latest === stateCursor) return;
  stateLongFlight = true;
  fetchState("?series=long")
    .then(data => {
      stateLongFlight = false;
      if (data && data.series && data.series.pts) {
        stateLong = { latest: data.latest, series: data.series };
        if (lastFeed) render(lastFeed);
      }
    })
    .catch(() => { stateLongFlight = false; });
}
function stateFeedObject(transients) {
  return { envelope: "signaling-journal/1",
    served_at: feedServedAt, viewers: feedViewers,
    events: transients || [], state: stateRecord };
}
function noteJournal(data, consumed) {
  if (typeof data.latest === "number") journalMark = data.latest;
  else if (typeof data.to === "number") journalMark = data.to;
  if (typeof consumed === "number") consumedSeq = consumed;
}
function applyStateAnswer(data) {
  feedServedAt = data.served_at;
  if (typeof data.viewers === "number") feedViewers = data.viewers;
  // Every state answer carries the view scope (GR #1323):
  // the deployment's desk names, or null for the whole
  // house. The page reads it from each answer as it
  // arrives — a scope that changes narrows or widens the
  // next drawing with it.
  if ("view_scope" in data) viewScope = data.view_scope || null;
  stateRecord = data.state;
  stateCursor = data.latest;
  noteJournal(data, data.latest);
  clearReconnecting();
  render(stateFeedObject([]));
}
// ------------------------------------------------------------------
// The domain life (GR #1818): the page lived whole against
// the read layer's prepared presentation state — the domain
// document the redesign's serve answers at the state route
// (GR #1767's composition, GR #1769's cutover, GR #1813's
// separated serve). The Work panel and the Board have bound
// that document since GR #1732; this life extends the same
// binding to the whole page: the scene, the monitors, and
// the triggers draw from the document's rows, and no part
// of the page fetches or derives from the journal feed,
// which the domain deployment refuses with the retirement
// named. The boot reads the first answer by its shape, as
// every life on this page is read: an answer in the domain
// document's shape (preparedShapeOk — the panels' own gate)
// takes this life; any other answer falls to the state and
// feed lives below, which stand as the read of a deployment
// that still serves the journal form. Against the domain
// serve only this life can engage.
//
// The document replaces the record whole at each applied
// answer (the GR #1732 principle): the page accumulates
// nothing, keeps no cursor, and asks for no patch — the
// prepared poll (gatherPrepared, the panels' own poll)
// carries the answers, and an answer whose generation has
// not moved is not re-applied. What the document does not
// carry stands absent, never reconstructed: no event
// history (the flyouts show the standing facts alone).
// The window series stands in the answer's own member,
// read from the layer's samples table (GR #1818, the
// truth pass). A worker's aged standing is consumed from
// the row as the layer states it (GR #1822's condition,
// which its build states on the row) and derived by the
// page never — each absence is the layer's own statement,
// read as it stands.
function domainShapeOk(data) {
  return preparedShapeOk(data);
}
// The domain document in the record's shape: the scene's
// fold (stateToFold) and the evidence reads speak the
// record's keyed form, so the adapter states the document's
// rows in it — desks placed by the workers' own desk names
// and the items' holders, the open set the layer states
// (a worker standing open under a desk), an item standing
// where a claim or a worker's own current_item names it,
// the counts the document's own extents (the prepared
// panels' arithmetic, carried on the record so the bar
// reads them, never re-derives them — GR #1478).
function domainToRecord(state, data) {
  const byId = new Map();
  for (const w of state.workers || []) byId.set(w.id, w);
  const itemKey = (name, number) => name + "#" + number;
  const items = {};
  const addItem = (row, kind) => {
    const key = itemKey(row.repo_name, row.number);
    if (!items[key]) {
      items[key] = { key,
        repo: row.repo_owner + "/" + row.repo_name,
        number: row.number, kind,
        url: "https://github.com/" + row.repo_owner + "/" +
          row.repo_name +
          (kind === "pr" ? "/pull/" : "/issues/") + row.number,
        title: row.title || "",
        latest: row.claimed_at || null,
        workLatest: row.claimed_at || null,
        prState: kind === "pr" ? (row.state || "") : "",
        desk: null, worker: null, line: "", lineSource: "",
        jobStartedAt: row.claimed_at || null };
    }
    return items[key];
  };
  // A claim is the item's standing tie to its holder: the
  // item stands with the holder's name and desk whether or
  // not the holder still stands — desk-level work in hand,
  // in the fold's own terms. A finished holder stands
  // outside the current set the document carries (GR
  // #1843), so its desk rides the issue row itself, stated
  // there beside its name.
  for (const i of state.issues || []) {
    if (!i.is_claimed || i.claimed_by == null) continue;
    const it = addItem(i, "issue");
    const holder = byId.get(i.claimed_by);
    it.worker = holder ? holder.name
      : (i.claimed_by_name || null);
    it.desk = holder ? holder.desk_name
      : (i.claimed_by_desk_name || null);
  }
  const stops = new Map();
  for (const f of state.flag_stops || []) {
    if (f.open) stops.set(f.worker_id, f);
  }
  const workers = {};
  const desks = {};
  const deskOf = (name) => {
    if (!desks[name]) {
      desks[name] = { name, style: deskStyle(name),
        workers: [], last: null };
    }
    return desks[name];
  };
  for (const w of state.workers || []) {
    if (w.standing !== "open" || w.parent_id == null) continue;
    const key = "w" + w.id;
    const held = [];
    let openItem = null;
    for (const i of state.issues || []) {
      if (i.is_claimed && i.claimed_by === w.id) {
        const k = itemKey(i.repo_name, i.number);
        held.push(k);
        openItem = k;
      }
    }
    if (!held.length && w.current_item) {
      // The worker's own statement of its work in hand, in
      // the key's form (Repo#number): the item it names
      // stands where the corpus carries it.
      const m = /^(.+)#(\\d+)$/.exec(w.current_item);
      if (m) {
        const num = Number(m[2]);
        const irow = (state.issues || []).find(i =>
          i.repo_name === m[1] && i.number === num);
        const prow = irow ? null : (state.pull_requests || [])
          .find(p => p.repo_name === m[1] && p.number === num);
        const row = irow || prow;
        if (row) {
          const it = addItem(row, irow ? "issue" : "pr");
          if (!it.worker) {
            it.worker = w.name;
            it.desk = w.desk_name;
          }
          held.push(it.key);
          openItem = it.key;
        }
      }
    }
    // The seat's last movement is the row's own stamp
    // (GR #1891): the layer states it on every row, and
    // the record takes it from there — the held items'
    // latest stands as the fallback for a document
    // whose layer does not carry the stamp, and as the
    // later of the two where both stand.
    let last = w.last_movement || null;
    for (const k of held) {
      const t = items[k] && items[k].latest;
      if (t && (!last || t > last)) last = t;
    }
    const stop = stops.get(w.id);
    workers[key] = { key, desk: w.desk_name, name: w.name,
      items: held, direct: [], last, shade: undefined,
      lifecycles: {}, open: true, jobHolder: false,
      readonly: false,
      flagStop: stop ? { species: stop.species,
        act: stop.act || "", tree: stop.tree || "",
        at: stop.stopped_at } : null,
      // The aged standing, consumed as the layer states
      // it (GR #1818, the truth pass): the page's form
      // for a worker standing open but not running
      // stands in the scene (the dimmed form, the dashed
      // halo, the state named in the node's own label —
      // GR #1365's form, which the journal life's fold
      // feeds from its own derivation). The domain life
      // takes the standing from the document's row, in
      // the record's own fields, and derives none of
      // its own: the condition itself — a worker row
      // standing open with no sign of life, and the
      // launcher's death write — is GR #1822's build,
      // whose prepared views state it on the row (the
      // stale flag and its moment, the died standing
      // with its exit state). A document from a layer
      // not yet carrying the fields reads unaged, which
      // is the boundary stated on #1818's face: the
      // page says a worker is unaccounted the moment
      // the layer states it, and not before.
      stale: w.stale === true,
      staleSince: w.stale ? (w.stale_since || null) : null,
      // The quiet's ground, as the layer states it on
      // the row (GR #1931): the wait's kind and its
      // object, carried for every open worker so the
      // stale rendering names what the seat waits on
      // beside the quiet's duration.
      quietKind: w.quiet_kind || null,
      quietObject: w.quiet_object || null,
      openItem,
      statedPhase: "", statedDoor: "", face: null,
      scanRef: undefined, sortStart: undefined,
      directPastStart: undefined };
    const d = deskOf(w.desk_name);
    d.workers.push(key);
    if (last && (!d.last || last > d.last)) d.last = last;
  }
  for (const key of Object.keys(items)) {
    const it = items[key];
    if (it.desk && !desks[it.desk]) deskOf(it.desk);
  }
  // The shades, dealt as the fold deals them (the
  // journal fold's closing act, per desk in the
  // workers' standing order): the record this adapter
  // states is the only one the domain life's drawing
  // reads, and a worker whose shade stands unstated
  // paints in no colour at all — its triangle takes the
  // drawing's default black, and its edge and its
  // working halo read the same shade through the same
  // helper, so the one unstated field stood the scene
  // with black, unconnected, unbreathing workers over
  // a full record (GR #1818 visual QA).
  for (const d of Object.values(desks)) {
    d.workers.forEach((key, i) => {
      const w = workers[key];
      if (w) w.shade = SHADE_STEPS[i % SHADE_STEPS.length];
    });
  }
  // The channel: the resource queue's gpu entries, in the
  // lane's own shape — a started entry is the tenant, the
  // queued stand staged, each a job in the lane's terms
  // (its title, its sourced start, the issue its row
  // names). The queue stands empty in the document until
  // the layer's writers carry it; the lane reads at rest,
  // as it stands.
  const jobs = {};
  let tenant = null;
  const staged = [];
  for (const q of (state.resources && state.resources.queue) || []) {
    if (q.queue !== "gpu") continue;
    const job = { title: q.worker_name || q.kind ||
        ("queue entry " + q.id),
      cls: undefined,
      startedAt: q.started_at ? tsMs(q.started_at) : null,
      issue: q.issue_number != null
        ? "#" + q.issue_number : null };
    // The tenant and the staged stand by their keys, as
    // the record states them: the fold resolves both from
    // the jobs map by key, and an object standing where a
    // key stands resolves to nothing — the channel read
    // at rest under a standing tenant (GR #1818 QA).
    const key = "q" + q.id;
    jobs[key] = job;
    if (q.state === "started") tenant = key;
    else if (q.state === "queued") staged.push(key);
  }
  const gpu = { jobs, tenant, staged, idle: null,
    rest: !tenant, held: false };
  // The triggers' evidence, from the layer's own rows: each
  // standing trigger's last firing, its outcome read from
  // the row's own marks — a last success at or after the
  // last firing reads delivered; a firing with no success
  // at or after it reads failed (the receipts rule's form:
  // the layer records the firings that stand, GR #1728).
  const fired = [];
  for (const t of state.triggers || []) {
    if (!t.last_fire_at) continue;
    const ok = t.last_success_at &&
      t.last_success_at >= t.last_fire_at;
    fired.push({ key: t.name, at: t.last_fire_at,
      outcome: ok ? "delivered" : "failed" });
  }
  // The standing rows themselves, stated beside their
  // evidence (GR #1860): the counter, the Triggers panel,
  // and the scene's trigger points read the table's rows
  // in this life — never the page's baked census, whose
  // count stood at 31 against the table's 8 while the
  // page stated it as the triggers' number. A row states
  // what the table carries: its name, its last failed
  // firing and its count of them (the layer's
  // trigger_fires are failed firings, each carrying its
  // error), and its last success. The trigger's config
  // is its machinery's, not its standing, and the record
  // does not carry it into the panel's terms.
  const standingRows = [];
  for (const t of state.triggers || []) {
    standingRows.push({ key: t.name, name: t.name,
      standing: true,
      lastFireAt: t.last_fire_at || null,
      lastSuccessAt: t.last_success_at || null,
      failedFires: t.failed_fires || 0 });
  }
  let openWorkers = 0;
  for (const k of Object.keys(workers)) openWorkers += 1;
  return { items, workers, desks, gpu,
    counts: { workers: openWorkers,
      desks: Object.keys(desks).length },
    triggers: { fired, webhooks: {}, reported: null,
      rows: standingRows },
    figures: state.figures || {},
    // The monitors' series, as the serve states it
    // (GR #1818, the truth pass): the answer carries
    // the series read from the layer's samples table —
    // the sibling read with its own cadence — and the
    // record binds it whole, as the state life binds
    // its host's series. An answer carrying no series
    // member is a deployment whose serve does not yet
    // carry the read: the empty window frame stands,
    // as it stood before the read landed.
    series: (data.series && Array.isArray(data.series.pts))
      ? { t0: data.series.t0, t1: data.series.t1,
          pts: data.series.pts }
      : { t0: (data.served_at - 600) * 1000,
          t1: data.served_at * 1000, pts: [] },
    journal: null, windowEvents: 0 };
}
function domainFeedObject(data) {
  const record = domainToRecord(data.state, data);
  // The monitors' trace in this life is the served
  // series the adapter binds above (GR #1818, the
  // truth pass): the trace the heart monitors draw is
  // the layer's own samples, served with the answer —
  // it covers the serve's history, not this viewing's
  // watch, and it stands whole from the first answer.
  // The page-side accumulation that stood here (the
  // visual QA's workaround, built when the layer was
  // read as carrying no series) stands retired in the
  // same act: the monitors load from the derived
  // table now, and no second generation of their
  // loading stands beside the served read.
  return { envelope: "signaling-state/1",
    served_at: data.served_at, viewers: data.viewers,
    events: [], state: record,
    domain: true };
}
function applyDomainAnswer(data) {
  domainLife = true;
  feedServedAt = data.served_at;
  domainServedAt = data.served_at;
  if (typeof data.viewers === "number") feedViewers = data.viewers;
  if ("view_scope" in data) viewScope = data.view_scope || null;
  domainCursor = data.presentation.generation;
  clearReconnecting();
  render(domainFeedObject(data));
}
function patchUnusable(data) {
  return !data || data.reset || data.gap || !data.patch;
}
function applyPatchAnswer(data) {
  if (patchUnusable(data) || !stateRecord) {
    reloadState();
    return;
  }
  feedServedAt = data.served_at;
  if (typeof data.viewers === "number") feedViewers = data.viewers;
  if ("view_scope" in data) viewScope = data.view_scope || null;
  const subjects = data.subjects || {};
  const removals = data.removals || {};
  for (const section of ["items", "workers", "desks"]) {
    const changed = subjects[section] || {};
    for (const k of Object.keys(changed)) {
      stateRecord[section][k] = changed[k];
    }
    for (const k of removals[section] || []) {
      delete stateRecord[section][k];
    }
  }
  if (subjects.gpu) stateRecord.gpu = subjects.gpu;
  if (subjects.triggers) stateRecord.triggers = subjects.triggers;
  stateRecord.figures = data.figures;
  stateRecord.counts = data.counts;
  stateRecord.series = data.series;
  stateRecord.windowEvents = data.windowEvents;
  if (data.journal) stateRecord.journal = data.journal;
  stateCursor = data.to;
  noteJournal(data, data.to);
  clearReconnecting();
  render(stateFeedObject(data.transients || []));
}
// A cursor the retained window can no longer answer
// (GR #1511): do not apply that body and do not advance
// the cursor. Ask for a fresh first slice, then the
// whole record, and only then resume patches.
function reloadState() {
  const id = ++stateLoopId;
  showReconnecting();
  reconnectFlight = true;
  feedMode = "state";
  fetchState("?initial=1")
    .then(data => {
      if (id !== stateLoopId) return null;
      if (!stateShapeOk(data)) {
        throw new Error("the endpoint does not serve the state form");
      }
      stateLife = true;
      if (!data.initial) {
        clearReconnecting();
        applyStateAnswer(data);
        startStateLoop();
        return null;
      }
      return fetchState("");
    })
    .then(full => {
      if (full == null || id !== stateLoopId) return;
      if (stateShapeOk(full)) {
        clearReconnecting();
        applyStateAnswer(full);
      }
      startStateLoop();
    })
    .catch(() => {
      if (id !== stateLoopId) return;
      reconnectFlight = false;
      showReconnecting();
    });
}
function startStateLoop() {
  const id = ++stateLoopId;
  (async () => {
    while (id === stateLoopId && feedMode === "state" &&
           !document.hidden) {
      try {
        const data = await fetchState("?from_seq=" + stateCursor +
          "&wait=" + DELTA_WAIT);
        if (id !== stateLoopId || feedMode !== "state") return;
        if (!data || data.envelope !== "signaling-state/1") {
          throw new Error("the state answer is not in the shape the contract states");
        }
        if (patchUnusable(data)) {
          reloadState();
          return;
        }
        applyPatchAnswer(data);
      } catch (err) {
        if (id !== stateLoopId) return;
        await new Promise(r => setTimeout(r, 5000));
      }
    }
  })();
}
function gatherStateNow() {
  if (feedMode !== "state") return;
  fetchState("?from_seq=" + stateCursor)
    .then(data => {
      if (feedMode !== "state") return;
      if (data && !patchUnusable(data)) {
        applyPatchAnswer(data);
        startStateLoop();
        return;
      }
      reloadState();
    })
    .catch(() => startStateLoop());
}
function feedShapeOk(data) {
  return !!(data && Array.isArray(data.events) && data.served_at);
}
function seqServed(data) {
  return typeof data.latest === "number" &&
    data.events.every(e => typeof e.seq === "number");
}
function sortEvents(events) {
  events.sort((a, b) =>
    (tsMs(a.occurred_at) - tsMs(b.occurred_at)) ||
    ((a.seq || 0) - (b.seq || 0)));
  return events;
}
function mergeEvents(incoming) {
  let added = 0;
  for (const e of incoming) {
    if (e.event_id) {
      if (feedEventIds.has(e.event_id)) continue;
      feedEventIds.add(e.event_id);
    }
    feedEvents.push(e);
    added += 1;
    if (typeof e.seq === "number") {
      if (e.seq > feedCursor) feedCursor = e.seq;
      if (!feedEarliest || e.seq < feedEarliest) {
        feedEarliest = e.seq;
      }
    }
  }
  if (added) sortEvents(feedEvents);
  return added;
}
function accumulatedFeed() {
  return { envelope: "signaling-journal/1",
    served_at: feedServedAt, viewers: feedViewers,
    events: feedEvents };
}
function noteServed(data) {
  feedServedAt = data.served_at;
  if (typeof data.viewers === "number") feedViewers = data.viewers;
}
function fetchFeed(query) {
  return fetch(JOURNAL_URL + (query || ""), { cache: "no-store" })
    .then(resp => { if (!resp.ok) throw new Error(resp.status); return resp.json(); })
    .then(data => {
      if (!feedShapeOk(data)) {
        throw new Error("the journal's answer is not in the feed shape the contract states");
      }
      return data;
    });
}
function feedDown() {
  document.getElementById("feedline").textContent =
    "The live journal could not be read — nothing on this page is current.";
  const stale = document.getElementById("stale");
  stale.hidden = false;
  stale.textContent = "Journal unreadable. Treat every line below as unverified.";
  setStatusDot("down");
}
let backfillRunning = false;
async function backfill() {
  if (backfillRunning) return;
  backfillRunning = true;
  // The window stands behind the first paint in stages:
  // each stage takes the slice below the earliest seq held,
  // and the walk ends when a stage comes back short or its
  // oldest event reaches the window's start.
  while (feedMode === "staged" && feedEarliest > 1) {
    let data;
    try {
      data = await fetchFeed("?before_seq=" + feedEarliest +
        "&limit=" + BACKFILL_STAGE);
    } catch (err) {
      backfillRunning = false;
      return;  // the heartbeat retries the walk while it stands staged
    }
    noteServed(data);
    const held = feedEvents.length;
    mergeEvents(data.events);
    clearReconnecting();
    render(accumulatedFeed());
    if (data.events.length < BACKFILL_STAGE ||
        feedEvents.length === held) {
      break;
    }
    const oldest = feedEvents[0];
    if (oldest && feedServedAt &&
        tsMs(oldest.occurred_at) <=
          tsMs(feedServedAt) - 24 * 60 * 60 * 1000) {
      break;
    }
  }
  backfillRunning = false;
  if (feedMode === "staged") {
    feedMode = "delta";
    startDeltaLoop();
  }
}
// A delta that does not cover the cursor (GR #1511): the
// head moved and the events do not start at the next seq,
// or the answer is empty past the cursor. That body is
// not applied and the cursor is not advanced. The page
// takes a fresh first slice instead of skipping the hole.
function feedHasHole(data, cursor) {
  if (!data || typeof data.latest !== "number") return false;
  if (data.latest <= cursor) return false;
  const ev = data.events || [];
  if (!ev.length) return true;
  let oldest = Infinity;
  for (const e of ev) {
    if (typeof e.seq === "number" && e.seq < oldest) oldest = e.seq;
  }
  return oldest > cursor + 1;
}
function resyncFeed() {
  deltaLoopId++;
  showReconnecting();
  reconnectFlight = true;
  feedMode = "start";
  feedEvents = [];
  feedEventIds = new Set();
  feedCursor = 0;
  feedEarliest = 0;
  stateLife = false;
  load();
}
function beginReconnect() {
  if (reconnectFlight) return;
  if (feedMode === "domain") {
    // The domain life's reconnect is its own poll, taken
    // now (GR #1818): the answer clears the face or the
    // face stands reconnecting on the poll's cadence.
    showReconnecting();
    gatherPrepared();
    return;
  }
  if (feedMode === "state") {
    reloadState();
    return;
  }
  if (feedMode === "delta" || feedMode === "staged" ||
      feedMode === "legacy") {
    resyncFeed();
    return;
  }
  if (feedMode === "state-try") feedMode = "start";
  showReconnecting();
  reconnectFlight = true;
  load();
}
function applyDelta(data) {
  if (feedHasHole(data, feedCursor)) {
    resyncFeed();
    return false;
  }
  noteServed(data);
  const drew = mergeEvents(data.events);
  if (typeof data.latest === "number") {
    feedCursor = Math.max(feedCursor, data.latest);
  }
  if (drew || reconnecting) {
    clearReconnecting();
    render(accumulatedFeed());
  }
  return true;
}
function startDeltaLoop() {
  const id = ++deltaLoopId;
  (async () => {
    while (id === deltaLoopId && feedMode === "delta" &&
           !document.hidden) {
      try {
        const data = await fetchFeed("?from_seq=" + feedCursor +
          "&wait=" + DELTA_WAIT);
        if (id !== deltaLoopId || feedMode !== "delta") return;
        if (!applyDelta(data)) return;
      } catch (err) {
        if (id !== deltaLoopId) return;
        await new Promise(r => setTimeout(r, 5000));
      }
    }
  })();
}
function gatherDeltaNow() {
  if (feedMode !== "delta") return;
  fetchFeed("?from_seq=" + feedCursor)
    .then(data => {
      if (feedMode !== "delta") return;
      if (!applyDelta(data)) return;
      startDeltaLoop();
    })
    .catch(() => startDeltaLoop());
}
function load() {
  if (!JOURNAL_URL) {
    // The endpoint is not named yet: the page says so,
    // plainly, and renders the empty house — it does not fall
    // back to an export to look alive.
    render({ envelope: "signaling-journal/1", served_at: null, events: [] });
    document.getElementById("feedline").textContent =
      "The live journal endpoint is not named yet — the §13 " +
      "settlement names it, and this page lights up when it stands.";
    const stale = document.getElementById("stale");
    stale.hidden = false;
    stale.textContent = "Not connected to the live journal yet. " +
      "Nothing on this page is current.";
    setStatusDot("down");
    return;
  }
  if (feedMode === "domain") return;
  if (feedMode === "domain-try") return;
  if (feedMode === "start") {
    // The first load asks the state route for the domain
    // document first (GR #1818): the deployment the page
    // stands against serves the read layer's prepared
    // document there and refuses the feed, so the domain
    // life is tried before any journal form. The answer is
    // read by its shape, as every life on this page is read:
    // the domain document's shape takes the domain life
    // whole; any other answer — or no answer — falls to the
    // state form's try below, and from there to the feed
    // lives, which stand as the read of a deployment that
    // still serves the journal form.
    feedMode = "domain-try";
    fetchState("")
      .then(data => {
        if (feedMode !== "domain-try") return;
        if (!domainShapeOk(data)) {
          throw new Error("the endpoint does not serve the domain document");
        }
        feedMode = "domain";
        applyDomainAnswer(data);
      })
      .catch(() => {
        if (feedMode !== "domain-try") return;
        feedMode = "start";
        load();
      });
    return;
  }
  if (feedMode === "state") { gatherStateNow(); return; }
  if (feedMode === "delta") { gatherDeltaNow(); return; }
  if (feedMode === "staged") return;
  if (feedMode === "legacy") {
    fetchFeed("")
      .then(data => {
        noteServed(data);
        clearReconnecting();
        render(data);
      })
      .catch(() => {
        if (reconnecting || reconnectFlight) {
          reconnectFlight = false;
          showReconnecting();
          return;
        }
        feedDown();
      });
    return;
  }
  if (feedMode === "state-try") return;
  // The first load asks for the state form first (#1260),
  // in its bounded initial shape (#1354): the endpoint's
  // maintained slice of the present — the desks, the open
  // workers, the channel, the counts — answered inside the
  // Author's half-second, so the scene paints at once. The
  // whole record follows behind the paint as the next
  // answer, and the patch loop takes over from its head:
  // the paint is a preview of the record, derived from it,
  // never a different state. An endpoint that does not
  // serve the bounded shape answers the initial ask with
  // the whole record itself (its answer carries no initial
  // mark), and the page lives against it as it did. An
  // endpoint that does not serve the state form at all (its
  // answer is not in the state shape, or the route does not
  // stand) is read by its shape, and the page falls to the
  // staged life below, whole.
  feedMode = "state-try";
  fetchState("?initial=1")
    .then(data => {
      if (!stateShapeOk(data)) {
        throw new Error("the endpoint does not serve the state form");
      }
      feedMode = "state";
      stateLife = true;
      applyStateAnswer(data);
      if (!data.initial) {
        startStateLoop();
        return;
      }
      fetchState("")
        .then(full => {
          if (stateShapeOk(full)) applyStateAnswer(full);
        })
        .catch(() => {})
        .then(() => startStateLoop());
    })
    .catch(() => { loadStaged(); });
}
function loadStaged() {
  if (feedMode === "domain" || feedMode === "domain-try") return;
  // The staged life's first load: the newest slice, painted
  // as it lands, the window backfilled behind the paint.
  feedMode = "staged";
  fetchFeed("?limit=" + FIRST_SLICE)
    .then(data => {
      noteServed(data);
      if (!seqServed(data)) {
        // The endpoint does not serve the sequence yet: the
        // answer is the whole window in the old contract
        // (the old route ignores the query), and the page
        // lives the whole-feed life against it.
        feedMode = "legacy";
        clearReconnecting();
        render(data);
        return;
      }
      feedEvents = [];
      feedEventIds = new Set();
      feedCursor = 0;
      feedEarliest = 0;
      mergeEvents(data.events);
      feedCursor = Math.max(feedCursor, data.latest);
      clearReconnecting();
      render(accumulatedFeed());
      backfill();
    })
    .catch(() => {
      feedMode = "start";
      if (reconnecting || reconnectFlight) {
        reconnectFlight = false;
        showReconnecting();
        return;
      }
      feedDown();
    });
}
// ------------------------------------------------------------------
// The prepared life (GR #1732): the Work panel and the
// Board read the read layer's prepared presentation state.
//
// The settled design's read form (GR #1760, built by
// GR #1767): a surface draws from a prepared presentation
// state held ready and refreshed when the model changes —
// a draw is a bind, never a computation. The serve's
// state answer at the redesign's cutover is the read
// layer's own composition (domainread.read_state's
// document: the composed panels under `state`, the
// refresh's record under `presentation`), and the two
// panels this build composes — the Work panel and the
// Board, on the Author's GR #1733 answer — bind that
// document's rows as they stand. No fold of this page's
// stands between the prepared record and these panels:
// no lifecycle is re-derived, no subject rebuilt — the
// rows are read, grouped for display where the panel's
// form groups them, and rendered. Each prepared answer
// replaces the document whole; the page accumulates
// nothing, so the panels can never read a reconstruction
// the record does not hold (the GR #1478 species, closed
// by construction here).
//
// The answer is read by its shape, as every life on this
// page is: an answer that is not the prepared document —
// the standing deployment's record, until the cutover
// (GR #1769) stands the new layer up — leaves the panels
// on the lives they already live, and the prepared poll
// simply finds nothing to bind yet. The poll is the
// panels' own — and, since GR #1818, the domain life's
// carriage besides: where the page lives that life, this
// same poll's answers drive the whole page, in the domain
// life's section above.
let preparedRecord = null;
let preparedGeneration = null;
function preparedShapeOk(data) {
  return !!(data && data.state &&
    Array.isArray(data.state.workers) &&
    Array.isArray(data.state.issues) &&
    data.presentation &&
    typeof data.presentation.generation === "number");
}
function gatherPrepared() {
  fetchState("")
    .then(data => {
      if (!preparedShapeOk(data)) return;
      // The answer is the domain document: its served moment
      // is the domain life's freshness, kept by every answer
      // whether the generation moved or not (GR #1818).
      domainServedAt = data.served_at;
      const moved = preparedGeneration !==
          data.presentation.generation || !preparedRecord;
      if (moved) {
        preparedRecord = data;
        preparedGeneration = data.presentation.generation;
      }
      if (feedMode === "domain") {
        // The domain life's own poll: a moved generation is
        // applied whole (the render binds the scene, the
        // monitors, the Board, and the panels from the one
        // document); an unmoved one is not re-applied — the
        // document stands as applied, and a viewing standing
        // reconnecting clears on the answer alone.
        if (data.presentation.generation !== domainCursor) {
          applyDomainAnswer(data);
        } else if (reconnecting) {
          clearReconnecting();
          if (lastFeed) render(lastFeed);
        }
        return;
      }
      if (!moved) return;
      renderTiles(Date.now());
      renderBoardPrepared(Date.now());
    })
    .catch(() => {});
}
// The panels' headline figures in the prepared life: the
// prepared state's own extents — the standing workers and
// the open issues standing in the document the page
// holds whole. Null while no prepared answer stands, so
// the bar's widgets keep the figures of the life the
// scene is living.
function preparedCounts() {
  if (!preparedRecord) return null;
  const s = preparedRecord.state;
  let workers = 0;
  for (const w of s.workers) {
    if (w.standing === "open" && w.parent_id != null) workers += 1;
  }
  let open = 0;
  for (const i of s.issues) if (i.state === "open") open += 1;
  return { workers, open };
}
function preparedOpenStops() {
  const stops = new Map();
  for (const f of preparedRecord.state.flag_stops || []) {
    if (f.open) stops.set(f.worker_id, f);
  }
  return stops;
}
// The Work panel in the prepared life (the Author's
// GR #1733 answer: work in hand and related metrics go in
// the Work panel): the metrics are the prepared state's
// own extents, stated in plain words; the work in hand is
// the standing workers under their desks — the desk each
// row itself names — each with the item its row states
// and the issue it holds where a claim stands, and a
// flag stop standing against it named where one stands.
// A finished worker stands nowhere: the panel binds the
// standing set only, as every surface of this chain does.
function renderWorkPrepared(now) {
  const slot = document.getElementById("tilesslot");
  const s = preparedRecord.state;
  const stops = preparedOpenStops();
  const claimedBy = new Map();
  for (const i of s.issues) {
    if (i.is_claimed && i.claimed_by != null) {
      claimedBy.set(i.claimed_by, i);
    }
  }
  let standing = 0, claimed = 0, openIssues = 0, openPrs = 0;
  let started = 0, queued = 0;
  for (const i of s.issues) {
    if (i.state === "open") openIssues += 1;
    if (i.is_claimed) claimed += 1;
  }
  for (const p of s.pull_requests) {
    if (p.state === "open") openPrs += 1;
  }
  for (const q of (s.resources || {}).queue || []) {
    if (q.state === "started") started += 1;
    if (q.state === "queued") queued += 1;
  }
  const byDesk = new Map();
  for (const w of s.workers) {
    if (w.standing !== "open" || w.parent_id == null) continue;
    standing += 1;
    const desk = w.desk_name || "—";
    if (!byDesk.has(desk)) byDesk.set(desk, []);
    byDesk.get(desk).push(w);
  }
  const metrics = el("div", "pmetrics");
  const metric = (n, words) => {
    const m = el("span", null);
    m.appendChild(el("b", null, String(n)));
    m.appendChild(document.createTextNode(" " + words));
    metrics.appendChild(m);
  };
  metric(standing, standing === 1 ? "worker standing" : "workers standing");
  metric(claimed, claimed === 1 ? "item claimed" : "items claimed");
  metric(openIssues, openIssues === 1 ? "open issue" : "open issues");
  metric(openPrs, openPrs === 1 ? "open pull request" : "open pull requests");
  if (started || queued) {
    metric(started, "on the channel");
    metric(queued, "queued");
  }
  if (stops.size) {
    metric(stops.size, stops.size === 1 ? "flag stop open" : "flag stops open");
  }
  const children = [el("div", "tileshead", "The work in hand"), metrics];
  if (!standing) {
    children.push(el("div", "tilesempty", "No work in hand."));
  }
  for (const desk of [...byDesk.keys()].sort()) {
    children.push(el("div", "pdesk", desk));
    const list = el("ul", "pwork");
    const rows = byDesk.get(desk).slice()
      .sort((a, b) => a.name < b.name ? -1 : 1);
    for (const w of rows) {
      const li = el("li", null);
      li.appendChild(el("span", "pwname", w.name));
      const item = claimedBy.get(w.id);
      const itemText = item
        ? item.repo_name + "#" + item.number + " — " + item.title
        : (w.current_item || "");
      if (itemText) {
        li.appendChild(document.createTextNode(" · "));
        li.appendChild(el("span", "pwitem", itemText));
      }
      const stop = stops.get(w.id);
      if (stop) {
        li.appendChild(document.createTextNode(" · "));
        li.appendChild(el("span", "pwflag",
          "stopped on a flag (" + (stop.species || "flag") + ")"));
      }
      list.appendChild(li);
    }
    children.push(list);
  }
  // The noticing (GR #1822): the reconciler's conditions
  // as standing state, in the same grammar as the work
  // above — each standing instance named with its
  // ground, and the reconciler's corrections beside
  // them as counts by class with their recent grounds.
  // The section binds the prepared document's members
  // and derives nothing of its own; a document without
  // the members states the case in plain words.
  children.push(el("div", "tileshead", "The noticing"));
  if (Array.isArray(s.conditions) && Array.isArray(s.corrections)) {
    if (!s.conditions.length) {
      children.push(el("div", "tilesempty",
        "No condition stands — nothing the reconciler " +
        "watches for is standing."));
    } else {
      const list = el("ul", "pwork");
      for (const c of s.conditions) {
        const li = el("li", null);
        li.appendChild(el("span", "pwname", c.condition));
        li.appendChild(document.createTextNode(" · "));
        li.appendChild(el("span", "pwitem",
          c.key + " — " + c.ground));
        list.appendChild(li);
      }
      children.push(list);
    }
    if (s.corrections.length) {
      const counts = new Map();
      for (const c of s.corrections) {
        counts.set(c.kind, (counts.get(c.kind) || 0) + 1);
      }
      const line = [...counts.entries()]
        .map(([k, n]) => n + " " + k).join(" · ");
      children.push(el("div", "pdesk",
        "Corrections standing in the record — " + line));
      const list = el("ul", "pwork");
      for (const c of s.corrections.slice(0, 5)) {
        const li = el("li", null);
        li.appendChild(el("span", "pwname", c.kind));
        li.appendChild(document.createTextNode(" · "));
        li.appendChild(el("span", "pwitem", c.ground));
        list.appendChild(li);
      }
      children.push(list);
    }
  } else {
    children.push(el("div", "tilesempty",
      "The read layer does not carry the noticing yet."));
  }
  slot.replaceChildren(...children);
}
// The Board in the prepared life (the Author's GR #1733
// answer: tabs for open issues and recently completed
// work, filtering by repo and milestone configurations,
// sortable column headers). The open tab binds the
// prepared issues rows as they stand; the completed tab
// binds the read layer's work_records member — the Job
// rows the settled design names as this tab's source,
// which the layer carries since GR #1786: the
// standing_work_records view states the finished Job
// rows, each carrying its completion moment, and
// standing_state carries them as the member this tab
// reads. A state document without the member leaves
// the tab stating the case in plain words rather than
// reading completed work off rows that are not there.
// Filtering narrows the
// drawing alone, as the view scope does; sorting orders
// the prepared rows for display — neither derives
// anything the record does not state.
let boardTab = "open";
let boardRepo = "";
let boardMilestone = "";
let boardSort = { key: "number", dir: 1 };
const BOARD_OPEN_COLS = [
  ["repo", "Repo"], ["number", "#"], ["title", "Title"],
  ["milestone", "Milestone"], ["holder", "Holder"]];
const BOARD_DONE_COLS = [
  ["worker", "Worker"], ["item", "Item"], ["desk", "Desk"],
  ["door", "Door"], ["finished", "Finished"],
  ["outcome", "Outcome"]];
function boardRepoOf(row) {
  return (row.repo_owner || "") + "/" + (row.repo_name || "");
}
function boardRowsPrepared() {
  const s = preparedRecord.state;
  let rows;
  if (boardTab === "open") {
    rows = (s.issues || []).filter(i => i.state === "open");
    if (boardRepo) rows = rows.filter(i => boardRepoOf(i) === boardRepo);
    if (boardMilestone) {
      rows = rows.filter(i => (i.milestone || "") === boardMilestone);
    }
  } else {
    rows = Array.isArray(s.work_records) ? s.work_records.slice() : null;
    if (rows && boardRepo) {
      rows = rows.filter(r => boardRepoOf(r) === boardRepo);
    }
  }
  if (!rows) return null;
  const key = boardSort.key, dir = boardSort.dir;
  const val = (r) => {
    if (key === "repo") return boardRepoOf(r);
    if (key === "number" || key === "item") return r.number || 0;
    if (key === "holder") return r.claimed_by_name || "";
    if (key === "worker") return r.worker_name || "";
    if (key === "finished") return r.finished_at || "";
    return String(r[key] || "");
  };
  rows.sort((a, b) => {
    const va = val(a), vb = val(b);
    if (typeof va === "number" && typeof vb === "number") {
      return (va - vb) * dir;
    }
    return (va < vb ? -1 : va > vb ? 1 : 0) * dir;
  });
  return rows;
}
function renderBoardPrepared(now) {
  const row = document.getElementById("boardrow");
  row.replaceChildren();
  row.hidden = true;
  const slot = document.getElementById("boardslot");
  const s = preparedRecord.state;
  const tabs = el("div", "btabs");
  for (const [key, name] of [["open", "Open issues"],
                             ["done", "Recently completed"]]) {
    const b = el("button", key === boardTab ? "on" : null, name);
    b.type = "button";
    b.addEventListener("click", () => {
      boardTab = key;
      renderBoardPrepared(Date.now());
    });
    tabs.appendChild(b);
  }
  const filters = el("div", "bfilters");
  const repoSel = el("select", null);
  repoSel.setAttribute("aria-label", "Repository");
  const repos = new Set();
  const repoSource = boardTab === "open"
    ? (s.issues || []).filter(i => i.state === "open")
    : (Array.isArray(s.work_records) ? s.work_records : []);
  for (const r of repoSource) repos.add(boardRepoOf(r));
  repoSel.appendChild(el("option", null, "All repositories"));
  repoSel.children[0].value = "";
  for (const name of [...repos].sort()) {
    const o = el("option", null, name);
    o.value = name;
    repoSel.appendChild(o);
  }
  repoSel.value = boardRepo;
  repoSel.addEventListener("change", () => {
    boardRepo = repoSel.value;
    renderBoardPrepared(Date.now());
  });
  filters.appendChild(repoSel);
  if (boardTab === "open") {
    const msSel = el("select", null);
    msSel.setAttribute("aria-label", "Milestone");
    const milestones = new Set();
    for (const i of s.issues || []) {
      if (i.state === "open" && i.milestone) milestones.add(i.milestone);
    }
    msSel.appendChild(el("option", null, "All milestones"));
    msSel.children[0].value = "";
    for (const name of [...milestones].sort()) {
      const o = el("option", null, name);
      o.value = name;
      msSel.appendChild(o);
    }
    msSel.value = boardMilestone;
    msSel.addEventListener("change", () => {
      boardMilestone = msSel.value;
      renderBoardPrepared(Date.now());
    });
    filters.appendChild(msSel);
  }
  const children = [tabs, filters];
  const rows = boardRowsPrepared();
  if (rows === null) {
    // The state this page was served carries no
    // completed-work member (GR #1827): the empty line
    // states that state's shape — the member the tab
    // reads (GR #1786's work_records) stands landed,
    // and a state without it is an older or partial
    // serving, stated as such rather than as a panel
    // still to land.
    children.push(el("div", "bempty",
      "This state carries no completed-work member — " +
      "the tab reads the completed work from the state " +
      "where it stands."));
    slot.replaceChildren(...children);
    return;
  }
  if (!rows.length) {
    children.push(el("div", "bempty", boardTab === "open"
      ? "No open issues stand."
      : "No completed work stands."));
    slot.replaceChildren(...children);
    return;
  }
  const issueById = new Map();
  for (const i of s.issues || []) issueById.set(i.id, i);
  const cols = boardTab === "open" ? BOARD_OPEN_COLS : BOARD_DONE_COLS;
  const table = el("table", "btable");
  const head = el("tr", null);
  for (const [key, name] of cols) {
    const th = el("th", null, name +
      (boardSort.key === key ? (boardSort.dir > 0 ? " ↑" : " ↓") : ""));
    th.addEventListener("click", () => {
      if (boardSort.key === key) boardSort.dir = -boardSort.dir;
      else boardSort = { key, dir: 1 };
      renderBoardPrepared(Date.now());
    });
    head.appendChild(th);
  }
  table.appendChild(head);
  for (const r of rows) {
    const tr = el("tr", null);
    if (boardTab === "open") {
      tr.appendChild(el("td", "bnw", r.repo_name || ""));
      tr.appendChild(el("td", "bnum", "#" + r.number));
      tr.appendChild(el("td", "btitle", r.title || ""));
      tr.appendChild(el("td", "bnw", r.milestone || "—"));
      tr.appendChild(el("td", null, r.claimed_by_name || "—"));
    } else {
      tr.appendChild(el("td", null, r.worker_name || "—"));
      const itemText = r.repo_name
        ? r.repo_name + "#" + (r.number || "") +
          (r.title ? " — " + r.title : "")
        : "—";
      tr.appendChild(el("td", "btitle", itemText));
      tr.appendChild(el("td", null, r.desk || "—"));
      tr.appendChild(el("td", null, r.door || "—"));
      tr.appendChild(el("td", null,
        r.finished_at ? ago(r.finished_at, now) : "—"));
      tr.appendChild(el("td", null, r.outcome || "—"));
    }
    table.appendChild(tr);
  }
  const scroller = el("div", "bscroll");
  scroller.appendChild(table);
  children.push(scroller);
  slot.replaceChildren(...children);
}

// The flyout's dismissals (#951): a page scroll closes it —
// it is anchored at the tap, and a scrolled page would leave
// it floating over the wrong place — and Escape closes it
// from the keyboard. The tree itself no longer scrolls to
// close it: under the fit there is nothing in it to scroll.
window.addEventListener("scroll", () => {
  if (selectedId) closePanel();
}, { passive: true });
document.addEventListener("keydown", (ev) => {
  if (ev.key === "Escape" && selectedId) closePanel();
});

load();
// The prepared life's own poll (GR #1732): the Work and
// Board panels' bind, on its own cadence, beside the
// lives above — and, since GR #1818, the domain life's
// carriage: in that life this poll is the page's only
// fetch, and its answers drive the whole page.
gatherPrepared();
setInterval(gatherPrepared, 15000);
// The heartbeat (§6.9): in the legacy life it is the poll
// itself, as it was; in the staged life it retries a
// backfill the network interrupted and keeps the timers
// honest in quiet periods by re-rendering what stands —
// it never fetches the window. In the domain life it
// paints the face alone, never the scene (GR #1818 QA).
// A tab's return gathers the
// delta (load's delta path), not the world.
setInterval(() => {
  if (feedMode === "legacy" || feedMode === "start") load();
  else if (feedMode === "staged") backfill();
  else if (feedMode === "domain") {
    // The domain life's heartbeat paints the face alone
    // (GR #1818 QA): the scene is the record's picture
    // and changes when the record changes — the
    // prepared poll applies every moved generation — so
    // a standing record is not repainted on this tick;
    // the whole scene rebuilt every ten seconds over an
    // unchanged record was the blink. What the tick
    // keeps honest in this life is liveness: the face
    // reads the newest answer's age, and an aged-out
    // serve turns the face to reconnecting until the
    // poll's next answer clears it.
    if (lastFeed) paintLiveness(lastFeed, Date.now());
  }
  else if (lastFeed) render(lastFeed);
}, 10000);
document.addEventListener("visibilitychange", () => {
  if (document.hidden) return;
  // A background tab's return (GR #1511) re-establishes
  // the pull on its own. A hung first ask or a hung
  // backfill resumes. A cursor the window can no longer
  // answer resyncs from a first slice. Until that answer
  // is applied the face says reconnecting.
  showReconnecting();
  reconnectFlight = false;
  if (feedMode === "state") {
    stateLoopId++;
    gatherStateNow();
    return;
  }
  if (feedMode === "delta") {
    deltaLoopId++;
    gatherDeltaNow();
    return;
  }
  if (feedMode === "staged") {
    backfill();
    return;
  }
  if (feedMode === "state-try") feedMode = "start";
  load();
});
// A change of viewport (a turned phone) re-fits the tree:
// the places stand exactly as the layout dealt them — the
// fit is a view transform, never a re-layout — and the
// render recomputes the area and the scale for the new
// screen.
window.addEventListener("resize", () => {
  if (lastFeed) render(lastFeed);
});
</script>
"""


def _signaling_page(stamp: dict | None) -> str:
    # The tree's layout library, vendored and pinned (#951):
    # d3-hierarchy 3.0.1 stands in-tree at tools/vendor/ (its
    # registry integrity verified at vendoring; its license
    # beside it), and the generator inlines it into the page —
    # no CDN, no runtime fetch: the published page stays one
    # self-contained file, the library part of its source.
    vendor = (Path(__file__).resolve().parent / "vendor" /
              "d3-hierarchy-3.0.1.min.js").read_text(encoding="utf-8")
    body = SIGNALING_BODY.replace(
        "<!--D3-HIERARCHY-->",
        "<script>\n" + vendor.rstrip() + "\n</script>")
    return _page(
        "GameRight — signaling: the house at work",
        body,
        stamp,
        stylesheet=None,
        head_extra=f"<style>\n{SIGNALING_CSS}</style>\n",
    )


# The signaling story (GR #1571): a living writeup whose chapters
# are hand-authored prose, landed as the work they describe lands.
# The fragment stands in tools/showcase/signaling-story.html; the
# generator wraps it in the site chrome — the fragment is the only
# hand-edited part, and the generated-surfaces check keeps the
# emitted page honest against it. The story's pictures are real
# captures, never drawings made for the page: they stand in
# tools/showcase/assets/ and are copied into site/signaling/ at
# generation (see _story_assets), their bytes verified by --check
# like every other generated surface.
SIGNALING_STORY_CSS = """\
/* The story's design pass (GR #1571, the Author's direction of
   2026-12-20): a dark ground in the signal family's own register
   -- ember on coal -- and one text colour per voice. The voice
   hues are the signal page's own desk hues (its DESK_TABLE:
   main 45, DepthDriver 18, GameRight 152, WhatDwellsBelow 252),
   lightened until each reads as text on coal; the Author, who
   has no desk, takes magenta — #FF00FF, her own naming of
   2026-12-20, standing as given. It measures 6.29:1 on coal,
   6.17:1 on deep, 6.04:1 on the account ground and 5.93:1 on
   panel — under the 7:1 floor every other colour below holds
   against every ground it sits on. */
:root {
  --coal: #0a0a10; --panel: #12121c; --deep: #0d0d14;
  --line: #343444; --ink: #e8e6df; --muted: #a9b4c8;
  --va: #FF00FF; --vm: #f5c542; --vg: #5ed69f;
  --vd: #f2814d; --vw: #ab9cf2;
}
body { background: var(--coal); color: var(--ink); }
header.hero { background: var(--coal); color: var(--ink);
  border-bottom: 1px solid var(--line);
  padding: 2.4rem 1.25rem 1.8rem; }
header.hero h1 { color: #f5f2ea; }
header.hero .wrap, main .wrap, footer .wrap { max-width: 42rem; }
main { padding: 1.6rem 1.25rem 2.6rem; }
footer { border-top: 1px solid var(--line); color: var(--muted); }
footer a { color: var(--ink); }
.va { color: var(--va); }
.vm { color: var(--vm); }
.vg { color: var(--vg); }
.vd { color: var(--vd); }
.vw { color: var(--vw); }
.legend { line-height: 1.65; margin: 1.1rem 0 0; }
.legend .vkey { font-weight: 650; white-space: nowrap; }
.story section { margin: 0 0 2.6rem; }
.story h2 { font-size: 1.45rem; margin: 0 0 .9rem; color: #f5f2ea; }
.story h2 .chap { display: block; font-size: .78rem; font-weight: 600;
  letter-spacing: .14em; text-transform: uppercase; color: var(--muted);
  margin-bottom: .3rem; }
.story p { line-height: 1.65; margin: 0 0 1rem; }
.story ol.hops li, .story ul.verdicts li { line-height: 1.6;
  margin-bottom: .55rem; }
.story .tocome { color: var(--muted); }
.kicker { font-size: .85rem; letter-spacing: .12em;
  text-transform: uppercase; color: var(--muted); margin: 0 0 .8rem; }
.kicker a { color: var(--ink); }
.figrow { display: flex; gap: 1.2rem; flex-wrap: wrap;
  margin: 1.2rem 0; }
.fig { flex: 1 1 15rem; margin: 0; background: var(--panel);
  border: 1px solid var(--line); border-radius: 10px; padding: 1rem; }
.fig svg { width: 100%; height: auto; display: block; }
.fig figcaption { font-size: .92rem; line-height: 1.5;
  color: #cfd6e4; margin-top: .7rem; }
.figbar { display: flex; height: 2rem; border-radius: 6px;
  overflow: hidden; background: var(--line); margin: 1.1rem 0 .5rem; }
.figbar-fill { background: #e8764a; }
.figbar-rest { flex: 1; }
.figbar-key { font-size: .95rem; }
.figbar-key .swatch { display: inline-block; width: .8rem;
  height: .8rem; background: #e8764a; border-radius: 2px;
  margin-right: .4rem; vertical-align: -1px; }
details.depth { border: 1px solid var(--line); border-radius: 10px;
  padding: .8rem 1rem; margin: 1.1rem 0 0; background: var(--deep);
  color: var(--ink); }
details.depth summary { cursor: pointer; font-weight: 600;
  color: #c9cfda; line-height: 1.45; }
details.depth p { margin-top: .8rem; }
.story .para { line-height: 1.65; margin: 0 0 1rem; }
.story figure.shot { margin: 1.2rem 0; background: var(--panel);
  border: 1px solid var(--line); border-radius: 10px; padding: 1rem; }
.story figure.shot img { width: 100%; height: auto; display: block;
  border-radius: 6px; }
.story figure.shot figcaption { font-size: .92rem; line-height: 1.5;
  color: #cfd6e4; margin-top: .7rem; }
details.term { display: inline; }
details.term summary { display: inline; cursor: pointer;
  color: var(--ink); border-bottom: 1px dotted var(--muted);
  list-style: none; }
details.term summary::-webkit-details-marker { display: none; }
details.term .termdef { display: block; margin: .6rem 0 .8rem;
  padding: .7rem .9rem; background: var(--deep); color: var(--ink);
  border: 1px solid var(--line); border-radius: 8px;
  font-size: .95rem; line-height: 1.55; }
/* Tappable terms (GR #1571): the term is a plain inline span,
   so its text and the punctuation after it flow as ordinary
   text. The native details element it replaces is an atomic
   box in Chromium's line layout whatever its display, and a
   comma after a term wrapped alone onto the next line -- the
   Author's catch, 2026-12-20. The definition stands outside
   the flow in a hidden .term-src template at the page's end
   and opens in the shared overlay panel, with the edit notes
   and the references. The details.term rules above stand for
   the words page until its conversion lands on this same
   mechanism. */
span.term { cursor: pointer; color: var(--ink);
  border-bottom: 1px dotted var(--muted); }
span.term:hover, span.term:focus-visible {
  border-bottom-color: var(--ink); }
.term-src { display: none; }
details.acct { border: 1px solid var(--line); border-left: 5px solid;
  border-radius: 10px; padding: .8rem 1rem; margin: 1.1rem 0 0;
  background: #101018; }
details.acct summary { cursor: pointer; font-weight: 650;
  line-height: 1.45; }
details.acct p { margin-top: .8rem; }
details.acct h3 { margin: 1rem 0 .4rem; font-size: 1.05rem; }
details.acct ol.hops li { line-height: 1.6; margin-bottom: .55rem; }
details.acct.va { color: var(--va); border-left-color: var(--va); }
details.acct.vm { color: var(--vm); border-left-color: var(--vm); }
details.acct.vg { color: var(--vg); border-left-color: var(--vg); }
details.acct.vd { color: var(--vd); border-left-color: var(--vd); }
details.acct.vw { color: var(--vw); border-left-color: var(--vw); }
/* Edit notes (GR #1571, the Author's direction of 2026-12-20):
   superscript [n] markers in the text open a chatbox-style
   overlay saying what was edited at that spot and why. The
   overlay moves no text; it opens with a brief flourish and
   closes on any tap outside it. The standing panels take the
   same flourish on opening. */
@keyframes gr-note-in { from { opacity: 0; transform: translateY(5px); }
  to { opacity: 1; transform: translateY(0); } }
.note-btn { display: inline-block; padding: .55rem .3rem;
  margin: -.55rem -.12rem; background: none; border: 0;
  color: var(--muted); font: inherit; font-size: .72em;
  line-height: 1; vertical-align: super; cursor: pointer; }
.note-btn:hover, .note-btn:focus-visible { color: var(--ink); }
/* Navigating references (GR #1571, the Author's direction of
   2026-12-20): a named reference to the plan of record is a tap
   target that opens the named text itself in the same overlay
   as the edit notes — no reference points at invisible content. */
.ref-btn { display: inline; padding: 0; background: none;
  border: 0; border-bottom: 1px dotted var(--muted);
  color: var(--ink); font: inherit; cursor: pointer; }
.ref-btn:hover, .ref-btn:focus-visible {
  border-bottom-color: var(--ink); }
.ref-src { display: none; }
#note-panel { position: fixed; z-index: 40;
  width: min(19rem, calc(100vw - 24px));
  max-height: 72vh; overflow-y: auto;
  background: var(--panel); color: var(--ink);
  border: 1px solid var(--line); border-radius: 10px;
  padding: .8rem .95rem; font-size: .95rem; line-height: 1.55;
  box-shadow: 0 10px 32px rgba(0,0,0,.55); }
#note-panel p { margin: 0 0 .6rem; }
#note-panel p:last-child { margin-bottom: 0; }
#note-panel .ref-excerpt-note { color: var(--muted);
  font-size: .88rem; }
#note-panel.open { animation: gr-note-in .18s ease-out; }
#note-panel .note-kicker { display: block; font-size: .72rem;
  font-weight: 650; letter-spacing: .12em;
  text-transform: uppercase; color: var(--muted);
  margin-bottom: .35rem; }
details[open] > .termdef, details.depth[open], details.acct[open] {
  animation: gr-note-in .18s ease-out; }
@media (prefers-reduced-motion: reduce) {
  #note-panel.open, details[open] > .termdef,
  details.depth[open], details.acct[open] { animation: none; } }
"""


# The story pages' overlay panel system (GR #1571): one panel
# serves the edit notes, the navigating references, and the
# tappable terms -- a fixed overlay with a brief flourish on
# opening, dismissed by any tap outside it or by Escape, and
# no movement of the text beneath. The mechanism stands here,
# shared; each page's fragment carries its own content (the
# notes' texts ride in the NOTES table below because the story
# page is their first carrier; the references' and terms'
# texts stand in hidden templates at the fragment's end). The
# words page adopts the system whole at its own conversion.
_SIGNALING_STORY_JS_TEMPLATE = """\
<script>
(function () {
  var NOTES = /*__NOTES__*/;
  var panel = document.getElementById("note-panel");
  var openFor = null;
  function setExpanded(btn, value) {
    if (btn && btn.hasAttribute("aria-expanded")) {
      btn.setAttribute("aria-expanded", value);
    }
  }
  function close() {
    panel.classList.remove("open");
    panel.hidden = true;
    setExpanded(openFor, "false");
    openFor = null;
  }
  function place(btn) {
    panel.hidden = false;
    var r = btn.getBoundingClientRect();
    var w = Math.min(304, window.innerWidth - 24);
    var left = Math.max(12, Math.min(r.left, window.innerWidth - w - 12));
    panel.style.left = left + "px";
    panel.style.top = (r.bottom + 8) + "px";
    panel.classList.remove("open");
    void panel.offsetWidth;
    panel.classList.add("open");
    if (r.bottom + 8 + panel.offsetHeight > window.innerHeight - 12) {
      panel.style.top = Math.max(12, r.top - panel.offsetHeight - 8) + "px";
    }
    openFor = btn;
  }
  function open(btn) {
    if (openFor === btn) { close(); return; }
    var noteKey = btn.getAttribute("data-note");
    if (noteKey) {
      var n = NOTES[noteKey];
      if (!n) { return; }
      panel.innerHTML = "";
      var k = document.createElement("span");
      k.className = "note-kicker";
      k.textContent = n.kicker;
      panel.appendChild(k);
      panel.appendChild(document.createTextNode(n.text));
      setExpanded(openFor, "false");
      place(btn);
      setExpanded(btn, "true");
      return;
    }
    var src = null;
    var refKey = btn.getAttribute("data-ref");
    var termKey = btn.getAttribute("data-term");
    if (refKey) { src = document.getElementById("ref-" + refKey); }
    if (!src && termKey) { src = document.getElementById("term-" + termKey); }
    if (!src) { return; }
    setExpanded(openFor, "false");
    panel.innerHTML = "";
    Array.prototype.forEach.call(src.childNodes, function (node) {
      panel.appendChild(node.cloneNode(true));
    });
    place(btn);
    setExpanded(btn, "true");
  }
  document.querySelectorAll(".note-btn, .ref-btn, span.term").forEach(function (btn) {
    btn.addEventListener("click", function (ev) {
      ev.stopPropagation();
      open(btn);
    });
    if (btn.tagName === "SPAN") {
      btn.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          ev.stopPropagation();
          open(btn);
        }
      });
    }
  });
  document.addEventListener("click", function (ev) {
    if (openFor && !panel.contains(ev.target)) { close(); }
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") { close(); }
  });
})();
</script>
"""


# The overlay script is one mechanism for both Marketing
# pages: the template above carries a /*__NOTES__*/ slot, and
# each page binds it with its own edit notes. The story
# page's notes stand as they landed with GR #1571's cures;
# the words page's carry its own edits (GR #1596: the colour,
# the naming, the rework of 2026-12-20, and the founding
# correction that followed it the same evening).
STORY_NOTES_JS = """\
{
    "1": { kicker: "Edit note 1 \u00b7 the setup, added",
      text: "This setup was added after the chapter first stood: the chapter had quoted the standard without the occasion that set it. Added on the Author\u2019s direction, 2026-12-20, from the plan\u2019s own record." },
    "2": { kicker: "Edit note 2 \u00b7 the naming",
      text: "Through the story\u2019s narration, the Author\u2019s pronouns are replaced with \u201cthe Author\u201d, and \u201cmain\u201d is named \u201cMain Chat\u201d \u2014 on the Author\u2019s direction, 2026-12-20. Quotations and the desks\u2019 accounts keep their own words." },
    "3": { kicker: "Edit note 3 \u00b7 the colour",
      text: "The Author\u2019s text was cyan in the design as first landed. The Author chose magenta \u2014 #FF00FF \u2014 on 2026-12-20." },
    "4": { kicker: "Edit note 4 \u00b7 the attribution, corrected",
      text: "This sentence first stood in the Author\u2019s colour, as if the words were the Author\u2019s. They are the plan\u2019s own formulation of the declaration \u2014 the Author caught it on 2026-12-20, and the sentence is re-set as the record\u2019s, in the narration\u2019s voice." }
  }"""

WORDS_NOTES_JS = """\
{
    "1": { kicker: "Edit note 1 \u00b7 the colour",
      text: "The Author\u2019s text stands in magenta \u2014 #FF00FF \u2014 on the Author\u2019s direction, 2026-12-20." },
    "2": { kicker: "Edit note 2 \u00b7 the naming",
      text: "Through the tale\u2019s narration, the Author\u2019s pronouns are replaced with \u201cthe Author\u201d, and \u201cmain\u201d is named \u201cMain Chat\u201d \u2014 on the Author\u2019s direction, 2026-12-20. Quotations and the accounts keep their own words." },
    "3": { kicker: "Edit note 3 \u00b7 the rework",
      text: "This tale first opened on December 19, and its first and last chapters were one event. On the Author\u2019s findings, 2026-12-20, it is reworked: it opens at the founding ask itself, the December 19 direction stands in its own place, and tonight\u2019s handover stands as its latest chapter." },
    "4": { kicker: "Edit note 4 · her account, tonight",
      text: "This account was added after the tale stood reworked: the Author stated the design philosophy in the Marketing chat on 2026-12-20. It stands in the Author’s own words; the narration around it is unchanged." },
    "5": { kicker: "Edit note 5 \u00b7 the founding, corrected",
      text: "This chapter first reported the founding ask\u2019s words lost, on a completed dig. The house\u2019s audit programme found them the same evening, in the main chat\u2019s own transcript; the chapter is rebuilt on the ask itself. The dig\u2019s corrected result stands in the landing record on this page\u2019s issue \u2014 corrected, not erased." }
  }"""

SIGNALING_STORY_JS = _SIGNALING_STORY_JS_TEMPLATE.replace(
    "/*__NOTES__*/", STORY_NOTES_JS)

WORDS_STORY_JS = _SIGNALING_STORY_JS_TEMPLATE.replace(
    "/*__NOTES__*/", WORDS_NOTES_JS)


def _story_assets(root: Path) -> list[Path]:
    """The story page's real media, in tools/showcase/assets/.

    Binary, so the assets ride outside the text file map the
    producer-stamp check compares: main() copies them into
    site/signaling/ at generation and --check verifies their
    bytes, so a stale or missing capture fails the same check
    a stale page does.
    """
    assets = root / "tools" / "showcase" / "assets"
    if not assets.is_dir():
        return []
    return sorted(p for p in assets.iterdir() if p.is_file())


def _signaling_story_page(stamp: dict | None) -> str:
    fragment = (Path(__file__).resolve().parent / "showcase" /
                "signaling-story.html").read_text(encoding="utf-8")
    version = stamp["gameright"] if stamp else "unknown"
    body = (fragment.rstrip() + "\n" + SIGNALING_STORY_JS +
            "\n" + _footer(version))
    return _page(
        "GameRight — signaling: the signal chain's story",
        body,
        stamp,
        stylesheet="../style.css",
        head_extra=f"<style>\n{SIGNALING_STORY_CSS}</style>\n",
    )



# The Author's voice colour on this page (her direction,
# 2026-12-20): magenta, #FF00FF exactly, carried as an
# override of the shared design system's --va so the
# sibling page keeps its own. Measured on this page's
# grounds at the build: 6.29:1 on coal, 6.17:1 on deep --
# under the design pass's 7:1 floor, and carried as she
# set it, unadjusted; the figures stand in the landing
# record on GR #1596.
WORDS_VOICE_CSS = ":root { --va: #FF00FF; }"


# The cautionary tale (GR #1596): the second Marketing page, a
# sibling to the signal chain's story. Its fragment stands in
# tools/showcase/words-story.html under the same generation
# discipline, and it shares the story page's design system
# (SIGNALING_STORY_CSS, the GR #1571 design pass) whole, so
# the two pages speak one design language.
def _words_story_page(stamp: dict | None) -> str:
    fragment = (Path(__file__).resolve().parent / "showcase" /
                "words-story.html").read_text(encoding="utf-8")
    version = stamp["gameright"] if stamp else "unknown"
    body = (fragment.rstrip() + "\n" + WORDS_STORY_JS +
            "\n" + _footer(version))
    return _page(
        "GameRight — signaling: a cautionary tale about words",
        body,
        stamp,
        stylesheet="../style.css",
        head_extra=f"<style>\n{SIGNALING_STORY_CSS}\n{WORDS_VOICE_CSS}</style>\n",
    )


# The ultimate facepalm (GR #1719): the third Marketing page, a
# sibling to the two stories above. Its fragment stands in
# tools/showcase/facepalm-story.html under the same generation
# discipline, and it shares the story pages' design system
# (SIGNALING_STORY_CSS, the GR #1571 design pass) whole — the
# shared system's --va already stands at the Author's magenta,
# #FF00FF exactly, so this page needs no override of its own.
# The page carries the Author's own telling of the facepalm
# joke verbatim and the count the GameRight desk read out of
# the journal on 2026-12-21: 11 principal.facepalm events, 284
# journal events naming the facepalm in their envelope, on a
# journal of 449,913 events. Its edit-notes binding stood
# empty at first landing; its first note lands with the
# follow-on (GR #1735): the typed line, added when the
# typed-messages count resolved — the eleven split by form,
# 8 reaction-form and 3 message-form.
FACEPALM_NOTES_JS = """\
{
    "1": { kicker: "Edit note 1 \\u00b7 the typed line, added",
      text: "Added after the page first stood, when the typed-messages count resolved: the watcher\\u2019s eleven split by form \\u2014 eight reactions, three typed messages. The typed line stands here in its own group beside the reactions\\u2019 twelve, and the eleven stand split by form in the count below. The historical typed total stands uncounted, for the reason the panel below gives. Added 2026-12-21." },
    "2": { kicker: "Edit note 2 \\u00b7 the typed total, counted",
      text: "Added 2026-12-21, when the backward reader census the Author commissioned returned: the historical typed total that stood uncounted in this panel is 56, counted from the fourteen chats\\u2019 own written records after every way of reading the chats\\u2019 store gave up, too slow, on every attempt. The count includes its own commission \\u2014 the last two of the 56 are the question that reopened the group and the commission itself." },
    "3": { kicker: "Edit note 3 \\u00b7 the count, re-led",
      text: "Added 2026-12-22, on the Author\\u2019s direction: this part of the page led on the 12 reactions, with the typed count in the panel beneath. The Author can react, but not with a facepalm \u2014 that mark is not in her reaction palette \u2014 and the reactions are not hers \\u2014 the telling is re-led on her typed 56, and the reactions stand reframed in their own passage, as the agent\\u2019s mark coming back at the house." },
    "4": { kicker: "Edit note 4 \\u00b7 the split at #1377",
      text: "Added 2026-12-22, on the Author\\u2019s direction: the count is split before and after GR #1377 was entered \\u2014 the facepalm issue itself, 2026-12-19 \\u2014 across every group that can bear a split. The journal\\u2019s eleven cannot: their count was read as one total and the time of each one was never saved, so their passage names the span instead." },
    "5": { kicker: "Edit note 5 \\u00b7 the true scale",
      text: "Added 2026-12-22, on the Author\\u2019s direction: the page is re-scoped to the story\\u2019s true scale. The GitHub-side group \\u2014 comments, opening posts, titles, references, counted from the boards on 2026-12-22 \\u2014 joins the count, and a new part of the page carries the spiral: every counting attempt finding another uncounted group, until the counting itself became part of the system." },
    "6": { kicker: "Edit note 6 \u00b7 the story, retold as one telling",
      text: "Added 2026-12-22, on the Author\u2019s verdict: the page stood as chapters \u2014 the whole story squeezed small at the front, the back given over to picking through the records. It is rewritten as one continuous story, its arcs threaded through each other in the order they happened, with the record one tap down. The Author\u2019s story and every figure stand exactly as they stood." }
  }"""

FACEPALM_STORY_JS = _SIGNALING_STORY_JS_TEMPLATE.replace(
    "/*__NOTES__*/", FACEPALM_NOTES_JS)


def _facepalm_story_page(stamp: dict | None) -> str:
    fragment = (Path(__file__).resolve().parent / "showcase" /
                "facepalm-story.html").read_text(encoding="utf-8")
    version = stamp["gameright"] if stamp else "unknown"
    body = (fragment.rstrip() + "\n" + FACEPALM_STORY_JS +
            "\n" + _footer(version))
    return _page(
        "GameRight — Signaling: The Ultimate Facepalm",
        body,
        stamp,
        stylesheet="../style.css",
        head_extra=f"<style>\n{SIGNALING_STORY_CSS}</style>\n",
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
        for asset in _story_assets(root):
            target = site / "signaling" / asset.name
            if not target.is_file() or target.read_bytes() != asset.read_bytes():
                stale.append(f"signaling/{asset.name}")
                print(
                    f"stale: site/signaling/{asset.name} — the story "
                    f"asset differs from tools/showcase/assets/{asset.name}; "
                    "regenerate the site"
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
    assets = _story_assets(root)
    for asset in assets:
        target = site / "signaling" / asset.name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(asset.read_bytes())
    print(f"wrote {len(files)} files to site/ ({total_commands} commands)")
    if assets:
        print(f"copied {len(assets)} story assets to site/signaling/")
    print(f"RESULT PASS files={len(files)} commands={total_commands}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
