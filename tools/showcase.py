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


def _page(title: str, body: str, stamp: dict | None = None) -> str:
    stamp_comment = (
        f"<!-- producer: {stamp_text(stamp)} -->\n" if stamp is not None else ""
    )
    return (
        "<!DOCTYPE html>\n"
        f"{stamp_comment}"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{_esc(title)}</title>\n"
        '<link rel="stylesheet" href="style.css">\n</head>\n<body>\n'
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
    where no toolset is installed (the Pages workflow proves the
    committed site fresh with a bare python3).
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
    return files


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
    return render_site(groups, framing, examples, version, stamp), [], groups, stamp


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
        (site / rel).write_text(content, encoding="utf-8")
    print(f"wrote {len(files)} files to site/ ({total_commands} commands)")
    print(f"RESULT PASS files={len(files)} commands={total_commands}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
