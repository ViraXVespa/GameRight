from __future__ import annotations
from dataclasses import dataclass, field as dc_field
from .model_groups import Milestone, Pillar
from .model_citations import PROSE_FIELDS, _prose_citations


@dataclass
class Item:
    fields: dict[str, str] = dc_field(default_factory=dict)
    spans: dict[str, tuple[int, int]] = dc_field(default_factory=dict)
    start: int = 0
    end: int = 0

    @property
    def id(self) -> str:
        return self.fields.get("id", "")

    @property
    def title(self) -> str:
        return self.fields.get("title", "")

    @property
    def milestone(self) -> str:
        return self.fields.get("milestone", "")

    @property
    def pillar(self) -> str:
        return self.fields.get("pillar", "")

    @property
    def stretch(self) -> str:
        return self.fields.get("stretch", "")

    @property
    def issue(self) -> str:
        return self.fields.get("issue", "")

    @property
    def issues(self) -> list[int]:
        """The GitHub issues this item's `issue:` field cites, as
        numbers: the field is one number or a comma-separated
        list. (Prose citations are `also_cites`; the full set an
        item's state derives from is `cited_issues`.) Malformed
        parts are skipped here — naming them is
        `roadmap_problems`' job, not the reader's."""
        out: list[int] = []
        for part in self.issue.split(","):
            part = part.strip()
            if part.isdigit() and int(part) >= 1:
                out.append(int(part))
        return out

    @property
    def also_cites(self) -> list[int]:
        """The issues this item cites in prose: the numbers its
        "also cites #N" clauses name (#268), in the order the
        prose fields name them, each once. A clause whose numbers
        cannot be read contributes nothing here — naming it is
        `prose_citation_problems`' job, not the reader's."""
        out: list[int] = []
        for key in PROSE_FIELDS:
            nums, _garbled = _prose_citations(self.fields.get(key, ""))
            for num in nums:
                if num not in out:
                    out.append(num)
        return out

    @property
    def cited_issues(self) -> list[int]:
        """Every issue this item's state derives from: the
        `issue:` field's numbers, then the prose citations, each
        once. The field stays the exclusive tie — the one-item-
        per-issue rule, the label checks and the edit refusals
        key off `issues` — while the prose citations are shared
        references (DepthDriver's #730 is also-cited by two
        items) that derivation must still read, or it computes
        an item's state from part of its citation."""
        out = list(self.issues)
        for num in self.also_cites:
            if num not in out:
                out.append(num)
        return out

    @property
    def manual(self) -> str:
        return self.fields.get("manual", "")

    @property
    def ahead(self) -> str:
        return self.fields.get("ahead", "")

    @property
    def status(self) -> str:
        return self.fields.get("status", "planned")

    @property
    def needs(self) -> str:
        return self.fields.get("needs", "")

    @property
    def group(self) -> str:
        return self.fields.get("group", "")

    @property
    def want(self) -> str:
        return self.fields.get("want", "")


def _truthy(value: str) -> bool:
    """A ``stretch:`` value as a boolean: only `true` counts."""
    return value.strip().lower() == "true"


@dataclass
class Roadmap:
    pillars: list[Pillar] = dc_field(default_factory=list)
    milestones: list[Milestone] = dc_field(default_factory=list)
    items: list[Item] = dc_field(default_factory=list)
    section_lines: dict[str, int] = dc_field(default_factory=dict)
    mode_value: str = ""  # the raw `mode:` line; absent means milestones
    start: str = ""
    deadline: str = ""
    top_lines: dict[str, int] = dc_field(default_factory=dict)
    # Derived-once-per-parse caches (#312): the by-id indexes and
    # the stretch-phase answer. A parsed model does not change
    # under its readers — derivation builds a new Roadmap rather
    # than mutating one — so each is computed on first use and
    # shared by every lookup after.
    _indexes: dict | None = dc_field(default=None, repr=False, compare=False)
    _stretch_phase_memo: bool | None = dc_field(
        default=None, repr=False, compare=False
    )

    @property
    def mode(self) -> str:
        """The effective mode: `pillars` only when declared so."""
        return "pillars" if self.mode_value == "pillars" else "milestones"

    @property
    def group_noun(self) -> str:
        return "pillar" if self.mode == "pillars" else "milestone"

    def groups(self) -> list:
        """The roadmap's grouping entries, in source order."""
        return self.pillars if self.mode == "pillars" else self.milestones

    def _index(self, kind: str) -> dict:
        """One of this roadmap's by-id indexes, built on first use
        (#312): the build is the only full scan; every lookup after
        it is a dict read. First occurrence wins, exactly as the
        linear scans' `next(...)` behaved on a duplicate id."""
        if self._indexes is None:
            groups: dict[str, Pillar | Milestone] = {}
            for g in self.groups():
                groups.setdefault(g.id, g)
            pillars: dict[str, Pillar] = {}
            for p in self.pillars:
                pillars.setdefault(p.id, p)
            milestones: dict[str, Milestone] = {}
            for m in self.milestones:
                milestones.setdefault(m.id, m)
            items: dict[str, Item] = {}
            for it in self.items:
                items.setdefault(it.id, it)
            by_group: dict[str, list[Item]] = {}
            for it in self.items:
                by_group.setdefault(self.group_id_of(it), []).append(it)
            by_milestone: dict[str, list[Item]] = {}
            for it in self.items:
                by_milestone.setdefault(it.milestone, []).append(it)
            self._indexes = {
                "groups": groups, "pillars": pillars,
                "milestones": milestones, "items": items,
                "by_group": by_group, "by_milestone": by_milestone,
            }
        return self._indexes[kind]

    def _note_item_added(self, it: Item) -> None:
        """Keep the by-id indexes honest when an edit appends an
        item to ``items`` (sync's imports): the item is findable by
        the lookups from the moment it lands."""
        if self._indexes is None:
            return
        self._indexes["items"].setdefault(it.id, it)
        self._indexes["by_group"].setdefault(
            self.group_id_of(it), []
        ).append(it)
        self._indexes["by_milestone"].setdefault(it.milestone, []).append(it)

    def group_by_id(self, gid: str):
        return self._index("groups").get(gid)

    def pillar_by_id(self, pid: str) -> Pillar | None:
        return self._index("pillars").get(pid)

    def milestone_by_id(self, mid: str) -> Milestone | None:
        return self._index("milestones").get(mid)

    def item_by_id(self, iid: str) -> Item | None:
        return self._index("items").get(iid)

    def group_id_of(self, it: Item) -> str:
        """The id of the group an item belongs to ('' = holding pen)."""
        return it.pillar if self.mode == "pillars" else it.milestone

    def items_of(self, mid: str) -> list[Item]:
        return list(self._index("by_milestone").get(mid, ()))

    def items_of_group(self, gid: str) -> list[Item]:
        return list(self._index("by_group").get(gid, ()))

    def pen_items(self) -> list[Item]:
        """The holding pen: items with no group, in source order."""
        return list(self._index("by_group").get("", ()))

    def assigned_items(self) -> list[Item]:
        """Every item that belongs to a group (not the pen)."""
        return [it for it in self.items if self.group_id_of(it)]

    def is_stretch(self, it: Item) -> bool:
        """An item is stretch when it or its group is marked so."""
        if _truthy(it.stretch):
            return True
        group = self.group_by_id(self.group_id_of(it))
        return group is not None and _truthy(group.stretch)

    def plan_items(self) -> list[Item]:
        """Assigned, non-stretch items: the plan the roadmap is
        measured against until it completes."""
        return [it for it in self.assigned_items() if not self.is_stretch(it)]

    def stretch_items(self) -> list[Item]:
        return [it for it in self.assigned_items() if self.is_stretch(it)]

    def stretch_phase(self) -> bool:
        """True when every non-stretch item is done (vacuously true
        for an all-stretch roadmap): stretch work joins the counts.
        The answer is computed once per parse and remembered —
        renders ask per group, and the model a parse produced does
        not change under them (#312)."""
        if self._stretch_phase_memo is None:
            self._stretch_phase_memo = all(
                it.status == "done" for it in self.plan_items()
            )
        return self._stretch_phase_memo

    def counted_items(self) -> list[Item]:
        """The items the totals, percentages and badge count: the
        plan, plus stretch work once the stretch phase begins."""
        if self.stretch_phase():
            return self.assigned_items()
        return self.plan_items()
