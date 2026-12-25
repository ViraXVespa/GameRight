from __future__ import annotations
from dataclasses import dataclass, field as dc_field


# ---------------------------------------------------------------------------
# the parsed roadmap
# ---------------------------------------------------------------------------


@dataclass
class Pillar:
    id: str
    title: str
    start: int  # line index of the entry
    end: int  # line index of the entry's last line (folded titles span)
    stretch: str = ""
    by: str = ""
    nested: bool = False  # the `P1:` + indent-4 fields shape (vs a scalar title)
    field_spans: dict[str, tuple[int, int]] = dc_field(default_factory=dict)


@dataclass
class Milestone:
    id: str
    title: str
    start: int  # line index of the entry
    end: int  # line index of the entry's last line (folded titles span)
    pillar: str = ""  # the retired #118 layering; parsed so v3 can refuse it
    stretch: str = ""
    by: str = ""
    nested: bool = False  # the `M1:` + indent-4 fields shape (vs a scalar title)
    field_spans: dict[str, tuple[int, int]] = dc_field(default_factory=dict)
