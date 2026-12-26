"""Config for `shot curve`: where the playtest db is and what its rows call things.

The config is a JSON object. `db` is the SQLite path (a --db flag wins).
`table`, `body_column` and optional `id_column` name where each run's JSON
body is stored. `fields` renames the run fields the curve reads (defaults
are the demo's names); `death_values` lists the end conditions counted as
deaths; `weapon_skills` maps a starting weapon to its skill; `combat_stats`
lists the affix ids counted in the combat-affix slice.
"""
from __future__ import annotations

import json
from pathlib import Path

DEFAULT_FIELDS = {
    "end": "end_cond",
    "duration": "duration",
    "damage": "dmg_taken",
    "cycle": "cycle",
    "weapon": "start_weapon",
    "deepest": "deepest",
    "floors": "floors",
    "floor_n": "n",
    "floor_time": "dt",
    "floor_damage": "dmg_taken",
    "floor_deaths": "deaths",
    "gear": "gear",
    "gear_slot": "slot",
    "gear_level": "ilvl",
    "affixes": "affixes",
    "affix_id": "id",
    "kill_gap": "kill_delta",
    "death_gap": "death_delta",
}


class ConfigError(Exception):
    pass


def load(path: str | None, root: Path) -> dict:
    if not path:
        raise ConfigError("no curve config named: pass --config FILE. Nothing was read.")
    p = Path(path)
    if not p.is_absolute() and not p.is_file():
        p = root / p
    if not p.is_file():
        raise ConfigError(f"curve config not found: {path}. Nothing was read.")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ConfigError(f"curve config {path} is not valid JSON: {exc}. Nothing was read.") from None
    if not isinstance(data, dict):
        raise ConfigError(f"curve config {path} must be a JSON object. Nothing was read.")
    for key in ("table", "body_column"):
        if not isinstance(data.get(key), str) or not data[key]:
            raise ConfigError(f"curve config {path} needs \"{key}\". Nothing was read.")
    fields = dict(DEFAULT_FIELDS)
    given = data.get("fields") or {}
    if not isinstance(given, dict):
        raise ConfigError(f"curve config {path}: \"fields\" must be an object. Nothing was read.")
    unknown = sorted(set(given) - set(DEFAULT_FIELDS))
    if unknown:
        raise ConfigError(f"curve config {path}: unknown field names {', '.join(unknown)}. Nothing was read.")
    fields.update({k: str(v) for k, v in given.items()})
    data["fields"] = fields
    data.setdefault("death_values", ["death", "dispel"])
    data.setdefault("weapon_skills", {})
    data.setdefault("combat_stats", [])
    data.setdefault("weapon_slot", "weapon")
    data["_dir"] = p.parent
    return data
