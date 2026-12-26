from __future__ import annotations
from ..found import (
    Found,
    _missing_root,
    _rel,
    _root,
    _tree_root_from,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from ..doclayout import canonical_rel, relocate_rel, relocate_text, tree_path
from .constants import AGENTS_REL, README_REL, ROADMAP_BEGIN, ROADMAP_END, STARTER_BEGIN, STARTER_END, UNRELEASED_REL
from .run import _Run
from .setup_notes import _create_once_files
from .checks import _readme_plan


def _starter_write(s: _Run) -> Found | None:
    """One stage of ``build_starter``; returns a refusal, or
    None to go on to the next stage."""

    # Create-once files stand outside the comparison entirely:
    # an existing one is the adopter's — reported by name and
    # left byte-for-byte as it stands; an absent one joins the
    # write set. They never conflict, and --force does not
    # reach them.
    s.create_once = {
        relocate_rel(s.root_path, s.rel): relocate_text(s.root_path, s.text)
        for s.rel, s.text in _create_once_files(s.plan).items()
    }
    s.create_once_present: list[str] = []
    for s.rel, s.text in sorted(s.create_once.items()):
        if (s.root_path / s.rel).is_file():
            s.create_once_present.append(s.rel)
        else:
            s.to_write[s.rel] = s.text
    s.readme_action = _readme_plan(s.root_path)

    # ---- write the authored files -------------------------------------
    s.written: list[str] = []
    for s.rel, s.text in sorted(s.to_write.items()):
        s.path = s.root_path / s.rel
        s.path.parent.mkdir(parents=True, exist_ok=True)
        s.path.write_text(s.text, encoding="utf-8", newline="\n")
        s.written.append(s.rel)
    if s.agents_action == "create":
        (s.root_path / AGENTS_REL).write_text(s.section + "\n", encoding="utf-8", newline="\n")
        s.written.append(AGENTS_REL)
    elif s.agents_action == "append":
        s.path = s.root_path / AGENTS_REL
        s.text = s.path.read_text(encoding="utf-8")
        s.joiner = "" if s.text.endswith("\n\n") else ("\n" if s.text.endswith("\n") else "\n\n")
        s.path.write_text(s.text + s.joiner + s.section + "\n", encoding="utf-8", newline="\n")
        s.written.append(AGENTS_REL)
    elif s.agents_action == "replace":
        s.path = s.root_path / AGENTS_REL
        s.text = s.path.read_text(encoding="utf-8")
        s.begin = s.text.index(STARTER_BEGIN)
        s.end = s.text.index(STARTER_END) + len(STARTER_END)
        s.path.write_text(s.text[:s.begin] + s.section + s.text[s.end:], encoding="utf-8", newline="\n")
        s.written.append(AGENTS_REL)
    if s.readme_action == "create":
        (s.root_path / README_REL).write_text(
            "# <Project name — the owner replaces this>\n"
            "\n"
            "<What this project is, in the owner's words. The "
            "starter does not guess; this paragraph is the owner's "
            "to write. The plan below is generated from "
            + relocate_rel(s.root_path, "design/roadmap.yaml") + ".>\n"
            "\n"
            "## Progress\n"
            "\n"
            f"{ROADMAP_BEGIN}\n{ROADMAP_END}\n",
            encoding="utf-8", newline="\n",
        )
        s.written.append(README_REL)
    elif s.readme_action == "append-markers":
        s.path = s.root_path / README_REL
        s.text = s.path.read_text(encoding="utf-8")
        s.joiner = "" if s.text.endswith("\n\n") else ("\n" if s.text.endswith("\n") else "\n\n")
        s.path.write_text(
            s.text + s.joiner + "## Progress\n\n" + f"{ROADMAP_BEGIN}\n{ROADMAP_END}\n",
            encoding="utf-8", newline="\n",
        )
        s.written.append(README_REL)
    s.unreleased = s.root_path / UNRELEASED_REL
    if not s.unreleased.is_dir():
        s.unreleased.mkdir(parents=True, exist_ok=True)
        s.written.append(UNRELEASED_REL + "/")
    s.fields["written"] = len(s.written)
    s.fields["skipped"] = s.skipped

    # The create-once accounting: each file is named in the
    # output — written now, or already present and left exactly
    # as it stands — and its presence is verified. Content is
    # never looked at: both files are the adopter's business
    # from the moment they exist.
    for s.rel in sorted(s.create_once):
        if s.rel in s.create_once_present:
            s.lines.append(
                f"create-once: {s.rel} already exists — left exactly "
                "as it stands (never compared or overwritten)"
            )
        else:
            s.lines.append(
                f"create-once: {s.rel} written — the starter never "
                "touches it again"
            )
    s.fields["create_once_written"] = len(s.create_once) - len(s.create_once_present)
    s.fields["create_once_present"] = len(s.create_once_present)
    s.missing_once = [s.rel for s.rel in s.create_once if not (s.root_path / s.rel).is_file()]
    if s.missing_once:
        return s.fail(
            "create-once-missing",
            "A create-once file is missing after the write phase: "
            + ", ".join(s.missing_once)
            + ". The rest of the lay-down is written; fix the "
            "cause and re-run — a re-run completes the rest.",
        )
