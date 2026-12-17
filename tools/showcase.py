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

The site also carries the signaling demo (issue #953) under
``signaling/``: a simple page rendering the signaling journal's
live movements across the three repos, generated from the journal
export of record at ``tools/showcase/signaling-journal.jsonl``
(see ``tools/signaling_demo_feed.py``). It is a demo surface, not
the plan's §6 overview, which stays scrapped.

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
    journal: list[dict] | None = None,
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
    # The signaling demo (issue #953): the page and its feed, under
    # signaling/ so the floor's own pages are untouched.
    files["signaling/index.html"] = _signaling_page(stamp)
    files["signaling/movements.json"] = _signaling_feed(list(journal or []))
    return files


# --------------------------------------------------------------------------
# the signaling demo (issue #953)
# --------------------------------------------------------------------------
#
# A simple Pages surface that renders the signaling journal's live
# movements across the three repos — what is moving, where, and
# what is waiting — so the Author can watch the coordination work
# as the build lands. It is deliberately NOT the plan's §6
# overview (scrapped): no scene, no graph, one column of movement
# lines, phone-first.
#
# The page consumes journal events in the plan §3.6 envelope and
# nothing else; the envelope is the contract between this page and
# the prototype's journal (issue #952), which never share code.
# The journal export of record lives at
# tools/showcase/signaling-journal.jsonl — until the prototype's
# journal exports its own stream, tools/signaling_demo_feed.py
# builds the export from live GitHub reads. The generator renders
# the export into signaling/movements.json beside the page;
# regeneration is the only way either file changes.
#
# Discipline the page is built under (plan §3.7/§4.5): every line
# carries its provenance and source time; current state is
# resolved live from GitHub when the page renders, never read
# from a maintained copy; a stale feed renders as stale, visibly.

SIGNALING_JOURNAL_PATH = Path("tools") / "showcase" / "signaling-journal.jsonl"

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


def load_journal(root: Path) -> tuple[list[dict], list[str]]:
    """The journal export of record, validated against the §3.6
    envelope. A missing export is an empty journal (the demo
    renders its empty state); a malformed line is a build problem
    that names its line — the page never renders a half-read
    envelope as if it were whole."""
    path = root / SIGNALING_JOURNAL_PATH
    if not path.is_file():
        return [], []
    events: list[dict] = []
    problems: list[str] = []
    for lineno, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            problems.append(
                f"signaling journal line {lineno} is not JSON — the "
                "export is malformed; regenerate it"
            )
            continue
        if not isinstance(event, dict):
            problems.append(
                f"signaling journal line {lineno} is not an event object"
            )
            continue
        missing = [field for field in ENVELOPE_FIELDS if field not in event]
        if missing:
            problems.append(
                f"signaling journal line {lineno} lacks envelope "
                f"field(s): {', '.join(missing)}"
            )
            continue
        if not isinstance(event["refs"], list):
            problems.append(
                f"signaling journal line {lineno} carries refs that "
                "are not a list"
            )
            continue
        events.append(event)
    events.sort(key=lambda e: (str(e["occurred_at"]), str(e["event_id"])))
    return events, problems


def _signaling_feed(events: list[dict]) -> str:
    """The feed the demo page fetches: the journal events, in
    journal order, under the export's own as-of time — the newest
    observed_at the export carries, so the page can show the
    feed's age from the feed itself."""
    exported_at = max((str(e["observed_at"]) for e in events), default=None)
    feed = {
        "envelope": "signaling-journal/1",
        "exported_at": exported_at,
        "events": events,
    }
    return json.dumps(feed, indent=1, sort_keys=True) + "\n"


SIGNALING_CSS = """\
:root {
  --ink: #1c2333; --muted: #5a6478; --paper: #f7f5f0; --card: #ffffff;
  --line: #ddd6c8; --move: #1e7d32; --wait: #9a6200; --waitbg: #fdf3d8;
  --bad: #8c1d18; --merged: #5b4bc4;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font: 16px/1.5 -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  color: var(--ink); background: var(--paper);
}
.sig-head, .sig-main, .sig-foot { max-width: 620px; margin: 0 auto; padding: 0 16px; }
.sig-head { padding-top: 20px; }
h1 { font-size: 22px; margin: 0 0 4px; }
.sub { color: var(--muted); margin: 0 0 8px; }
.feedline, .liveline { font-size: 13px; color: var(--muted); margin: 0; }
.stale {
  max-width: 588px; margin: 12px auto 0; padding: 10px 16px;
  background: var(--bad); color: #fff; font-weight: 600; border-radius: 6px;
}
h2 {
  font-size: 15px; text-transform: uppercase; letter-spacing: .06em;
  margin: 22px 0 8px;
}
.dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 8px; }
.dot-move { background: var(--move); }
.dot-wait { background: var(--wait); }
ul.items, ol.stream { list-style: none; margin: 0; padding: 0; }
.items li, .stream li {
  background: var(--card); border: 1px solid var(--line);
  border-left: 3px solid var(--line); border-radius: 6px;
  padding: 8px 10px; margin: 0 0 8px;
}
.items li.move { border-left-color: var(--move); }
.items li.wait { border-left-color: var(--wait); background: var(--waitbg); }
.stream li.landed { opacity: .72; }
.repo {
  font-size: 11px; font-weight: 700; letter-spacing: .04em;
  text-transform: uppercase; color: var(--muted); margin-right: 6px;
}
.when { font-size: 12px; color: var(--muted); white-space: nowrap; }
.sum { display: block; margin: 2px 0; }
.meta { font-size: 12px; color: var(--muted); }
.meta a { color: inherit; }
.chip {
  display: inline-block; font-size: 11px; border: 1px solid var(--line);
  border-radius: 999px; padding: 0 7px; margin-left: 6px; background: var(--paper);
}
.chip.live-open { color: var(--move); border-color: var(--move); }
.chip.live-closed { color: var(--bad); border-color: var(--bad); }
.chip.live-merged { color: var(--merged); border-color: var(--merged); }
.none { color: var(--muted); }
.sig-foot { color: var(--muted); font-size: 13px; padding-bottom: 28px; }
a { color: #2456a6; }
"""

SIGNALING_BODY = """\
<header class="sig-head">
<h1>Signaling — live movement</h1>
<p class="sub">The coordination journal across DepthDriver, WhatDwellsBelow
and GameRight: what is moving, where, and what is waiting.</p>
<p id="feedline" class="feedline">reading the journal…</p>
<p id="liveline" class="liveline"></p>
</header>
<div id="stale" class="stale" hidden></div>
<main class="sig-main">
<section>
<h2><span class="dot dot-move"></span>Moving now</h2>
<ul id="moving" class="items"></ul>
<p id="moving-none" class="none" hidden>Nothing in flight in the current export.</p>
</section>
<section>
<h2><span class="dot dot-wait"></span>Waiting</h2>
<ul id="waiting" class="items"></ul>
<p id="waiting-none" class="none" hidden>Nothing is waiting.</p>
</section>
<section>
<h2>Latest movements</h2>
<ol id="stream" class="stream"></ol>
</section>
</main>
<footer class="sig-foot">
<p>Every line is a journal fact with its provenance and source time; the
state chips are resolved live from GitHub when this page renders, and a
line whose live read fails stands on the journal's record with its
as-of time. Waiting is a position, not a mood: an item waits when its
latest movement is a wait — staged for a channel, green at the merge
slot, gated, stalled, or past its declared expectation.</p>
</footer>
<script>
"use strict";
// The classification is the demo's denomination of the signal
// catalogue (plan §5): an item's position is its latest movement.
const MOVING = new Set(["claim_taken", "worker_started", "pr_opened",
  "pr_updated", "job_started", "issue_opened", "issue_reopened",
  "author_commented"]);
const WAITING = new Set(["job_queued", "pr_green", "pr_ci_red",
  "pr_conflicted", "gate_changed", "question_deadline", "stall",
  "worker_died", "flag_raised", "duplicate_detected",
  "proofless_closure", "system_unhealthy"]);
const TERMINAL = new Set(["pr_merged", "pr_closed", "worker_finished",
  "job_finished", "job_failed", "issue_closed"]);
const OWNER = "ViraXVespa";
const STALE_MS = 60 * 60 * 1000;
const TZ = "America/Chicago";
const fmtTime = new Intl.DateTimeFormat("en-US", { timeZone: TZ,
  hour: "2-digit", minute: "2-digit", hour12: false });
const fmtDay = new Intl.DateTimeFormat("en-US", { timeZone: TZ,
  month: "short", day: "numeric", hour: "2-digit", minute: "2-digit",
  hour12: false });

function ago(iso, now) {
  const ms = Math.max(0, now - Date.parse(iso));
  const min = Math.floor(ms / 60000);
  if (min < 1) return "just now";
  if (min < 60) return min + "m ago";
  const h = Math.floor(min / 60);
  if (h < 24) return h + "h " + (min % 60) + "m ago";
  return Math.floor(h / 24) + "d ago";
}
function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
}
function primaryRef(e) { return (e.refs && e.refs[0]) || null; }
function itemKey(e) {
  const r = primaryRef(e);
  if (r) return e.repo + "#" + r.number;
  return e.repo + ":" + (e.worker || e.type);
}
function refLink(r) {
  const a = el("a", null, "#" + r.number);
  if (typeof r.url === "string" && r.url.indexOf("https://github.com/") === 0) {
    a.href = r.url;
  }
  return a;
}
function lineFor(e, now, cls) {
  const li = el("li", cls || "");
  const r = primaryRef(e);
  li.appendChild(el("span", "repo", e.repo));
  li.appendChild(el("span", "when",
    fmtDay.format(Date.parse(e.occurred_at)) + " · " + ago(e.occurred_at, now)));
  li.appendChild(el("span", "sum", e.summary));
  const meta = el("span", "meta", e.provenance + " · " + e.type.replace(/_/g, " "));
  if (r) {
    meta.appendChild(document.createTextNode(" · "));
    meta.appendChild(refLink(r));
    const chip = el("span", "chip", "journal only");
    chip.dataset.live = e.repo + "/" + r.number;
    meta.appendChild(chip);
  }
  if (e.worker) meta.appendChild(document.createTextNode(" · " + e.worker));
  li.appendChild(meta);
  return li;
}
function render(feed) {
  const now = Date.now();
  const events = (feed.events || []).slice();
  const feedline = document.getElementById("feedline");
  const stale = document.getElementById("stale");
  if (!events.length) {
    feedline.textContent = "The journal export is empty — no movements recorded yet.";
    stale.hidden = true;
  } else {
    const newest = events[events.length - 1];
    feedline.textContent = events.length + " movements · newest " +
      fmtDay.format(Date.parse(newest.occurred_at)) + " · feed as of " +
      fmtDay.format(Date.parse(feed.exported_at)) + " CST";
    const age = now - Date.parse(feed.exported_at);
    if (age > STALE_MS) {
      stale.hidden = false;
      stale.textContent = "This feed is stale — its newest movement is " +
        fmtDay.format(Date.parse(feed.exported_at)) + " (" +
        ago(feed.exported_at, now) + "). The journal export has not " +
        "advanced; every line below is history, not current state.";
    } else {
      stale.hidden = true;
    }
  }
  // Fold the journal per item: the latest movement is the position.
  const latest = new Map();
  for (const e of events) latest.set(itemKey(e), e);
  const moving = [], waiting = [];
  for (const e of latest.values()) {
    if (MOVING.has(e.type)) moving.push(e);
    else if (WAITING.has(e.type)) waiting.push(e);
  }
  const byTime = (a, b) => Date.parse(b.occurred_at) - Date.parse(a.occurred_at);
  moving.sort(byTime); waiting.sort(byTime);
  const movingList = document.getElementById("moving");
  const waitingList = document.getElementById("waiting");
  movingList.replaceChildren(...moving.map(e => lineFor(e, now, "move")));
  waitingList.replaceChildren(...waiting.map(e => lineFor(e, now, "wait")));
  document.getElementById("moving-none").hidden = moving.length > 0;
  document.getElementById("waiting-none").hidden = waiting.length > 0;
  const stream = events.slice().reverse().slice(0, 40);
  document.getElementById("stream").replaceChildren(
    ...stream.map(e => lineFor(e, now, TERMINAL.has(e.type) ? "landed" : "")));
  resolveLive(events);
}
function resolveLive(events) {
  const wanted = new Map();
  for (const e of events) {
    const r = primaryRef(e);
    if (r && !wanted.has(e.repo + "/" + r.number)) {
      wanted.set(e.repo + "/" + r.number, r);
    }
  }
  const keys = Array.from(wanted.keys()).slice(-40);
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
    const r = wanted.get(key);
    fetch("https://api.github.com/repos/" + OWNER + "/" + r.repo +
          "/issues/" + r.number,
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
function load() {
  fetch("movements.json", { cache: "no-store" })
    .then(resp => { if (!resp.ok) throw new Error(resp.status); return resp.json(); })
    .then(render)
    .catch(() => {
      document.getElementById("feedline").textContent =
        "The journal feed could not be read — nothing on this page is current.";
      const stale = document.getElementById("stale");
      stale.hidden = false;
      stale.textContent = "Feed unreadable. Treat every line below as unverified.";
    });
}
load();
setInterval(load, 60000);
</script>
"""


def _signaling_page(stamp: dict | None) -> str:
    return _page(
        "GameRight — signaling: live movement",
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
    journal, journal_problems = load_journal(root)
    problems.extend(journal_problems)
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
        render_site(groups, framing, examples, version, stamp, journal=journal),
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
