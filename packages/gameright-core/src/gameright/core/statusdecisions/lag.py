from __future__ import annotations
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from ..found import Found, _gh_json, _root, github_stand_down
from ..statuspacket import _iso, _parse_ts
from .handler import _refusal


LAG_PROVENANCE = (
    "each surface read at {at}; every stamp's age "
    "computed against the bound the surface itself "
    "declares — the surfaces are verified, never edited"
)


_STAMP_RE = re.compile(
    r"lag-stamp:\s*reconciled\s+(\S+)\s+against\s+(.+?)\s*;"
    r"\s*bound\s+(\d+)\s*([mhd])\b"
)


def parse_stamp(text: str) -> tuple[dict | None, str | None]:
    """(stamp, problem): the surface's one stamp —
    its reconciled instant, the source it was
    reconciled against, and its declared bound. Two
    stamp lines are a problem (which one governs is
    ambiguous); a stamp line that does not parse is
    a problem; no stamp line is no stamp, which the
    run names unstamped rather than malformed."""
    stamp_lines = [
        line for line in text.splitlines() if "lag-stamp:" in line
    ]
    if not stamp_lines:
        return None, None
    if len(stamp_lines) > 1:
        return None, (
            f"the surface carries {len(stamp_lines)} stamp "
            "lines; one stamp governs a surface, and two "
            "make its freshness ambiguous"
        )
    match = _STAMP_RE.search(stamp_lines[0])
    if match is None:
        return None, (
            "its stamp line does not parse — the grammar is "
            "<!-- lag-stamp: reconciled <ISO instant> against "
            "<source>; bound <N><m|h|d> -->"
        )
    instant = _parse_ts(match.group(1))
    if instant is None:
        return None, (
            f"its stamp's instant ({match.group(1)}) is not "
            "an ISO instant this check can read"
        )
    amount = int(match.group(3))
    unit = match.group(4)
    bound = timedelta(days=amount) if unit == "d" else timedelta(
        hours=amount
    ) if unit == "h" else timedelta(minutes=amount)
    return {
        "instant": instant,
        "source": match.group(2).strip(),
        "bound": bound,
        "bound_text": f"{amount}{unit}",
    }, None


def _age_words(delta: timedelta) -> str:
    seconds = int(delta.total_seconds())
    if seconds < 3600:
        return f"{max(seconds // 60, 0)} minutes"
    if seconds < 86400:
        return f"{seconds // 3600} hours"
    return f"{seconds // 86400} days"


def compute_lag(surfaces: list[Path], moment: datetime) -> dict:
    """The lag section for the named surfaces: each
    read, its stamp parsed, its age set against its
    own declared bound. The state is defective on any
    stale / unstamped / malformed surface, unverified
    on any unreadable one, sound when every named
    surface stands fresh."""
    rows: list[dict] = []
    defects = 0
    unverified = 0
    fresh = 0
    for path in surfaces:
        row: dict = {"surface": str(path)}
        if not path.is_file():
            row["state"] = "unverified"
            row["detail"] = (
                "the surface is not there to read; an "
                "absent surface is never fresh"
            )
            unverified += 1
            rows.append(row)
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            row["state"] = "unverified"
            row["detail"] = "the surface cannot be read as UTF-8 text"
            unverified += 1
            rows.append(row)
            continue
        stamp, problem = parse_stamp(text)
        if problem is not None:
            row["state"] = "malformed-stamp"
            row["detail"] = problem
            defects += 1
            rows.append(row)
            continue
        if stamp is None:
            row["state"] = "unstamped"
            row["detail"] = (
                "no lag stamp stands on this surface, so "
                "nothing names when it was last reconciled "
                "or against what; a hand-kept surface "
                "without its stamp is a surface whose lag "
                "is unknown by construction"
            )
            defects += 1
            rows.append(row)
            continue
        age = moment - stamp["instant"]
        row["stamp"] = stamp
        row["age"] = age
        if age.total_seconds() < 0:
            row["state"] = "malformed-stamp"
            row["detail"] = (
                f"its stamp's instant "
                f"({_iso(stamp['instant'])}) stands in the "
                "future of this run"
            )
            defects += 1
        elif age <= stamp["bound"]:
            row["state"] = "fresh"
            fresh += 1
        else:
            row["state"] = "stale"
            defects += 1
        rows.append(row)
    if defects:
        state = "defective"
    elif unverified:
        state = "unverified"
    else:
        state = "sound"
    return {
        "state": state,
        "provenance": LAG_PROVENANCE.format(at=_iso(moment)),
        "counts": {
            "surfaces": len(surfaces),
            "fresh": fresh,
            "defects": defects,
            "unverified": unverified,
        },
        "rows": rows,
    }


def lag_lines(section: dict) -> list[str]:
    lines: list[str] = []
    for row in section["rows"]:
        label = f"Lag check: {row['surface']}"
        if row["state"] == "fresh":
            stamp = row["stamp"]
            lines.append(
                f"{label} — fresh: reconciled "
                f"{_iso(stamp['instant'])} against "
                f"{stamp['source']}; age "
                f"{_age_words(row['age'])} inside its "
                f"declared bound {stamp['bound_text']}."
            )
        elif row["state"] == "stale":
            stamp = row["stamp"]
            lines.append(
                f"{label} — DEFECT stale: reconciled "
                f"{_iso(stamp['instant'])} against "
                f"{stamp['source']}; age "
                f"{_age_words(row['age'])} is past its "
                f"declared bound {stamp['bound_text']} — "
                "the surface's own word for how fresh it "
                "must stand, and it does not stand there."
            )
        elif row["state"] == "unverified":
            lines.append(f"{label} — UNVERIFIED: {row['detail']}.")
        else:
            lines.append(
                f"{label} — DEFECT {row['state']}: "
                f"{row['detail']}."
            )
    counts = section["counts"]
    if section["state"] == "sound":
        lines.append(
            f"Lag check: every named surface stands fresh — "
            f"{counts['fresh']} of {counts['surfaces']}, "
            "each inside the bound it declares for itself."
        )
    elif section["state"] == "unverified":
        lines.append(
            f"Lag check: {counts['unverified']} of "
            f"{counts['surfaces']} surfaces could not be "
            "read — the stamps are unverified, and an "
            "unread surface is never fresh."
        )
    else:
        lines.append(
            "Lag check: the defects above stand — a "
            "hand-kept surface past its own declared bound, "
            "or carrying no stamp at all, is a surface the "
            "house is reading on faith."
        )
    return lines


def run_lag_check(
    surfaces: list[Path], *, now: datetime | None = None
) -> tuple[Found, dict]:
    """(Found, section) for one lag read over the
    named surfaces. Nothing is written; the run fails
    on any state but sound."""
    moment = now if now is not None else datetime.now(timezone.utc)
    section = compute_lag(surfaces, moment)
    counts = section["counts"]
    lines = [
        f"lag check over {counts['surfaces']} surface(s) "
        f"({counts['fresh']} fresh, {counts['defects']} "
        f"defect(s), {counts['unverified']} unverified)",
    ]
    lines.extend(lag_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "state": section["state"],
        "surfaces": counts["surfaces"],
        "fresh": counts["fresh"],
        "defects": counts["defects"],
        "unverified": counts["unverified"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def lag_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status lag-check``."""
    raw = [str(s) for s in (getattr(ctx.args, "surface", None) or [])]
    if not raw:
        return _refusal(
            ctx,
            [
                "REFUSED: no surface is named. A lag check "
                "names the surfaces it reads — gameright "
                "status lag-check --surface PATH "
                "(repeatable) — and a check over no surfaces "
                "would pass over an empty universe, which "
                "this family does not do.",
                "The check did not run.",
            ],
            "no-surface",
        )
    surfaces: list[Path] = []
    for item in raw:
        path = Path(item).expanduser()
        surfaces.append(
            path.resolve()
            if path.is_absolute()
            else (Path.cwd() / path).resolve()
        )
    found, _section = run_lag_check(surfaces)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
