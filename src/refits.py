"""Imperial Refits: the Ship and Weapon Refit sub-tables (Appendix 2,
17_appendix-2-refits-and-crew-skills.md), and Lord Admiral Rath's Pride of
Bakka (01_imperial-navy.md): "his ship gains one Ship Refit and one Weapon
Refit from the Imperial Refits table for free, both rolled randomly before
each game".

Each refit is a ship rule. Already matched from ship profiles and options:
Improved Sensor Array (`improved_sensor_array`), Overloaded Shield Capacitors
(`overloaded_shields`), Targeting Matrix (`targeting_matrix`). Added here:
`refit:logic_engines` (no -1 Ld for blast markers on command checks),
`refit:damage_control` (an extra damage-control die), `refit:reinforced_hull`
(+25% hits rounding up, -5cm speed; not escorts), `refit:shield_generator`
(+1 shields), `refit:extra_turrets` (+1 turrets), `refit:auto_loaders` (+1 Ld
on Reload Ordnance checks), `refit:fire_control` (+1 Ld on Lock On checks),
`refit:turbo_weapons` (no right shift for gunnery beyond 30cm),
`refit:motion_tracking` (on All Ahead Full, Burn Retros or Come to New Heading
its weapons lose only 25%, rounding up, as Tactical Reserves). The Engine
Refits aren't built. Pure logic."""
from __future__ import annotations

import math
from typing import Dict, List, Optional

# D6 -> (name, rule)
SHIP_REFITS = {
    1: ("Improved Logic Engines", "refit:logic_engines"),
    2: ("Improved Sensor Array", "improved_sensor_array"),
    3: ("Superior Damage Control", "refit:damage_control"),
    4: ("Reinforced Hull", "refit:reinforced_hull"),
    5: ("Additional Shield Generator", "refit:shield_generator"),
    6: ("Overloaded Shield Capacitors", "overloaded_shields"),
}
WEAPON_REFITS = {
    1: ("Extra Turrets", "refit:extra_turrets"),
    2: ("Auto-loaders", "refit:auto_loaders"),
    3: ("Superior Fire Control", "refit:fire_control"),
    4: ("Turbo Weapons", "refit:turbo_weapons"),
    5: ("Targeting Matrix", "targeting_matrix"),
    6: ("Motion-Tracking Targeters", "refit:motion_tracking"),
}
PRIDE = "pride_of_bakka"                       # Rath: rolls both before the game

ORDNANCE_TYPES = ("torpedo", "launch_bay", "mine_launcher")


def has(ship, rule: str) -> bool:
    rules = ship.get("special_rules") if isinstance(ship, dict) else ship.special_rules
    return rule in (rules or [])


def can_take(ship: Dict, rule: str) -> bool:
    """Re-roll a result the ship can't take: it has it already, Reinforced Hull
    on an escort, Extra Turrets at 6+, Auto-loaders with no ordnance."""
    if has(ship, rule):
        return False
    if rule == "refit:reinforced_hull" and ship.get("ship_type") == "escort":
        return False
    if rule == "refit:extra_turrets" and (ship.get("turrets") or 0) >= 6:
        return False
    if rule == "refit:auto_loaders" and not any(
            w.get("weapon_type") in ORDNANCE_TYPES for w in ship.get("weapons") or []):
        return False
    return True


def apply(ship: Dict, rule: str) -> Dict:
    """The refit on a ship's record (stat changes now, the rest by its rule)."""
    d = dict(ship)
    d["special_rules"] = list(d.get("special_rules") or []) + [rule]
    if rule == "refit:reinforced_hull":
        extra = math.ceil(d["hits_max"] * 1.25) - d["hits_max"]
        d["hits_max"] += extra
        d["hits_remaining"] = (d.get("hits_remaining") or 0) + extra
        d["speed"] = max(0, d["speed"] - 5)
    elif rule == "refit:shield_generator":
        d["shields_max"] = (d.get("shields_max") or 0) + 1
    elif rule == "refit:extra_turrets":
        d["turrets"] = (d.get("turrets") or 0) + 1
    return d


def roll_on(table: Dict, ship: Dict, roller, label: str) -> Optional[int]:
    """A D6 on one sub-table, re-rolling results the ship can't take; None if
    it can take none."""
    if not any(can_take(ship, rule) for _n, rule in table.values()):
        return None
    while True:
        n = roller.roll_d6(1, label)[0]
        if can_take(ship, table[n][1]):
            return n


def pride_of_bakka(gs, dice, ai_dice=None) -> List[str]:
    """Before the game: Rath's ship rolls a Ship Refit and a Weapon Refit."""
    logs = []
    for i, d in enumerate(gs.ships):
        if PRIDE not in (d.get("special_rules") or []):
            continue
        from .teams import is_ai
        from .models import Ship
        ai = is_ai(gs, d["player"], Ship.from_dict(d))
        roller = ai_dice if (ai and ai_dice is not None) else dice
        for title, table in (("Ship Refit", SHIP_REFITS), ("Weapon Refit", WEAPON_REFITS)):
            n = roll_on(table, d, roller, f"{d.get('name')} Pride of Bakka: {title} (D6)")
            if n is None:
                continue
            name, rule = table[n]
            d = apply(d, rule)
            logs.append(f"{d.get('name')} (the Pride of Bakka) rolls {n}: {name}")
        d["special_rules"] = [r for r in d["special_rules"] if r != PRIDE]
        gs.ships[i] = d
    return logs


# ── Effects read by the engine ──────────────────────────────────────────────

def order_ld_bonus(ship, order: str) -> int:
    if order == "reload_ordnance" and has(ship, "refit:auto_loaders"):
        return 1
    if order == "lock_on" and has(ship, "refit:fire_control"):
        return 1
    return 0


def motion_tracking(ship, value: int) -> Optional[int]:
    """On a movement order: lose only 25% (rounding up), else None."""
    if has(ship, "refit:motion_tracking") and getattr(ship, "special_order", "") in (
            "all_ahead_full", "burn_retros", "come_to_new_heading"):
        return math.ceil(value * 0.75)
    return None
