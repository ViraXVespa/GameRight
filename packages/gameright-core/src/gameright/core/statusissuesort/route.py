from __future__ import annotations
from .config import ROUTE_MARK
from .tables import Tables, derive_row, derive_state


def selection_text(sel: dict) -> str:
    parts = []
    if sel.get("row"):
        parts.append(f"row:{sel['row']}")
    if sel.get("door"):
        parts.append(f"door:{sel['door']}")
    if sel.get("state"):
        parts.append(f"state:{sel['state']}")
    if sel.get("desk"):
        parts.append(f"desk:{sel['desk']}")
    if sel.get("needs"):
        parts.append(f"needs:{sel['needs']}")
    return " + ".join(parts)


def route_comment(dest: str, via: str, sel: dict) -> str:
    """The routing statement, in the claims
    grammar's form: a `/route` block naming the
    destination and the selection it rode, with the
    router's marker as its provenance."""
    sel_text = selection_text(sel)
    return (
        "/route\n"
        f"Routed to desk:{dest} as part of the {via} batch — "
        f"selection: {sel_text}. The `desk:` label moves to "
        f"desk:{dest} in the same act (gameright status "
        f"issue-route).\n"
        f"<!-- {ROUTE_MARK}:route desk={dest} "
        f"via={via.replace(':', '-')} "
        f"selection={sel_text.replace(' ', '')} -->"
    )


class IssueRoute:
    """The batch router over one board. Talks to
    GitHub only through `gh`, so tests can fake it;
    derives every issue's axes from its record, as
    the sorter and the checks read them."""

    def __init__(self, gh, cfg: dict, tables: Tables):
        self.gh, self.cfg, self.tables = gh, cfg, tables

    def select(self, sel: dict) -> tuple[list[dict], list[str]]:
        """(members, named): the selection's
        membership, derived per issue. Every open
        issue is derived from its record; a member
        matches on every dimension the selection
        names. Non-members whose derivation the
        selection had to pass over — exceptions
        under a row selection, stale caches,
        underived records — are named, not dropped
        silently."""
        members: list[dict] = []
        named: list[str] = []
        for record in self.gh.open_issues():
            number = record["number"]
            labels = list(record.get("labels") or [])
            kind, value, note = derive_row(record, self.tables.vocabulary)
            if note:
                named.append(f"#{number}: {note}")
            state = derive_state(labels)
            desk = next(
                (name[5:] for name in labels if name.startswith("desk:")),
                None,
            )
            if sel.get("row"):
                if kind == "programme":
                    named.append(
                        f"#{number}: programme exception — "
                        "no row to select on"
                    )
                    continue
                if kind == "door":
                    named.append(
                        f"#{number}: door:{value} exception — "
                        "routes by its door, not a row"
                    )
                    continue
                if kind == "none":
                    named.append(
                        f"#{number}: its record says Row: "
                        f"none — {value}"
                    )
                    continue
                if kind == "underived":
                    continue  # named by its note, or carries none
                if value != sel["row"]:
                    continue
            if sel.get("door"):
                door_slugs = self.tables.door_slugs(sel["door"])
                if not (
                    (kind == "door" and value == sel["door"])
                    or (kind == "row" and value in door_slugs)
                ):
                    continue
            if sel.get("state") and state != sel["state"]:
                continue
            if sel.get("desk") and desk != sel["desk"]:
                continue
            if sel.get("needs") and f"needs:{sel['needs']}" not in labels:
                continue
            via = (
                f"row:{value}"
                if kind == "row"
                else f"door:{value}"
                if kind == "door"
                else kind
            )
            members.append(
                {
                    "number": number,
                    "title": record.get("title", ""),
                    "kind": kind,
                    "value": value,
                    "via": via,
                    "state": state,
                    "desk": desk,
                }
            )
        members.sort(key=lambda m: m["number"])
        return members, named

    def route(
        self, sel: dict, dest: str, execute: bool, emit=print
    ) -> tuple[list[dict], list[str]]:
        """Print the membership first; post only
        under `execute`, after the print. The route
        act per member: the /route comment, and the
        desk: label moved to the destination."""
        members, named = self.select(sel)
        lines = [
            f"selection: {selection_text(sel)} -> desk:{dest} "
            f"({'execute' if execute else 'dry run — nothing is posted'})"
        ]
        for m in members:
            lines.append(
                f"#{m['number']} via={m['via']} state={m['state']} "
                f"desk={m['desk']} — {m['title']}"
            )
        lines.append(f"membership: {len(members)} issue(s)")
        for line in named:
            lines.append(f"named: {line}")
        for line in lines:
            emit(line)
        if execute:
            for m in members:
                self.gh.comment(
                    m["number"], route_comment(dest, m["via"], sel)
                )
                if m["desk"] and m["desk"] != dest:
                    self.gh.remove_label(m["number"], f"desk:{m['desk']}")
                if m["desk"] != dest:
                    self.gh.add_label(m["number"], f"desk:{dest}")
                emit(f"routed #{m['number']} to desk:{dest}")
        return members, named
