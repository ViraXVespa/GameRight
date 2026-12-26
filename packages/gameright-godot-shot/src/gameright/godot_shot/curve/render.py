"""The curve's four slices and the level-gap histogram, with names from config."""
from __future__ import annotations


class _Agg:
    def __init__(self) -> None:
        self.runs = self.deaths = 0
        self.duration = self.dmg = 0.0

    def add(self, death: bool, duration: float, dmg: float) -> None:
        self.runs += 1
        self.deaths += 1 if death else 0
        self.duration += duration
        self.dmg += dmg

    def fmt(self) -> str:
        n = float(self.runs) or 1.0
        return f"{self.runs} {self.deaths / n:.3f} {self.duration / n:.3f} {self.dmg / n:.3f}"


def _num(value, cast=float, default=0):
    try:
        return cast(value)
    except (TypeError, ValueError):
        return default


def _weapon_level(row: dict, f: dict, slot: str) -> int:
    gear = row.get(f["gear"])
    if isinstance(gear, list):
        for piece in gear:
            if isinstance(piece, dict) and str(piece.get(f["gear_slot"], "")) == slot:
                return _num(piece.get(f["gear_level"], 0), int)
    return 0


def _floors(row: dict, f: dict, dead: bool) -> list[dict]:
    raw = row.get(f["floors"])
    if isinstance(raw, list) and raw:
        return [x for x in raw if isinstance(x, dict)]
    return [{f["floor_n"]: row.get(f["deepest"], 1), f["floor_time"]: row.get(f["duration"], 0),
             f["floor_damage"]: row.get(f["damage"], 0), f["floor_deaths"]: 1 if dead else 0}]


def _block(title: str, header: str, groups: dict) -> list[str]:
    out = [title, header]
    for key, agg in sorted(groups.items(), key=lambda kv: tuple(str(p) for p in kv[0])):
        out.append(" ".join(str(p) for p in key) + " " + agg.fmt())
    return out


def _gap_key(key: str):
    return (0, int(key), "") if key.lstrip("-").isdigit() else (1, 0, key)


def render(runs: list[dict], cfg: dict) -> list[str]:
    f = cfg["fields"]
    deaths = {str(v) for v in cfg["death_values"]}
    skills = cfg["weapon_skills"]
    combat = set(cfg["combat_stats"])
    floor_cycle: dict = {}
    weapon_skill: dict = {}
    weapon_floor: dict = {}
    affix_band: dict = {}
    gaps: dict = {}
    death_gaps: dict = {}
    for row in runs:
        dead = str(row.get(f["end"], "")) in deaths
        duration = _num(row.get(f["duration"], 0))
        dmg = _num(row.get(f["damage"], 0))
        cycle = _num(row.get(f["cycle"], 0), int)
        weapon = str(row.get(f["weapon"], ""))
        level = _weapon_level(row, f, str(cfg["weapon_slot"]))
        skill = str(skills.get(weapon, weapon if weapon else "none"))
        for floor in _floors(row, f, dead):
            n = _num(floor.get(f["floor_n"], 0), int)
            fd = _num(floor.get(f["floor_deaths"], 0), int) > 0
            key_fc, key_wf = (cycle, n), (weapon, n, level)
            floor_cycle.setdefault(key_fc, _Agg()).add(fd, _num(floor.get(f["floor_time"], 0)), _num(floor.get(f["floor_damage"], 0)))
            weapon_floor.setdefault(key_wf, _Agg()).add(fd, _num(floor.get(f["floor_time"], 0)), _num(floor.get(f["floor_damage"], 0)))
        weapon_skill.setdefault((skill, level), _Agg()).add(dead, duration, dmg)
        gear = row.get(f["gear"])
        for piece in gear if isinstance(gear, list) else []:
            if not isinstance(piece, dict) or not isinstance(piece.get(f["affixes"]), list):
                continue
            plv = _num(piece.get(f["gear_level"], 0), int)
            for affix in piece[f["affixes"]]:
                aid = str(affix.get(f["affix_id"], "")) if isinstance(affix, dict) else ""
                if aid in combat:
                    affix_band.setdefault((aid, plv), _Agg()).add(dead, duration, dmg)
        raw = row.get(f["kill_gap"])
        if isinstance(raw, dict):
            for key, count in raw.items():
                gaps[str(key)] = gaps.get(str(key), 0) + _num(count, int)
        if row.get(f["death_gap"]) is not None:
            key = str(_num(row.get(f["death_gap"]), int))
            death_gaps[key] = death_gaps.get(key, 0) + 1
    parts = [
        _block("slice floor_cycle", "cycle floor runs death_rate mean_duration mean_dmg", floor_cycle),
        _block("slice weapon_skill", "skill ilvl runs death_rate mean_duration mean_dmg", weapon_skill),
        _block("slice weapon_floor", "weapon floor ilvl runs death_rate mean_duration mean_dmg", weapon_floor),
        _block("slice combat_affix", "affix ilvl runs death_rate mean_duration mean_dmg", affix_band),
        ["level_gap", "gap kills"] + [f"{k} {gaps[k]}" for k in sorted(gaps, key=_gap_key)]
        + ["death_delta value runs"] + [f"{k} {death_gaps[k]}" for k in sorted(death_gaps, key=_gap_key)],
    ]
    out: list[str] = []
    for block in parts:
        out += block + [""]
    return out[:-1]
