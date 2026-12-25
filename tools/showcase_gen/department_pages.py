from __future__ import annotations
from .cards import _card
from .page import _esc, _footer, _page


def _department_pages(
    groups: list[dict],
    departments: dict,
    framing_commands: dict,
    situations: dict,
    examples: dict[str, str],
    version: str,
    stamp: dict | None,
    files: dict[str, str],
) -> None:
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
