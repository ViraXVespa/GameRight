from __future__ import annotations
from .cards import command_package
from .page import STYLE_CSS, _esc, _footer, _page


def _floor_page(
    groups: list[dict],
    framing: dict,
    departments: dict,
    framing_commands: dict,
    version: str,
    stamp: dict | None,
    files: dict[str, str],
) -> None:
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
        # The way in (GR #3214): the floor's head carries
        # the live signal page's door — a stranger landing
        # on the site's root finds the house at work one
        # step away, named in plain words.
        '<p class="meta">Watch it work: <a href="signaling/">the '
        "live signal page</a> — the house's desks and workers, "
        "read from its own record as it stands.</p>\n"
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
