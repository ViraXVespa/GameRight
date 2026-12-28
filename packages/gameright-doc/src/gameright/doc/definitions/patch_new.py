"""The doc group's command definitions (the changelog command is core's own).

This package registers through the ``gameright.commands`` entry point
(see this package's pyproject) — core discovers and merges these
definitions with every other installed provider; nothing here is
imported by core."""

from __future__ import annotations

from gameright.core.definitions import register_about
from gameright.core.registry import Arg, Command, Registry, DRY, DRY_FORM, flag, read_form

from .. import roadmap_labels

root_arg = Arg(
    "root",
    help="Tree to look in (default: the project tree the working directory is in).",
)


def register_patch_new(registry: Registry) -> None:
    registry.register(
        Command(
            name="patch",
            group="doc",
            help="Bounded, idempotent doc edits: replace, ensure-line, set-read-when, write, replace-file, apply, check.",
            handler="gameright.doc.patch:patch",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="The edit to make.",
                    choices=("replace", "ensure-line", "set-read-when", "write", "replace-file", "apply", "check"),
                ),
                root_arg,
                Arg("file", help="File to edit, relative to the root (replace/ensure-line/set-read-when/write/replace-file)."),
                Arg("old", help="Text to find, first occurrence (replace). A literal \\n stands for a newline."),
                Arg("old-file", help="File holding the text to find (replace, multi-line)."),
                Arg("new", help="Replacement text (replace). A literal \\n stands for a newline."),
                Arg("new-file", help="File holding the replacement text (replace, multi-line)."),
                Arg("line", help="The line to add if it is missing (ensure-line)."),
                Arg("after", help="Anchor text: insert after the first line containing it (ensure-line; default: end of file)."),
                Arg("value", help="New text after `Read when:` (set-read-when)."),
                Arg("text", help="File body (write/replace-file). A literal \\n stands for a newline."),
                Arg("text-file", help="File holding the body (write/replace-file)."),
                Arg("b64", help="Body as base64 instead of --text/--text-file (write/replace-file)."),
                Arg("plan", help="JSON plan file for apply: a list of ops, or an object with an \"ops\" list."),
                Arg("bom", kind="flag", help="Write a UTF-8 BOM (write; default: keep the file's own)."),
                Arg("append", kind="flag", help="Append the body instead of replacing the file (write)."),
                Arg("dry-run", kind="flag", help="Validate and report what would change; write nothing."),
            ),
            access=lambda a: not flag(a, "dry_run"),
            posture=read_form(DRY, DRY_FORM, specimens=({}, {"dry_run": True})),
        )
    )

    registry.register(
        Command(
            name="new",
            group="doc",
            help="Scaffold one design or protocol doc in one command: the doc file with its prescribed header, its door (design) or gate (protocol) entry in design/routes.yaml, and its row in the folder index — refusing in plain words before writing anything when the name is taken or the kind/lifecycle is outside the vocabulary the tree's own index declares, and finishing by running prove load-graph over the result.",
            handler="gameright.doc.scaffold:new",
            args=(
                Arg("name", kind="positional", help="The doc's name: a lowercase kebab slug naming <folder>/<name>.md, its routes entry and its index row."),
                root_arg,
                Arg("folder", help="Which folder the doc belongs to: design (what the project is) or protocol (how work is done).", choices=("design", "protocol"), default="design"),
                Arg("kind", help="Design: the doc's kind, written in its Status header — one of the kinds the design index's status key declares (default: 'current plan' when the tree declares it). Protocol: the doc's kind, stated at the head of its index Covers line."),
                Arg("lifecycle", help="The doc's lifecycle: protocol docs carry it in the Status line and the index row; a design doc records it when its index row is a Doc | Covers | Status row. One of the lifecycles the folder index's status key declares (default: 'open' when the tree declares it)."),
                Arg("read-when", help="The trigger phrases for reading the doc: the door's read_when and the design index row (design), slugified into the gate's when (protocol). Default: a stated placeholder the owner replaces."),
                Arg("covers", help="Protocol: the index row's Covers text. Design: the Covers cell when the row lands in a Doc | Covers | Status table. Default: the read-when phrases, or a stated placeholder."),
                Arg("title", help="The doc's title (default: the name, titleized)."),
                Arg("dry-run", kind="flag", help="Compose and report the three legs; write nothing."),
            ),
            access=lambda a: not flag(a, "dry_run"),
            posture=read_form(DRY, DRY_FORM, specimens=({}, {"dry_run": True})),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_patch_new
