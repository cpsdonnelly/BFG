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
# Engine Refits (Imperial; Xenos where it differs) and the Xenos Ship / Weapon
# Refits; a name shared by both tables is one refit (Appendix 2). Not built:
# Evasive Jets, Gravity Anchor (UNBUILT: never rolled or offered).
ENGINE_REFITS = {
    1: ("Arrester Engines", "refit:arrester"),
    2: ("Navigational Shields", "refit:nav_shields"),
    3: ("Auxiliary Power Relays", "refit:aux_power"),
    4: ("Secondary Reactors", "secondary_reactors"),
    5: ("Manoeuvring Thrusters", "refit:manoeuvring_thrusters"),
    6: ("Evasive Jets", "refit:evasive_jets"),
}
XENOS_ENGINE_REFITS = {
    1: ("Silent Running", "refit:silent_running"),
    2: ("Navigational Shields", "refit:nav_shields"),
    3: ("Auxiliary Power Relays", "refit:aux_power"),
    4: ("Secondary Reactors", "secondary_reactors"),
    5: ("Gravity Anchor", "refit:gravity_anchor"),
    6: ("Jink Engines", "refit:jink_engines"),
}
XENOS_SHIP_REFITS = {
    1: ("Improved Logic Engines", "refit:logic_engines"),
    2: ("Signal Jamming Array", "refit:signal_jamming"),
    3: ("Magneto-Gravitic Deflector Field", "refit:mgdf"),
    4: ("Reinforced Hull", "refit:reinforced_hull"),
    5: ("Refraction Shield", "refit:refraction_shield"),
    6: ("Extraordinary Repair Systems", "refit:extra_repair"),
}
XENOS_WEAPON_REFITS = {
    1: ("Extra Turrets", "refit:extra_turrets"),
    2: ("Auto-loaders", "refit:auto_loaders"),
    3: ("Rail-Accelerated Torpedoes", "refit:rail_torps"),
    4: ("Piercing Ammunition", "refit:piercing_ammo"),
    5: ("Xenos Weapon Emplacement", "refit:xenos_emplacement"),
    6: ("Motion-Tracking Targeters", "refit:motion_tracking"),
}
UNBUILT = {"refit:evasive_jets", "refit:gravity_anchor"}
# Points (Appendix 2: 5 / 5 / 10 / 10 / 20 / 20 by D6 on every sub-table)
COST_BY_ROLL = {1: 5, 2: 5, 3: 10, 4: 10, 5: 20, 6: 20}
XENOS_LANCE = {"name": "Dorsal Lance (Xenos Weapon Emplacement)", "weapon_type": "lance",
               "range_cm": 60, "strength": 1, "arcs": ["left", "front", "right"],
               "location": "Dorsal"}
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
    if rule in UNBUILT:
        return False                  # not built yet: re-rolled (docs/TODO.md 5)
    if rule == "refit:rail_torps" and not any(
            w.get("weapon_type") == "torpedo" for w in ship.get("weapons") or []):
        return False                  # (reading: no torpedoes, nothing to refit)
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
    elif rule == "refit:aux_power":
        d["speed"] = (d.get("speed") or 0) + 5
    elif rule == "refit:manoeuvring_thrusters":
        d["special_rules"].append("turn_distance_minus5")
    elif rule == "refit:xenos_emplacement":
        # "a Dorsal Lance (60cm, FP1, L/F/R) ... always a basic lance. However,
        # if the ship already has a standard lance with the same range and
        # firing arcs, add +1 to that weapon's firepower instead"
        same = next((w for w in d.get("weapons") or [] if w.get("weapon_type") == "lance"
                     and w.get("range_cm") == 60 and set(w.get("arcs") or [])
                     == {"left", "front", "right"} and not _special_lance(w)), None)
        d["weapons"] = [dict(w) for w in d.get("weapons") or []]
        if same is not None:
            for w in d["weapons"]:
                if w == same:
                    w["strength"] = (w.get("strength") or 0) + 1
                    break
        else:
            d["weapons"].append(dict(XENOS_LANCE))
    return d


def _special_lance(w) -> bool:
    """Not a standard lance: pulsars, phantom lances, cutting beams and the like."""
    return any(w.get(k) for k in ("pulsar", "phantom", "cutting_beam", "particle_whip",
                                  "zzapp", "hits_on"))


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
    if order in ("all_ahead_full", "burn_retros") and has(ship, "refit:arrester"):
        return 1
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


# ── Buying refits (where a faction rule or fleet list allows it) ───────────

IMPERIAL_TABLES = (("Engine", ENGINE_REFITS), ("Ship", SHIP_REFITS), ("Weapon", WEAPON_REFITS))
XENOS_TABLES = (("Engine", XENOS_ENGINE_REFITS), ("Ship", XENOS_SHIP_REFITS),
                ("Weapon", XENOS_WEAPON_REFITS))


def purchase_options(row: dict, which=("Imperial", "Xenos"), prefix: str = "",
                     max_cost: int = 99, limit: int = 2, extra=()) -> List[Dict]:
    """Options to buy refits at their points (`refit` effect): one per refit
    name (a name shared by both tables is one refit, `group:refit_<rule>`), at
    most `limit` on the ship (`max_group:refits`). Unbuilt refits aren't offered."""
    out, seen = [], {}
    for table_name, tables in (("Imperial", IMPERIAL_TABLES), ("Xenos", XENOS_TABLES)):
        if table_name not in which:
            continue
        for cat, table in tables:
            for n, (name, rule) in table.items():
                cost = COST_BY_ROLL[n]
                if rule in UNBUILT or cost > max_cost:
                    continue
                opt_name = f"{prefix}{table_name} refit: {name}"
                if (rule, table_name) in seen:
                    continue
                seen[(rule, table_name)] = True
                out.append({"name": opt_name,
                            "description": f"+{cost}pts. {cat} Refit (Appendix 2).",
                            "points_cost": cost, "effect": {"refit": rule},
                            "restrictions": [f"group:refit_{rule}",
                                             f"max_group:refits:{limit}"] + list(extra)})
    return out


# ── Jink Engines (Xenos Engine Refit) ───────────────────────────────────────
# "At the start of the shooting phase, the ship may take a leadership test. If
# it is passed, the ship gains a 6+ saving throw against hits from enemy direct
# fire weapons until the end of the turn. This save cannot be used while
# braced." Readings: tested at the start of each shooting phase in which the
# enemy fires (IGOUGO: the enemy's; alternate activation: every one), always
# taken (a failed test costs nothing); the save is rolled for each hit before
# shields, never while braced.
JINK = "jink:"


def jink_start(gs, dice, shooter: int) -> None:
    """The ships the shooter's enemies own with Jink Engines test Leadership."""
    from . import recorder as _rec
    with _rec.flow():
        for s in gs.get_ships():
            if s.player == shooter or s.status != "active" or s.is_disengaged \
                    or "refit:jink_engines" not in s.special_rules \
                    or f"{JINK}{gs.turn_number}" in s.special_rules:
                continue
            jink_test(gs, dice, s.id)


def jink_test(gs, dice, ship_id: str) -> bool:
    from .chaos_undivided import before_test
    s = before_test(gs, gs.get_ship_by_id(ship_id), "Jink Engines")
    roll = dice.roll_2d6(f"{s.name} Jink Engines: Leadership test (Ld {s.leadership})")
    if roll > s.leadership:
        gs.report(f"{s.name} fails to jink (rolled {roll})")
        return False
    fresh = gs.get_ship_by_id(ship_id)
    fresh.special_rules = [r for r in fresh.special_rules if not r.startswith(JINK)] \
        + [f"{JINK}{gs.turn_number}"]
    gs.update_ship(fresh)
    gs.report(f"{s.name} jinks (rolled {roll}): a 6+ save against direct fire this turn")
    return True


def jink_saves(gs, dice, target, hits: int, attacker_id: str) -> int:
    """Hits saved by an active jink (6+ each); none while braced."""
    if hits <= 0 or f"{JINK}{gs.turn_number}" not in (target.special_rules or []) \
            or target.special_order == "brace_for_impact":
        return 0
    a = gs.get_ship_by_id(attacker_id) if attacker_id else None
    if a is not None and a.player == target.player:
        return 0
    rolls = dice.roll_d6(hits, f"{target.name} Jink Engines saves (6+)")
    n = sum(1 for r in rolls if r >= 6)
    if n:
        gs.report(f"  {target.name} jinks clear of {n} hit(s)")
    return n

