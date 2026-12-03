"""The Rogue Trader Man O' War configuration (05_rogue-traders.md, "Man O'
War Configuration"): a Brig hull (60pts, 6 hits, 25cm, 1 shield, 5+, 2
turrets, no weapons) built up from chassis, defences, a dorsal weapon, a prow
weapon and port / starboard weapon sets, each a ship option with its points.

"Any weapons sharing the same range, type, and firing arc must be combined
into a single weapon" (`merge_weapons`). Not built: Fortune (not tracked for
any Rogue Trader option, docs/TODO.md) and the Special Refits (Appendix 2's
Imperial and Xenos Refits tables; their effects aren't built yet, docs/TODO.md 5).
Every option name starts "MoW"."""
from __future__ import annotations

from typing import Dict, List

CLASS = "Rogue Trader Man O' War (base Brig)"
GALLEON, GRAND, LINE = ("MoW chassis: Galleon", "MoW chassis: Grand Galleon",
                        "MoW chassis: Ship of the Line")
CHASSIS = (GALLEON, GRAND, LINE)
LR, LFR, F = ["left", "right"], ["left", "front", "right"], ["front"]
CRAFT = {"craft_types": ["fighter", "bomber"], "craft_speeds": {"fighter": 30, "bomber": 20},
         "craft_speed": 30}


def _opt(name, desc, cost, effect, restrictions=()):
    return {"name": name, "description": desc, "points_cost": cost, "effect": effect,
            "restrictions": list(restrictions)}


def _w(name, wtype, rng, strength, arcs, **kw):
    d = {"name": name, "weapon_type": wtype, "range_cm": rng, "strength": strength,
         "arcs": list(arcs)}
    d.update(kw)
    return d


def _ps(kind: str, rng: int, fp: int) -> List[Dict]:
    """A port / starboard set: one mount each side (firing L and R)."""
    if kind == "bays":
        return [_w(f"{side} Launch Bays", "launch_bay", 30, fp, [], **CRAFT)
                for side in ("Port", "Starboard")]
    name = "Macrobatteries" if kind == "battery" else "Lances"
    return [_w(f"Port {name}", kind, rng, fp, ["left"]),
            _w(f"Starboard {name}", kind, rng, fp, ["right"])]


# (label, points, kind, range, FP / bays a side, max sets, galleon or larger only, extra)
PS_SETS = (
    ("Small Macrobatteries 30cm FP6", 15, "battery", 30, 6, 3, False, {}),
    ("Small Macrobatteries 45cm FP4", 15, "battery", 45, 4, 3, False, {}),
    ("Cargo Module + Macrobatteries 30cm FP4", 20, "battery", 30, 4, 3, False,
     {"add_special_rules": ["transport:2"]}),
    ("Launch Bay (1 squadron a side)", 25, "bays", 30, 1, 1, False, {}),
    ("Large Macrobatteries 30cm FP10", 30, "battery", 30, 10, 2, True, {}),
    ("Large Macrobatteries 45cm FP6", 30, "battery", 45, 6, 2, True, {}),
    ("Large Macrobatteries 60cm FP4", 30, "battery", 60, 4, 2, True, {}),
    ("Heavy Lances 30cm FP4", 45, "lance", 30, 4, 1, True, {}),
    ("Long-Range Lances 45cm FP2", 45, "lance", 45, 2, 1, True, {}),
    ("Launch Bays (2 squadrons a side)", 50, "bays", 30, 2, 1, True, {}),
)
LARGE_GROUP = "mow_large_macro"        # "(0-2) Large Macrobatteries", any of the ranges


def ps_name(label: str, i: int) -> str:
    return f"MoW P/S set: {label}" + (f" ({i + 1})" if i else "")


def options(row: dict) -> List[Dict]:
    if row.get("name") != CLASS:
        return []
    big = "requires_any:" + "|".join(CHASSIS)
    out = [
        _opt(GALLEON, "+20pts (2 Fortune, not tracked). +2 Hits, -5cm speed, a dorsal weapon.",
             20, {"stat_delta": {"hits_max": 2, "speed": -5}}, ["group:mow_chassis"]),
        _opt(GRAND, "+40pts (4 Fortune, not tracked). +4 Hits, -5cm speed, a second port / "
             "starboard weapon set.", 40, {"stat_delta": {"hits_max": 4, "speed": -5}},
             ["group:mow_chassis"]),
        _opt(LINE, "+60pts (6 Fortune, not tracked). +6 Hits, -10cm speed, a battleship with a "
             "dorsal weapon and a second port / starboard set; no Come to New Heading.", 60,
             {"stat_delta": {"hits_max": 6, "speed": -10},
              "set": {"ship_type": "battleship"}, "add_special_rules": ["ponderous"]},
             ["group:mow_chassis"]),
        _opt("MoW: +1 Turret", "+10pts. +1 turret (up to two).", 10,
             {"stat_delta": {"turrets": 1}}),
        _opt("MoW: +1 Turret (2)", "+10pts. A second +1 turret.", 10,
             {"stat_delta": {"turrets": 1}}, ["requires:MoW: +1 Turret"]),
        _opt("MoW: +1 Shield", "+15pts (1 Fortune, not tracked). +1 shield.", 15,
             {"stat_delta": {"shields_max": 1}}),
        _opt("MoW: +2 Shields", "+30pts (2 Fortune, not tracked). +2 shields; 10+ hits only "
             "(Grand Galleon or Ship of the Line).", 30, {"stat_delta": {"shields_max": 2}},
             ["requires_any:" + GRAND + "|" + LINE]),
        _opt("MoW: 6+ Prow Armour", "+20pts. 6+ prow armour.", 20,
             {"set": {"armor_prow": "6+"}}),
        _opt("MoW dorsal: Macrobatteries 60cm FP6", "+25pts. Dorsal macrobatteries (L/F/R); "
             "Galleon or Ship of the Line.", 25,
             {"merge_weapons": [_w("Dorsal Macrobatteries", "battery", 60, 6, LFR)]},
             ["group:mow_dorsal", "requires_any:" + GALLEON + "|" + LINE]),
        _opt("MoW dorsal: Lances 60cm FP2", "+35pts. Dorsal lances (L/F/R); Galleon or Ship "
             "of the Line.", 35, {"merge_weapons": [_w("Dorsal Lances", "lance", 60, 2, LFR)]},
             ["group:mow_dorsal", "requires_any:" + GALLEON + "|" + LINE]),
        _opt("MoW prow: Lances 30cm FP3", "+25pts (1 Fortune, not tracked). Prow lances (F); "
             "Brig only.", 25, {"merge_weapons": [_w("Prow Lances", "lance", 30, 3, F)]},
             ["group:mow_prow", "excludes_group:mow_chassis"]),
        _opt("MoW prow: Macrobatteries 60cm FP6", "+25pts. Prow macrobatteries (L/F/R); not a "
             "Brig, not with 6+ prow armour.", 25,
             {"merge_weapons": [_w("Prow Macrobatteries", "battery", 60, 6, LFR)]},
             ["group:mow_prow", big]),
        _opt("MoW prow: Torps 30cm S6", "+25pts. Prow torpedoes (F).", 25,
             {"merge_weapons": [_w("Prow Torps", "torpedo", 30, 6, F, torpedo_type="standard",
                                   torpedo_speed=30)]},
             ["group:mow_prow"]),
    ]
    for label, cost, kind, rng, fp, most, large, extra in PS_SETS:
        for i in range(most):
            eff = {"merge_weapons": _ps(kind, rng, fp)}
            eff.update(extra)
            rest = [big] if large else []
            if i:
                rest.append("requires:" + ps_name(label, i - 1))
            out.append(_opt(ps_name(label, i), f"+{cost}pts. A port / starboard set: "
                            + ("launch bays" if kind == "bays" else f"{rng}cm FP{fp} a side")
                            + (" (galleon or larger)" if large else "") + ".", cost, eff, rest))
    return out


def chassis_of(upgrades) -> str:
    """"brig", "galleon", "grand" or "line" from a Man O' War's options."""
    ups = set(upgrades or [])
    return ("line" if LINE in ups else "grand" if GRAND in ups
            else "galleon" if GALLEON in ups else "brig")


def max_sets(chosen) -> int:
    """One set; the Grand Galleon and Ship of the Line one more; a Man O' War
    with 8+ hits (any chassis refit) may take one more (+2 Fortune)."""
    n = 1
    if GRAND in chosen or LINE in chosen:
        n += 1
    if any(c in chosen for c in CHASSIS):
        n += 1
    return n


def errors(entry, chosen: List[str]) -> List[str]:
    """The port / starboard sets: at least one, at most `max_sets`; at most
    two Large Macrobatteries sets; Heavy Lances not with Dorsal Lances; Prow
    Macrobatteries not with 6+ Prow Armour."""
    if getattr(entry, "ship_class", "") != CLASS:
        return []
    out = []
    sets = [c for c in chosen if c.startswith("MoW P/S set:")]
    if not sets:
        out.append("A Man O' War needs a port / starboard weapon set.")
    if len(sets) > max_sets(chosen):
        out.append(f"At most {max_sets(chosen)} port / starboard weapon set(s) on this chassis.")
    if sum(1 for c in sets if "Large Macrobatteries" in c) > 2:
        out.append("At most two Large Macrobatteries sets.")
    if any("Heavy Lances" in c for c in sets) and "MoW dorsal: Lances 60cm FP2" in chosen:
        out.append("Heavy Lances can't be taken with Dorsal Lances.")
    if "MoW prow: Macrobatteries 60cm FP6" in chosen and "MoW: 6+ Prow Armour" in chosen:
        out.append("Prow Macrobatteries can't be taken with 6+ Prow Armour.")
    return out
