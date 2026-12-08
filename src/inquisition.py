"""Inquisitors, the Ordos Majoris and their upgrades (04_inquisition-grey-knights.md,
Imperium pp.99-101, p.108).

Options (offered on the capital ships of the Imperial Navy, Adeptus
Mechanicus, Space Marine and Inquisition catalogs, unlocked by the
Inquisitorial Fleet Detachment / Banisher Fleet's `list_options`):
- Inquisitors (Detachment): "Inquisitor (Ld9) 50 points; (0-1) Inquisitor
  Lord (Ld10) 75 points", each of one Ordo; up to two re-rolls (25 / 50).
- Inquisitorial retinue (+15): an Inquisitorial cruiser or a ship with an
  Inquisitor; attackers re-roll boarding actions and raids against it.
- Ordo upgrades (a fleet with an Inquisitor of that Ordo; a ship never mixes
  Ordos): Hereticus Battle Sister detachment (+5, any capital ship; crew +1, +2
  with Celestians), Celestian bodyguards (+5; teleport results re-rolled, or
  2D6 pick one with Battle Sisters); Xenos hellfire sentry guns (free; +2D3
  troops defending a boarding action), Deathwatch kill-team (+15; teleport 2D6
  pick one, +2), Deathwatch Terminators (+30, the Inquisitor Lord's ship; 3D6
  pick two, +2); Malleus Grey Knight Purifiers (+15, one Inquisition vessel; as
  the kill-team), Paladins (+30, the Lord's ship; as the Terminators),
  Interceptors (+5, Banisher battle barges / strike cruisers; teleport results
  re-rolled). Honour guards: one a ship; a non-Space Marine ship with one
  follows Teleport Assault.
"Inquisition vessels" are the Inquisition catalog's ships and any capital ship
with an Inquisitor or Elite Captain aboard ("may purchase upgrades as if it were
an Inquisition vessel"). Navy and Mechanicus carriers with an Inquisitor
aboard may swap their craft for gun-cutters. The Secret Ploys per Ordo:
`subplots.faction_subplots`. Radical Inquisitors: the Hereticus Purgator vessel
and the Malleus Marks of Chaos (`radical_options`); not built: Malleus
daemonhosts, the Xenos reserves and Xenos refits. Pure data / logic."""
from __future__ import annotations

import re
from typing import Dict, List, Optional

ORDOS = ("Hereticus", "Xenos", "Malleus")
FACTIONS = ("Imperial Navy", "Adeptus Mechanicus", "Space Marines",
            "Inquisition & Grey Knights")
ELITE_CAPTAIN = "Elite Captain (+1 Ld, max 9)"


def inquisitor_name(ordo: str, lord: bool) -> str:
    return (f"Inquisitor Lord (Ordo {ordo}, Ld 10)" if lord
            else f"Inquisitor (Ordo {ordo}, Ld 9)")


INQUISITORS = [inquisitor_name(o, lord) for o in ORDOS for lord in (False, True)]
LORDS = [inquisitor_name(o, True) for o in ORDOS]
BANISHER_INQUISITORS = ["Ordo Malleus Inquisitor Lord (Ld 10)",
                        "Elite Daemonhunter: Ordo Malleus Inquisitor (Ld 9)"]
BANISHER_PURIFIERS = "Grey Knight Purifiers (Banisher)"
GUN_CUTTERS = "Inquisitor: gun-cutters"


def ordo_of(option_name: str) -> Optional[str]:
    m = re.search(r"Ordo (Hereticus|Xenos|Malleus)", option_name)
    return m.group(1) if m else None


def _opt(name, desc, cost, effect, restrictions=()):
    return {"name": name, "description": desc, "points_cost": cost, "effect": effect,
            "restrictions": list(restrictions)}


def options(row: dict) -> List[Dict]:
    """The Inquisitor and Ordo options for one catalog ship (capital ships of
    the Imperial factions)."""
    if row.get("faction") not in FACTIONS or not (row.get("hits") and row["hits"] > 1):
        return []
    inq_vessel = row["faction"] == "Inquisition & Grey Knights"
    grey_knights = (row.get("name") or "").startswith("Grey Knights")
    aboard = "requires_any:" + "|".join(INQUISITORS + [ELITE_CAPTAIN])
    vessel = [] if inq_vessel else [aboard]      # "as if it were an Inquisition vessel"
    out: List[Dict] = []
    if not grey_knights:
        for ordo in ORDOS:
            for lord in (False, True):
                ld, cost = (10, 75) if lord else (9, 50)
                out.append(_opt(inquisitor_name(ordo, lord),
                                f"{cost}pts (Inquisitorial Fleet Detachment, 1-3"
                                f"{', 0-1 Lords' if lord else ''}): Ld {ld}, Ordo {ordo}.",
                                cost, {"set": {"leadership": ld, "leadership_table": ""},
                                       "add_special_rules": ["inquisitor",
                                                             f"ordo:{ordo.lower()}"]},
                                ["group:fleet_commander"]
                                + (["fleet_max_group:inq_lord:1"] if lord else [])))
        out += [_opt(f"Inquisitor: {n} re-roll{'s' if n > 1 else ''}",
                     f"+{25 * n}pts: {n} re-roll{'s' if n > 1 else ''} for any ship in the fleet.",
                     25 * n, {"rerolls": n}, ["group:inq_rerolls", "requires_any:"
                                              + "|".join(INQUISITORS)]) for n in (1, 2)]
        if not inq_vessel:
            out.append(_opt(ELITE_CAPTAIN, "Secondary commander, 30pts (0-3; a fleet led by an "
                            "Inquisitor).", 30,
                            {"add_special_rules": ["ld_bonus:1:9", "secondary_commander"]},
                            ["group:fleet_commander", "fleet_max:3"]))
            out.append(_opt("Elite Captain: re-roll", "+15pts: one re-roll for this ship or "
                            "its squadron only.", 15, {"set": {"own_rerolls": 1}},
                            [f"requires:{ELITE_CAPTAIN}"]))
        retinue_need = [] if row.get("name") == "Inquisitorial Cruiser" else \
            ["requires_any:" + "|".join(INQUISITORS + BANISHER_INQUISITORS)]
        out.append(_opt("Inquisitorial retinue", "+15pts. Attackers re-roll a boarding action "
                        "or hit-and-run raid against this ship (the second result stands).",
                        15, {"add_special_rules": ["inq_retinue"]}, retinue_need))
        out.append(_opt("Ordo Hereticus: Battle Sister detachment", "+5pts. +1 crew damage in "
                        "boarding actions (+2 with Celestian bodyguards).", 5,
                        {"add_special_rules": ["battle_sisters"]}))
        out.append(_opt("Ordo Hereticus: Celestian bodyguards", "+5pts. Re-roll its teleport "
                        "results (with Battle Sisters: 2D6, pick one). Not with any Space "
                        "Marine honour guard.", 5,
                        {"add_special_rules": ["celestians"]}, ["group:honour_guard"] + vessel))
        out.append(_opt("Ordo Xenos: hellfire sentry guns", "Free. +2D3 troop rating when "
                        "defending in a boarding action.", 0,
                        {"add_special_rules": ["hellfire_sentry_guns"]}, vessel))
        out.append(_opt("Ordo Xenos: Deathwatch kill-team", "+15pts. Honour guard: teleport "
                        "attacks roll 2D6, pick one, +2.", 15,
                        {"add_special_rules": ["hg_pick1_plus2", "teleport_assault"]},
                        ["group:honour_guard"] + vessel))
        out.append(_opt("Ordo Xenos: Deathwatch Terminators", "+30pts (the Inquisitor Lord's "
                        "ship). Honour guard: teleport attacks roll 3D6, pick two, +2 each.", 30,
                        {"add_special_rules": ["hg_pick2_plus2", "teleport_assault"]},
                        ["group:honour_guard", "requires_any:" + "|".join(LORDS)]))
    out.append(_opt("Ordo Malleus: Grey Knight Purifiers", "+15pts (one Inquisition vessel). "
                    "Honour guard: teleport attacks roll 2D6, pick one, +2.", 15,
                    {"add_special_rules": ["hg_pick1_plus2", "teleport_assault"]},
                    ["group:honour_guard", "fleet_max:1"] + ([] if grey_knights else vessel)))
    if not grey_knights:
        out.append(_opt("Ordo Malleus: Grey Knight Paladins", "+30pts (the Inquisitor Lord's "
                        "ship). Honour guard: teleport attacks roll 3D6, pick two, +2 each.", 30,
                        {"add_special_rules": ["hg_pick2_plus2", "teleport_assault"]},
                        ["group:honour_guard", "requires_any:" + "|".join(
                            LORDS + ["Ordo Malleus Inquisitor Lord (Ld 10)"])]))
    # Banisher Fleet: Purifiers on a capital ship with a Grey Knights
    # Brother-Captain or the Inquisitor Lord aboard
    out.append(_opt(BANISHER_PURIFIERS, "+15pts (Banisher Fleet; a Brother-Captain's or the "
                    "Inquisitor Lord's ship). Honour guard: teleport attacks roll 2D6, pick "
                    "one, +2.", 15,
                    {"add_special_rules": ["hg_pick1_plus2", "teleport_assault"]},
                    ["group:honour_guard", "requires_any:"
                     "Elite Daemonhunter: Grey Knights Brother-Captain (Ld 9)|"
                     "Ordo Malleus Inquisitor Lord (Ld 10)"]))
    if row["faction"] in ("Imperial Navy", "Adeptus Mechanicus") and any(
            w.get("kind") == "launch_bays" for w in row.get("weapons") or []):
        # "Imperial Navy and Adeptus Mechanicus vessels embarking an Inquisitor
        # may replace all their attack craft (if any) with gun-cutters for
        # free. A ship upgraded this way reduces its launch bay strength by
        # half (rounding up)" (the Inquisitorial Fleet Detachment)
        out.append(_opt(GUN_CUTTERS, "Free (an Inquisitor aboard): all its attack craft "
                        "replaced by gun-cutters (fighter + assault boat, 4+ save, 20cm); "
                        "launch bay strength halved (rounding up).", 0,
                        {"set_craft": {"gun_cutter": 20}, "halve_bays": True},
                        ["requires_any:" + "|".join(INQUISITORS)]))
    if grey_knights and any(k in (row.get("name") or "") for k in ("Battle Barge",
                                                                     "Strike Cruiser")):
        out.append(_opt("Grey Knight Interceptors", "+5pts (Banisher Fleet). Honour guard: "
                        "re-roll its teleport results.", 5,
                        {"add_special_rules": ["teleport_reroll"]}, ["group:honour_guard"]))
    return out


# ── Radical Inquisitors (p.64; the Detachment's "an Inquisitor may be made a
# radical"; a Banisher fleet may not) ──────────────────────────────────────

PURGATOR = "Radical Ordo Hereticus: Purgator vessel"
MALLEUS_MARK = "Radical Ordo Malleus: Mark of "
MALLEUS_INQS = [inquisitor_name("Malleus", lord) for lord in (False, True)]


def radical_options(row: dict) -> List[Dict]:
    """Hereticus: "one battleship or Inquisitorial Cruiser in the fleet may be
    designated as a Purgator vessel"; Malleus: "a ship with an Ordo Malleus
    Inquisitor may take a Mark of Chaos (except Undivided) for +15 pts". Not
    built: Malleus daemonhosts (no cost given), the Xenos reserves and refits."""
    from .booklet_ships import _ship_type
    from .booklet_options import CHAOS_MARKS
    if row.get("faction") not in FACTIONS or (row.get("name") or "").startswith("Grey Knights"):
        return []
    out: List[Dict] = []
    if _ship_type(row) == "battleship" or row.get("name") == "Inquisitorial Cruiser":
        out.append(_opt(PURGATOR, "Free (an Ordo Hereticus Inquisitor in the fleet): always "
                        "an Exterminator; each Fire critical it or its ordnance inflicts "
                        "causes two Fires; every other capital ship -2 Ld unless it carries "
                        "an Inquisitor, Elite Captain or battle sisters.", 0,
                        {"add_special_rules": ["purgator"]}, ["fleet_max:1"]))
    if _ship_type(row) in ("cruiser", "battleship"):
        # Xenos: "a vessel embarking an Ordo Xenos Inquisitor may purchase one
        # upgrade from the Xenos Refits table at the normal cost"
        from .refits import purchase_options
        out += purchase_options(row, which=("Xenos",), prefix="Radical Ordo Xenos: ", limit=1,
                                extra=["requires_any:" + "|".join(
                                    inquisitor_name("Xenos", lord) for lord in (False, True))])
        for god, text in CHAOS_MARKS.items():
            out.append(_opt(f"{MALLEUS_MARK}{god.title()}", f"+15pts (its Ordo Malleus "
                            f"Inquisitor): {text}. No Grey Knights in the fleet.", 15,
                            dict({"add_special_rules": [f"mark:{god}"]},
                                 **({"stat_delta": {"hits_max": 1}} if god == "nurgle"
                                    else {})),
                            ["group:chaos_mark", "requires_any:" + "|".join(MALLEUS_INQS)]))
    return out


PURGATOR_EXEMPT = ("inquisitor", "secondary_commander", "battle_sisters", "purgator")


def purgator_leadership(gs) -> List[str]:
    """Before the battle, after Leadership is rolled: with a Purgator vessel in
    the fleet every other capital ship operates at -2 Ld unless it embarks an
    Inquisitor, Elite Captain or battle sister detachment."""
    logs = []
    for p in sorted({d["player"] for d in gs.ships}):
        if not any("purgator" in (d.get("special_rules") or []) and d["player"] == p
                   for d in gs.ships):
            continue
        for d in gs.ships:
            rules = d.get("special_rules") or []
            if d["player"] != p or d.get("ship_type") not in ("cruiser", "battleship") \
                    or any(r in rules for r in PURGATOR_EXEMPT) or "purgator_ld" in rules:
                continue
            d["leadership"] = (d.get("leadership") or 0) - 2
            d["special_rules"] = list(rules) + ["purgator_ld"]
            logs.append(f"{d.get('name')}: -2 Ld alongside the Purgator vessel "
                        f"(Ld {d['leadership']})")
    return logs


def attacker_ship(gs, key):
    """The ship behind an attack: itself, or the launcher of an ordnance marker."""
    if not key or gs is None:
        return None
    s = gs.get_ship_by_id(key)
    if s is not None:
        return s
    m = next((o for o in gs.ordnance if o.get("id") == key), None)
    return gs.get_ship_by_id(m.get("launched_by")) if m else None


def purgator_fires(gs, attacker_key, target) -> bool:
    """A Fire critical the Purgator vessel or its ordnance inflicts on an enemy."""
    a = attacker_ship(gs, attacker_key)
    return a is not None and "purgator" in (a.special_rules or []) \
        and a.player != target.player


# ── Fleet checks ────────────────────────────────────────────────────────────

def fleet_errors(rows: List[dict], detachment_keys: List[str]) -> List[str]:
    """1-3 Inquisitors (0-1 Lord) in an Inquisitorial Fleet Detachment; an
    Ordo upgrade needs an Inquisitor of that Ordo in the fleet; a ship never
    mixes Ordos; Elite Captains need a fleet with an Inquisitor."""
    errors: List[str] = []
    inqs = [(r, u) for r in rows for u in r.get("upgrades", [])
            if u in INQUISITORS or u == "Ordo Malleus Inquisitor Lord (Ld 10)"]
    fleet_ordos = {ordo_of(u) for _r, u in inqs}
    if "inq_detachment" in detachment_keys:
        n = sum(1 for _r, u in inqs if u in INQUISITORS)
        if not 1 <= n <= 3:
            errors.append(f"An Inquisitorial Fleet Detachment includes 1-3 Inquisitors ({n}).")
    for r in rows:
        ordos = {ordo_of(u) for u in r.get("upgrades", []) if ordo_of(u)}
        if len(ordos) > 1:
            errors.append(f"{r['entry'].ship_class}: upgrades from more than one Ordo "
                          f"({', '.join(sorted(ordos))}).")
        for u in r.get("upgrades", []):
            o = ordo_of(u)
            if o and u not in INQUISITORS and not u.startswith("Ordo Malleus Inquisitor") \
                    and o not in fleet_ordos:
                errors.append(f"{r['entry'].ship_class}: {u} needs an Ordo {o} Inquisitor in "
                              f"the fleet.")
    if any(u.startswith("Radical Ordo Xenos:") for r in rows for u in r.get("upgrades", [])) \
            and any(r["entry"].faction == "space_marines"
                    or any("Deathwatch" in u for u in r.get("upgrades", [])) for r in rows):
        errors.append("No xenos refits with Space Marines or the Deathwatch in the fleet "
                      "(radical Ordo Xenos).")
    if any(u.startswith(MALLEUS_MARK) for r in rows for u in r.get("upgrades", [])) and any(
            r["entry"].ship_class.startswith("Grey Knights")
            or any("Grey Knight" in u for u in r.get("upgrades", [])) for r in rows):
        errors.append("No Grey Knights may be taken with Marks of Chaos (radical Ordo Malleus).")
    if any(ELITE_CAPTAIN in r.get("upgrades", []) for r in rows) and not inqs \
            and "inq_detachment" in detachment_keys:
        errors.append("Elite Captains need a fleet led by an Inquisitor.")
    return errors


# ── Effects ─────────────────────────────────────────────────────────────────

def teleport_dice(rules) -> Optional[tuple]:
    """(dice, kept, bonus) for the Ordo honour guards; None otherwise."""
    rules = rules or []
    if "hg_pick2_plus2" in rules:
        return 3, 2, 2
    if "hg_pick1_plus2" in rules:
        return 2, 1, 2
    if "celestians" in rules and "battle_sisters" in rules:
        return 2, 1, 0
    return None


def teleport_reroll(rules) -> bool:
    rules = rules or []
    return "teleport_reroll" in rules or ("celestians" in rules and "battle_sisters" not in rules)


def crew_bonus(rules) -> int:
    rules = rules or []
    if "battle_sisters" not in rules:
        return 0
    return 2 if "celestians" in rules else 1
