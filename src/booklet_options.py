"""Ship options and fleet commanders from the booklet, as fleet-builder upgrades.

Owner ruling: booklet refits, options and fleet commanders are prose in each
ship's notes and get added one at a time. Each option is a dict that
ship_catalog turns into an UpgradeEntry:

  name, description, points_cost
  effect:        "stat_delta" {field: delta}, "set" {field: value},
                 "remove_weapons" [names], "add_weapons" [weapon dicts],
                 "add_special_rules" [rules], "rerolls" n, "flagship" True
  restrictions:  "group:<g>"      at most one option of group g per ship
                 "requires:<name>" needs that option on the same ship
                 "fleet_unique"   at most one ship in the fleet may take it
                 "sc_variant"     Strike Cruiser Variant: up to half the fleet's
                                  strike cruisers (round down) may take any
"""
import re
from typing import Dict, List

from .chapter_tactics import TACTICS

_THUNDERHAWK_BAY = {"weapon_type": "launch_bay", "range_cm": 30, "strength": 1, "arcs": [],
                    "craft_types": ["thunderhawk"], "craft_speeds": {"thunderhawk": 20},
                    "craft_speed": 20}

# Tactical Flexibility: a Space Marine fleet with no Chapter tactic takes 10pts
# off each Strike Cruiser Variant refit (minimum 0). Variant costs below include
# it; a fleet whose Master of the Fleet takes a Chapter tactic pays the
# difference back (tactical_flexibility_refund).
TACTICAL_FLEXIBILITY = 10


def _variant_cost(pts: int) -> int:
    return max(0, pts - TACTICAL_FLEXIBILITY)


def space_marine_options(row: dict) -> List[Dict]:
    name = row["name"]
    opts: List[Dict] = []
    if name in ("Strike Cruiser", "Vanguard Cruiser"):
        opts.append({
            "name": "Secondary Shield (+1 Shield)",
            "description": "Any number may add +1 Shield for +15pts each.",
            "points_cost": 15, "effect": {"stat_delta": {"shields_max": 1}}})
    if name == "Strike Cruiser":
        opts += [
            {"name": "Variant: prow Bombardment Cannon",
             "description": "Swap prow launch bays for a Bombardment Cannon (30cm FP5 F), "
                            "+10pts (-10 Tactical Flexibility).",
             "points_cost": _variant_cost(10),
             "effect": {"remove_weapons": ["Launch Bays"],
                        "add_weapons": [{"name": "Prow Bombardment Cannon (refit)",
                                         "weapon_type": "battery", "range_cm": 30,
                                         "strength": 5, "arcs": ["front"],
                                         "hits_on": 4, "crit_on": 4}]},
             "restrictions": ["group:prow_bays", "sc_variant", "base_cost:10"]},
            {"name": "Variant: prow torpedoes",
             "description": "Swap prow launch bays for torps (30cm S6 F), free; may fire "
                            "standard or boarding torpedoes.",
             "points_cost": _variant_cost(0),
             "effect": {"remove_weapons": ["Launch Bays"],
                        "add_weapons": [{"name": "Prow Torps", "weapon_type": "torpedo",
                                         "range_cm": 30, "strength": 6, "arcs": ["front"],
                                         "torpedo_type": "standard", "torpedo_speed": 30,
                                         "boarding_torpedoes": True}]},
             "restrictions": ["group:prow_bays", "sc_variant", "base_cost:0"]},
            {"name": "Variant: macrobatteries to launch bays",
             "description": "Swap both macrobatteries for port and starboard launch bays "
                            "(1 Thunderhawk squadron each), +20pts (-10 Tactical Flexibility).",
             "points_cost": _variant_cost(20),
             "effect": {"remove_weapons": ["Port Macrobatteries", "Starboard Macrobatteries"],
                        "add_weapons": [dict(_THUNDERHAWK_BAY, name="Port Launch Bays"),
                                        dict(_THUNDERHAWK_BAY, name="Starboard Launch Bays")]},
             "restrictions": ["sc_variant", "base_cost:20"]},
        ]
    notes = row.get("notes") or ""
    if name == "Strike Cruiser":
        # "any strike cruiser with torpedoes may be armed with boarding torpedoes
        # free, short-burn torpedoes +5pts, or barrage bombs +10pts" (Variant
        # costs: Tactical Flexibility takes 10 off, minimum 0)
        opts += [_opt(f"Torpedoes: {label} (instead of boarding torpedoes)",
                      f"+{cost}pts (-10 Tactical Flexibility).", _variant_cost(cost),
                      {"add_special_rules": [f"torpedo_type:{key}", "no_boarding_torps"]},
                      ["group:torpedo_type", "requires:Variant: prow torpedoes",
                       f"base_cost:{cost}"])
                 for key, label, cost in (("short_burn", "short burn torpedoes", 5),
                                          ("barrage", "barrage bombs", 10))]
    for text, swaps in (
            (("May swap boarding torpedoes for short-burn torpedoes +5pts or barrage bombs +10pts",
              "May replace its boarding torpedoes with either short-burn torpedoes for +5 points "
              "or barrage bombs for +10 points"),
             (("short_burn", "short burn torpedoes", 5), ("barrage", "barrage bombs", 10))),
            (("Specialist Torpedoes: swap boarding torpedoes for short-burn free, or barrage "
              "bombs +5pts",
              "Specialist Torpedoes: may replace its boarding torpedoes with either short-burn "
              "torpedoes for free or barrage bombs for +5 points"),
             (("short_burn", "short burn torpedoes", 0), ("barrage", "barrage bombs", 5)))):
        if any(t in notes for t in text):                   # battle barges, Vanguard
            opts += [_opt(f"Torpedoes: {label} (instead of boarding torpedoes)",
                          f"+{cost}pts." if cost else "Free.", cost,
                          {"add_special_rules": [f"torpedo_type:{key}", "no_boarding_torps"]},
                          ["group:torpedo_type"]) for key, label, cost in swaps]
    if row.get("hull_type") != "Escort" and _sm_capital(row):
        # Crusade and Dominion lists (fleet_lists list_options)
        opts.append(_opt("Veteran honour guard", "+10pts. Double teleport range; teleport "
                         "attacks roll 2D6 and use the best.", 10,
                         {"add_special_rules": ["veteran_honour_guard"]},
                         ["group:honour_guard"]))
    if name == "Space Marine Battle Barge":
        opts.append(_opt(CHAPTER_FLAGSHIP, "Free. Bought in the Chapter Flagship slot (fleet "
                         "1000+pts) instead of as a Command Ship.", 0, {},
                         ["fleet_unique"]))
    if _sm_capital(row):
        mof = "Master of the Fleet (Ld 10)"
        opts += [
            {"name": mof,
             "description": "Fleet commander, 50pts (required at 750+ pts); rides a battle "
                            "barge. Ld 10.",
             "points_cost": 50,
             "effect": {"set": {"leadership": 10, "leadership_table": ""},
                        "add_special_rules": ["fleet_commander"], "flagship": True},
             "restrictions": ["fleet_unique"]},
        ] + [
            {"name": f"Master of the Fleet: {n} re-roll{'s' if n > 1 else ''}",
             "description": f"{n} fleet re-roll{'s' if n > 1 else ''} ({25 * n}pts).",
             "points_cost": 25 * n, "effect": {"rerolls": n},
             "restrictions": ["group:mof_rerolls", f"requires:{mof}"]}
            for n in (1, 2, 3)
        ] + [
            {"name": f"Chapter tactic: {label}",
             "description": ("+15pts. The Master of the Fleet's Chapter tactic, affecting all "
                             "relevant ships (replaces Tactical Flexibility)."),
             "points_cost": 15,
             "effect": {"add_special_rules": [f"chapter_tactic:{key}"]},
             "restrictions": ["group:chapter_tactic", f"requires:{mof}"]}
            for key, label in TACTICS.items()
        ] + [
            {"name": "Master of the Fleet: Terminator honour guard",
             "description": "+25pts. Double teleport range; teleport attacks roll 3D6 and "
                            "use the best two as two raids.",
             "points_cost": 25,
             "effect": {"add_special_rules": ["terminator_honour_guard"]},
             "restrictions": [f"requires:{mof}", "group:honour_guard"]},
        ]
    return opts


CHAPTER_FLAGSHIP = "Chapter Flagship (0-1)"


def is_chapter_flagship(entry, chosen) -> bool:
    """A Venerable Battle Barge or the Ultima is always the Chapter flagship; a
    standard Space Marine Battle Barge only when bought in that slot."""
    return (entry.ship_class == "Ultima Battle Barge" or "venerable" in entry.special_rules
            or CHAPTER_FLAGSHIP in chosen)


def _sm_capital(row: dict) -> bool:
    """A Space Marine capital ship (battle barge, strike, vanguard or venerable
    strike cruiser); not the Fortress-Monastery or escorts."""
    from .booklet_ships import _ship_type
    return (_ship_type(row) in ("cruiser", "battleship")
            and "Fortress" not in row.get("name", ""))


def torpedo_strength(row: dict) -> int:
    """Total printed strength of a booklet ship's torpedo launchers."""
    return sum(int(w["value"]) for w in row.get("weapons") or []
               if w.get("kind") == "weapon" and "Torp" in (w.get("name") or "")
               and w.get("stat") == "S" and str(w.get("value", "")).isdigit())


def torpedo_type_options(row: dict, strength: int = 0, requires: str = "") -> List[Dict]:
    """Imperial Navy and Chaos fleet lists: capital ships armed with torpedoes
    may take short burn, guided torpedoes or barrage bombs at +5 per torpedo
    strength, or the +50pt D3 roll. Owner ruling: one
    type per ship, carried in addition to its other torpedoes. (Guided
    torpedoes and anointed munitions aren't playable yet.)"""
    st = strength or torpedo_strength(row)
    from .booklet_ships import _ship_type
    if not st or _ship_type(row) not in ("cruiser", "battleship"):
        return []                      # "any capital ship armed with torpedoes"
    opts = [{"name": f"Torpedoes: {label}",
             "description": f"Carried as well as its other torpedoes; chosen at each launch. "
                            f"+5pts per torpedo strength ({st}).",
             "points_cost": 5 * st,
             "effect": {"add_special_rules": [f"torpedo_type:{key}"]},
             "restrictions": ["group:torpedo_type"]}
            for key, label in (("short_burn", "short burn (40cm; out of fuel on a 6)"),
                               ("barrage", "barrage bombs (hits stopped by shields)"),
                               ("guided", "guided (turn 45° on a Leadership test)"))]
    # Chaos Anointed Munitions; Imperial Navy "+50 to roll once per game for
    # Seeking/Melta/Vortex" (owner ruling: per ship, the same D3 roll)
    name = ("Torpedoes: Anointed Munitions (D3 at game start)" if "Chaos" in row.get("faction_rules", [])
            else "Torpedoes: roll for Seeking / Melta / Vortex (D3 at game start)")
    opts.append({"name": name,
                 "description": "+50pts. At game start roll a D3: 1 Seeking, 2 Melta, 3 Vortex "
                                "torpedoes, as well as its other torpedoes; one salvo per game.",
                 "points_cost": 50,
                 "effect": {"add_special_rules": ["torpedo_roll:d3_anointed"]},
                 "restrictions": ["group:torpedo_type"]})
    if requires:                       # torpedoes only from a refit (Victory, Mercury...)
        for o in opts:
            o["restrictions"].append("requires_any:" + requires)
    return opts


_REFIT_TABLE = ("D6 at game start: 1 Short Burn, 2 Barrage Bombs, 3 Guided, 4 Seeking*, "
                "5 Melta*, 6 Vortex* (*one salvo per game), as well as its other torpedoes.")


def _ork_torps(dice: str) -> Dict:
    from .combat import dice_value_average
    return {"name": "Prow Torps", "weapon_type": "torpedo", "range_cm": 30,
            "strength": int(dice_value_average(dice)), "arcs": ["front"],
            "strength_dice": dice, "torpedo_type": "standard", "torpedo_speed": 30}


def ork_launcha_options(row: dict) -> List[Dict]:
    """Ork kroozers: "Replace prow heavy gunz with a prow torpedo launcha (30cm
    D6+N F) +Xpts" (Kill Kroozer: with the launcha, may drop both side heavy gunz
    to add +D6, 2D6+N, free), or prow zzapp gunz (30cm D3+1 F); the Kill
    Kroozer's launcha with both side heavy gunz replaced by zzapp gunz."""
    import re
    notes = row.get("notes") or ""
    zz = (re.search(r"prow zzapp gunz \(30cm (D3\+\d+) F\) (free|\+(\d+)pts)", notes)
          or re.search(r"prow zzapp gunz \(Range 30cm, Firepower (D3\+\d+), Front\) "
                       r"(free|for \+(\d+) points)", notes))
    zopts = []
    if zz:
        zd, zc = zz.group(1), int(zz.group(3) or 0)
        zopts.append({"name": f"Prow zzapp gunz ({zd})",
                      "description": f"Replace the prow heavy gunz with prow zzapp gunz (30cm "
                                     f"FP {zd}, F; hit on 5+), "
                                     f"{'free' if not zc else f'+{zc}pts'}.",
                      "points_cost": zc,
                      "effect": {"remove_weapons": ["Prow Heavy Gunz"],
                                 "add_weapon": _ork_zzapp("Prow Zzapp Gunz", zd, ["front"])},
                      "restrictions": ["group:ork_prow"]})
    m = (re.search(r"prow torpedo launcha \(30cm (D6\+\d+) F\) (free|\+(\d+)pts)", notes)
         or re.search(r"prow torpedo launcha \(Speed 30cm, Strength (D6\+\d+), Front\) "
                      r"(free|for \+(\d+) points)", notes))
    if not m:
        return zopts
    dice, cost = m.group(1), int(m.group(3) or 0)
    opts = [{"name": f"Prow torpedo launcha ({dice})",
             "description": f"Replace the prow heavy gunz with a prow torpedo launcha "
                            f"(30cm S {dice}, F), {'free' if not cost else f'+{cost}pts'}.",
             "points_cost": cost,
             "effect": {"remove_weapons": ["Prow Heavy Gunz"], "add_weapon": _ork_torps(dice)},
             "restrictions": ["group:ork_prow"]}]
    if "may drop both side heavy gunz to add +D6" in notes:
        big = "2" + dice
        opts.append({"name": f"Prow torpedo launcha ({big}, no side heavy gunz)",
                     "description": f"The torpedo launcha with both side heavy gunz dropped to "
                                    f"add +D6 (30cm S {big}, F), +{cost}pts.",
                     "points_cost": cost,
                     "effect": {"remove_weapons": ["Prow Heavy Gunz", "Port Heavy Gunz",
                                                   "Starboard Heavy Gunz"],
                                "add_weapon": _ork_torps(big)},
                     "restrictions": ["group:ork_prow"]})
    side = re.search(r"replace both side heavy gunz with zzapp gunz \(30cm (D3\+\d+), L/R\) "
                     r"\+(\d+)pts", notes)
    if side:
        sd, sc = side.group(1), int(side.group(2))
        # reading: the two side mounts stay, each a zzapp gun (docs/UNCONFIRMED_READINGS)
        opts.append({"name": f"Prow torpedo launcha ({dice}), side zzapp gunz ({sd})",
                     "description": f"The torpedo launcha (+{cost}pts) with both side heavy "
                                    f"gunz replaced by zzapp gunz (30cm FP {sd}, L / R; hit "
                                    f"on 5+), +{sc}pts more.",
                     "points_cost": cost + sc,
                     "effect": {"remove_weapons": ["Prow Heavy Gunz", "Port Heavy Gunz",
                                                   "Starboard Heavy Gunz"],
                                "add_weapons": [_ork_torps(dice),
                                                _ork_zzapp("Port Zzapp Gunz", sd, ["left"]),
                                                _ork_zzapp("Starboard Zzapp Gunz", sd,
                                                           ["right"])]},
                     "restrictions": ["group:ork_prow"]})
    return opts + zopts


def _ork_zzapp(name: str, dice: str, arcs) -> Dict:
    from .combat import dice_value_average
    return {"name": name, "weapon_type": "lance", "range_cm": 30,
            "strength": int(dice_value_average(dice)), "arcs": list(arcs), "hits_on": 5,
            "zzapp": True, "strength_dice": dice}


INQ_LORD = "Ordo Malleus Inquisitor Lord (Ld 10)"
GK_GRAND_MASTER = "Grey Knights Grand Master (Ld 10)"
GK_BROTHER_CAPTAIN = "Elite Daemonhunter: Grey Knights Brother-Captain (Ld 9)"
INQ_ELITE_DH = "Elite Daemonhunter: Ordo Malleus Inquisitor (Ld 9)"
INQ_ELITE_CAPTAIN = "Elite Captain (+1 Ld, max 9)"
INQ_TORPS = "Refit: launch bays to Torpedo Salvo"


def inquisition_options(row: dict) -> List[Dict]:
    """Inquisition vessels: the Inquisitorial Cruiser's special refits (no
    change in cost), the Ordo Malleus Inquisitor Lord (Banisher Fleet: Ld 10,
    75pts, one free re-roll), Inferno Torpedoes (+20pts, owner ruling) and
    vortex torpedoes on the Inquisitor Lord's ship if it has torpedoes (+50pts,
    owner ruling)."""
    name = row["name"]
    opts: List[Dict] = []
    has_torps = bool(torpedo_strength(row))
    if name == "Inquisitorial Cruiser":
        opts += [
            {"name": "Refit: dorsal lances to Bombardment Cannon",
             "description": "No change in cost: Bombardment Cannon 30cm FP6 (L/F/R), the "
                            "Space Marine bombardment cannon rules.",
             "points_cost": 0,
             "effect": {"remove_weapons": ["Dorsal Lances"],
                        "add_weapon": {"name": "Dorsal Bombardment Cannon", "weapon_type": "battery",
                                       "range_cm": 30, "strength": 6,
                                       "arcs": ["left", "front", "right"],
                                       "hits_on": 4, "crit_on": 4}}},
            {"name": INQ_TORPS,
             "description": "No change in cost: Torpedo Salvo 30cm S6 (F), standard or "
                            "boarding torpedoes.",
             "points_cost": 0,
             "effect": {"remove_weapons": ["Launch Bays"],
                        "add_weapon": {"name": "Prow Torpedo Salvo", "weapon_type": "torpedo",
                                       "range_cm": 30, "strength": 6, "arcs": ["front"],
                                       "torpedo_type": "standard", "torpedo_speed": 30,
                                       "boarding_torpedoes": True}}},
        ]
    # capital ships, Grey Knights ones included (a Master Daemonhunter rides a
    # battleship or battle barge if one is present)
    capital = bool(row.get("hits") and row.get("hits") > 1)
    if capital:
        opts.append({"name": INQ_LORD,
                     "description": "Fleet commander (Banisher Fleet), 75pts: Ld 10, one free "
                                    "re-roll.",
                     "points_cost": 75,
                     "effect": {"set": {"leadership": 10, "leadership_table": ""},
                                "rerolls": 1,
                                "add_special_rules": ["fleet_commander"], "flagship": True},
                     "restrictions": ["fleet_unique"]})
        # Banisher Fleet's other Master Daemonhunter (Imperium p.109): a Grey
        # Knights Grand Master, Ld 10, 75pts, one free re-roll and up to two
        # more (25 / 50). Not yet: the Grey Knight Paladins that accompany him
        opts.append({"name": GK_GRAND_MASTER,
                     "description": "Fleet commander (Banisher Fleet), 75pts: Ld 10, one free "
                                    "re-roll (Grey Knight Paladins: not modelled yet).",
                     "points_cost": 75,
                     "effect": {"set": {"leadership": 10, "leadership_table": ""},
                                "rerolls": 1,
                                "add_special_rules": ["fleet_commander"], "flagship": True},
                     "restrictions": ["fleet_unique", "group:fleet_commander"]})
        opts += [{"name": f"Inquisitor Lord: {n} extra re-roll{'s' if n > 1 else ''}",
                  "description": f"{n} more fleet commander re-roll{'s' if n > 1 else ''} "
                                 f"({25 * n}pts).",
                  "points_cost": 25 * n, "effect": {"rerolls": 1 + n},
                  "restrictions": ["group:inq_rerolls",
                                   f"requires_any:{INQ_LORD}|{GK_GRAND_MASTER}"]}
                 for n in (1, 2)]
        # Secondary commanders. Banisher Fleet: 0-3 Elite Daemonhunters, Ld 9,
        # 30pts, one free re-roll for their own ship or squadron. Fleet
        # Detachment (a fleet led by an Inquisitor): 0-3 Elite Captains, +1 Ld
        # (max 9), 30pts, may buy one re-roll +15 for their own ship / squadron
        for nm in (GK_BROTHER_CAPTAIN, INQ_ELITE_DH):
            opts.append({"name": nm, "description": "Secondary commander, 30pts: Ld 9 and "
                         "one free re-roll for this ship or its squadron (0-3 in the fleet).",
                         "points_cost": 30,
                         "effect": {"set": {"leadership": 9, "leadership_table": "",
                                            "own_rerolls": 1},
                                    "add_special_rules": ["secondary_commander"]},
                         "restrictions": ["group:fleet_commander",
                                          "fleet_max_group:elite_daemonhunter:3"]})
        opts.append({"name": INQ_ELITE_CAPTAIN, "description": "Secondary commander, 30pts "
                     "(0-3 in the fleet).", "points_cost": 30,
                     "effect": {"add_special_rules": ["ld_bonus:1:9", "secondary_commander"]},
                     "restrictions": ["group:fleet_commander", "fleet_max:3"]})
        opts.append({"name": "Elite Captain: re-roll", "description": "+15pts: one re-roll for "
                     "this ship or its squadron only.", "points_cost": 15,
                     "effect": {"set": {"own_rerolls": 1}},
                     "restrictions": [f"requires:{INQ_ELITE_CAPTAIN}"]})
    torp_needs = [] if has_torps else ([f"requires:{INQ_TORPS}"] if name == "Inquisitorial Cruiser"
                                       else None)
    if torp_needs is not None:
        opts.append({"name": "Inferno Torpedoes",
                     "description": "+20pts (Ordo Hereticus). Melta torpedoes usable any number "
                                    "of times, as well as its other torpedoes; a torpedo-launcher "
                                    "critical hit inflicts D6 Fire results.",
                     "points_cost": 20,
                     "effect": {"add_special_rules": ["torpedo_type:inferno"]},
                     "restrictions": ["group:torpedo_type"] + torp_needs})
        if capital:
            opts.append({"name": "Vortex Torpedoes (Inquisitor Lord's ship)",
                         "description": "+50pts (Ordo Malleus). Vortex torpedoes, one salvo per "
                                        "game, as well as its other torpedoes.",
                         "points_cost": 50,
                         "effect": {"add_special_rules": ["torpedo_type:vortex"]},
                         "restrictions": ["group:torpedo_type", f"requires:{INQ_LORD}"]
                         + torp_needs})
    return opts


def refitted_torpedo_options(row: dict) -> List[Dict]:
    """Adeptus Mechanicus "refitted torpedoes +Npts" and Ork "torps to looted
    torps +20pts" in a ship's notes: a D6 roll at game start (owner ruling for
    Orks: each ship that buys them rolls)."""
    import re
    notes = row.get("notes") or ""
    launcha = ork_launcha_options(row)
    if launcha:
        opts = launcha
        m = re.search(r"torps to looted torps \+(\d+)pts", notes)
        if m:
            opts.append({"name": "Looted Torpedoes (D6 at game start)",
                         "description": f"+{m.group(1)}pts. Needs the torpedo launcha. {_REFIT_TABLE}",
                         "points_cost": int(m.group(1)),
                         "effect": {"add_special_rules": ["torpedo_roll:d6_refitted"]},
                         "restrictions": ["group:torpedo_type", "requires_any:"
                                          + "|".join(o["name"] for o in launcha)]})
        return opts
    if not torpedo_strength(row) and not any(
            "Torp" in (w.get("name") or "") for w in row.get("weapons") or []):
        return []
    m = re.search(r"refitted torpedoes \+(\d+)pts", notes)
    if m:
        return [{"name": "Refitted Torpedoes (D6 at game start)",
                 "description": f"+{m.group(1)}pts. {_REFIT_TABLE}",
                 "points_cost": int(m.group(1)),
                 "effect": {"add_special_rules": ["torpedo_roll:d6_refitted"]},
                 "restrictions": ["group:torpedo_type"]}]
    m = re.search(r"torps to looted torps \+(\d+)pts", notes)
    if m:
        return [{"name": "Looted Torpedoes (D6 at game start)",
                 "description": f"+{m.group(1)}pts. {_REFIT_TABLE}",
                 "points_cost": int(m.group(1)),
                 "effect": {"add_special_rules": ["torpedo_roll:d6_refitted"]},
                 "restrictions": ["group:torpedo_type"]}]
    return []


VSC_PROW = "Strike Cruiser Prow"


def venerable_strike_cruiser_options(row: dict) -> List[Dict]:
    """Designing a Venerable Strike Cruiser (Imperium p.137): the Strike
    Cruiser Prow (6+ prow armour and prow torpedoes 30cm S6 F, replacing any
    prow armament; free with 6+ prow armour, otherwise +25pts; already fitted
    on nova cannon ships), and short-burn torpedoes +5pts or barrage bombs
    +10pts instead of the free boarding torpedoes. Its own profile's refits
    can't be used."""
    opts: List[Dict] = []
    has_torps = bool(torpedo_strength(row))
    if not row.get("strike_cruiser_prow"):
        prow = [f"Prow {w['name']}" for w in row.get("weapons") or [] if w.get("location") == "Prow"]
        six = (row.get("armour") or {}).get("front") == 6
        opts.append({
            "name": VSC_PROW,
            "description": "6+ prow armour and prow torpedoes (30cm S6 F, standard or boarding), "
                           "replacing any prow armament; "
                           + ("free (already 6+ prow armour)." if six else "+25pts."),
            "points_cost": 0 if six else 25,
            "effect": {"remove_weapons": prow,
                       "add_weapon": {"name": "Prow Torps", "weapon_type": "torpedo",
                                      "range_cm": 30, "strength": 6, "arcs": ["front"],
                                      "torpedo_type": "standard", "torpedo_speed": 30,
                                      "boarding_torpedoes": True},
                       "set": {"armor_prow": "6+"},
                       # Ablative Prow Armour is "lost if prow torpedoes taken"
                       "remove_special_rules": ["ablative_prow_armor"]},
        })
    needs = [] if has_torps or row.get("strike_cruiser_prow") else [f"requires:{VSC_PROW}"]
    for key, label, cost in (("short_burn", "short burn torpedoes", 5),
                             ("barrage", "barrage bombs", 10)):
        opts.append({
            "name": f"Torpedoes: {label} (instead of boarding torpedoes)",
            "description": f"+{cost}pts.",
            "points_cost": cost,
            "effect": {"add_special_rules": [f"torpedo_type:{key}", "no_boarding_torps"]},
            "restrictions": ["group:torpedo_type"] + needs})
    return opts


# Fleet commanders (each faction's Fleet Composition; owner rulings for the
# Archmagos and Tau re-roll costs): (name, Ld or None, cost), free re-rolls,
# cost of each extra re-roll count (1, 2, 3 ...).
COMMANDERS = {
    "Imperial Navy": ([("Vice Admiral", 8, 50), ("Fleet Admiral", 9, 75),
                       ("Solar Admiral", 10, 100)], 1, [25, 50, 75]),
    "Chaos": ([("Chaos Lord", 8, 50), ("Chaos Warmaster", 9, 75)], 1, [25, 50]),
    "Adeptus Mechanicus": ([("Archmagos Explorator", 9, 50)], 0, [25, 50]),
    "Tau & Allies": ([("Kor'el", 8, 50), ("Kor'O", 9, 70)], 1, [25, 50]),
    "Rogue Traders": ([("Lord Captain", 8, 50), ("Venerable Lord Captain", 9, 75),
                       ("Pirate Captain", 8, 50)], 1, [25, 50]),
}
# Ork Bosses have no Ld of their own (the ship's rolled Ld; a Freebooter
# Kaptin adds +1) and get re-rolls only from a title (owner ruling)
ORK_BOSSES = [("Warboss", 40), ("Big Mek", 40), ("Freebooter Kaptin", 30)]
ORK_TITLES = [("Big Boss", 1, 20), ("Mega Boss", 2, 40)]
AUTHORITY = "under a Boss's authority"

# Ork kustom upgrades (Xenos p.56; Green Tide list costs): each once per
# character, on the commander's vessel; a Boss or Nob gets one, a Big Boss one
# more, a Mega Boss two more (`kustom_count_errors`).
ORK_KUSTOMS = [
    ("Extra Turrets", 20, "+2 Turrets (max 6).", {"stat_delta": {"turrets": 2},
                                                   "stat_max": {"turrets": 6}}),
    ("Extra Power Field", 20, "+1 Shields.", {"stat_delta": {"shields_max": 1}}),
    ("Mad Meks", 20, "Repairs critical damage on 4+ instead of 6.",
     {"add_special_rules": ["mad_meks"]}),
    ("Mega Armoured Boarding Parties", 15, "Crew damage bonus +2; +1 to its hit-and-run "
     "raids; enemy raids on it -1.", {"add_special_rules": ["mega_armoured_boarders"]}),
    ("Grot Riggers", 15, "+1 Ld on Reload Ordnance.", {"add_special_rules": ["grot_riggers"]}),
    ("More Dakka!", 10, "Once per turn re-roll one weapon's random firepower / strength "
     "(the second result stands).", {"add_special_rules": ["more_dakka"]}),
    ("Soopa Tellyporta", 10, "Teleport attack range 30cm (capital ships only).",
     {"add_special_rules": ["soopa_tellyporta"]}),
]


def ork_kustom_options(row: dict, commander_names: List[str]) -> List[Dict]:
    from .booklet_ships import _ship_type
    capital = _ship_type(row) in ("cruiser", "battleship")
    out = []
    hulk = row.get("name") == "Ork Space Hulk"
    for name, cost, desc, effect in ORK_KUSTOMS:
        if name == "Soopa Tellyporta" and not capital:
            continue
        if hulk:
            # Ork Space Hulk (Xenos p.69): "More Dakka and Extra Power Fields
            # cost double; Mad Meks let it ignore a critical hit on a D6 roll
            # of 6; Extra Turrets make its turrets hit on 4+ and cost +10 more"
            if name in ("More Dakka!", "Extra Power Field"):
                cost *= 2
            elif name == "Mad Meks":
                desc = "Ignores a critical hit on a D6 roll of 6 (space hulk)."
                effect = {"add_special_rules": ["hulk_mad_meks"]}
            elif name == "Extra Turrets":
                cost += 10
                desc = "Its turrets hit on 4+ (space hulk)."
                effect = {"add_special_rules": ["turrets_4plus"]}
        out.append({"name": f"Kustom: {name}", "description": f"+{cost}pts. {desc}",
                    "points_cost": cost, "effect": effect,
                    "restrictions": ["requires_any:" + "|".join(commander_names)]})
    return out


def kustom_count_errors(chosen: List[str]) -> List[str]:
    """A Boss or Nob grants one kustom upgrade, a Big Boss title one more, a
    Mega Boss two more (Green Tide list)."""
    n = sum(1 for c in chosen if c.startswith("Kustom: "))
    if not n:
        return []
    allowed = 1 if any(c.startswith("Ork ") for c in chosen) else 0
    allowed += 1 if "Boss title: Big Boss" in chosen else 0
    allowed += 2 if "Boss title: Mega Boss" in chosen else 0
    return [] if n <= allowed else [f"{n} kustom upgrades but only {allowed} allowed "
                                    f"(one per Boss or Nob, +1 Big Boss, +2 Mega Boss)."]


# Necron commanders (Xenos p.50-51): Harvest fleet Monuments, Dynasty fleet
# Necron Lords; each comes with one free re-roll; more cost 25 (one) / 75 (two).
# Owner ruling (update 55): the Obelisk has no Ld of its own, so its ship rolls
# Ld as normal (Appendix 4), but it still has the Monument's free re-roll.
# (name, Ld or None, cost, ship classes it may go on or None for any capital ship)
NECRON_COMMANDERS = [
    ("Monument: Obelisk", None, 0, None),
    ("Monument: Monolith", 9, 50, ("Cairn Class Tombship", "Scythe Class Harvest Ship")),
    ("Monument: Sepulchre", 10, 75, ("Cairn Class Tombship",)),
    ("Necron Lord: Overlord", 9, 50, None),
    ("Necron Lord: Nemesor", 10, 75, None),
]
NECRON_EXTRA_REROLLS = [25, 75]


def necron_commander_options(row: dict) -> List[Dict]:
    name = row["name"]
    tiers = [t for t in NECRON_COMMANDERS if t[3] is None or name in t[3]]
    names = [n for n, *_ in tiers]
    opts = []
    for n, ld, cost, _ in tiers:
        effect = {"rerolls": 1, "add_special_rules": ["fleet_commander"], "flagship": True}
        if ld is not None:
            effect["set"] = {"leadership": ld, "leadership_table": ""}
        opts.append({"name": n,
                     "description": f"Fleet commander, {cost}pts: "
                                    + (f"Ld {ld}" if ld else "no Ld of its own (the ship rolls "
                                       "Ld as normal)") + ", 1 free re-roll.",
                     "points_cost": cost, "effect": effect,
                     "restrictions": ["fleet_unique", "group:fleet_commander"]})
    opts += [{"name": f"Commander: {k} extra re-roll{'s' if k > 1 else ''}",
              "description": f"{cost}pts.", "points_cost": cost, "effect": {"rerolls": 1 + k},
              "restrictions": ["group:commander_rerolls", "requires_any:" + "|".join(names)]}
             for k, cost in enumerate(NECRON_EXTRA_REROLLS, start=1)]
    return opts


# Necron weapons and upgrades bought in the fleet builder (Xenos p.40-51)
NIGHTMARE_FIELD = {"name": "Nightmare Field", "weapon_type": "nightmare_field", "range_cm": 20,
                   "strength": 1, "arcs": []}
_WHIP_1 = {"name": "Particle Whip", "weapon_type": "lance", "range_cm": 45, "strength": 1,
           "arcs": ["left", "front", "right"], "particle_whip": True}
NECRON_LORDS = ["Necron Lord: Overlord", "Necron Lord: Nemesor"]


def necron_options(row: dict) -> List[Dict]:
    """Necron fleet-builder options: the commanders (Monuments in a Harvest
    fleet, Necron Lords in a Dynasty fleet; each list allows only its own,
    `list_options`), the Sepulchre's free nightmare field, the Lord's vessel
    upgrades, Crypteks, and the Shroud's Dynasty special refits."""
    name = row["name"]
    capital = (row.get("hull_type") or "").lower() != "escort" and "Raider" not in name
    opts = necron_commander_options(row) if capital else []
    for o in opts:
        if o["name"] == "Monument: Sepulchre":
            o["effect"]["add_weapons"] = [dict(NIGHTMARE_FIELD)]
            o["description"] += " A free nightmare field."
    if capital:
        lord = "requires_any:" + "|".join(NECRON_LORDS)
        opts += [
            _opt("Lord's vessel: Bloodswarm Nanoscarabs",
                 "+10pts: +1 to the results of its portal attacks.", 10,
                 {"add_special_rules": ["bloodswarm"]}, [lord]),
            _opt("Lord's vessel: Reciprocating Tesla Pylons",
                 "+15pts: lightning arc firepower +50%, divided equally between its arcs.", 15,
                 {"add_special_rules": ["tesla_pylons"]}, [lord])]
        if name in ("Cairn Class Tombship", "Reaper Class Grand Harvest Ship"):
            opts.append(_opt("Lord's vessel: Nightmare Field",
                             "+25pts (tombship or grand harvest ship).", 25,
                             {"add_weapons": [dict(NIGHTMARE_FIELD)]},
                             [lord]))
    opts += [
        _opt("Cryptek (+1 Ld)", "Secondary commander, 30pts: +1 Ld; 0-2 in the fleet.", 30,
             {"add_special_rules": ["ld_bonus:1:10", "secondary_commander"]},
             ["group:fleet_commander", "fleet_max:2"]),
        _opt("Cryptek: re-roll", "+15pts: one re-roll for this ship or its squadron only.", 15,
             {"set": {"own_rerolls": 1}}, ["requires:Cryptek (+1 Ld)"])]
    if name == "Shroud Class Light Cruiser":
        # Dynasty fleets only: remove the nebuloscope pylons for any
        # combination at no cost; Khopesh + Cartouche make one FP2 whip
        pylons = ["nebuloscope_pylons"]
        opts += [
            _opt("Shroud refit: War Configuration",
                 "Free (no nebuloscope pylons): +2 Hits and +1 Turrets for its negative "
                 "energy veil.", 0,
                 {"remove_special_rules": pylons + ["negative_energy_veil"],
                  "stat_delta": {"hits_max": 2, "turrets": 1}}),
            _opt("Shroud refit: Khopesh Configuration",
                 "Free (no nebuloscope pylons): lightning arc Left / Right only, + a particle "
                 "whip 45cm FP1 (L/F/R).", 0,
                 {"remove_special_rules": pylons, "merge_weapons": [dict(_WHIP_1)],
                  "modify_weapons": [{"match": {"name": "Lightning Arc"},
                                      "set": {"arcs": ["left", "right"]}}]}),
            _opt("Shroud refit: Cartouche Configuration",
                 "Free (no nebuloscope pylons): lightning arc FP8, + a particle whip 45cm FP1 "
                 "(L/F/R).", 0,
                 {"remove_special_rules": pylons, "merge_weapons": [dict(_WHIP_1)],
                  "modify_weapons": [{"match": {"name": "Lightning Arc"},
                                      "set": {"strength": 8}}]})]
    return opts


# Eldar commanders and upgrades (MMS v2.0, 09_eldar.md "Commanders & Upgrades"
# and the fleet lists): Corsair Lords and Gryphon Knights, Craftworld Admirals,
# Farseers, the Seer Council and Aspect Warriors. Each list allows only its own
# (fleet_lists `list_options`). Fleet commanders never go on a Ghostship.
ELDAR_CORSAIR_LORDS = [("Shadow Prince (Ld 9)", 9, 50, []),
                       ("Dragon Prince (Ld 10)", 10, 100, ["eldar_bodyguard"])]
ELDAR_CRAFTWORLD_LORDS = [("Admiral (Ld 9)", 9, 50, []),
                          ("High Admiral (Ld 10)", 10, 100, ["eldar_bodyguard"])]


def _e_batt(loc, fp, arcs=("front",)):
    return {"name": f"{loc} Weapons Battery", "weapon_type": "battery", "range_cm": 30,
            "strength": fp, "arcs": list(arcs), "eldar_battery": True}


def _e_pulsar(fp):
    return {"name": "Prow Pulsar Lance", "weapon_type": "lance", "range_cm": 30,
            "strength": fp, "arcs": ["front"], "pulsar": True}


def _e_torps(s, boarding=False):
    d = {"name": "Keel Torpedoes", "weapon_type": "torpedo", "range_cm": 30, "strength": s,
         "arcs": ["front"], "torpedo_type": "standard", "torpedo_speed": 30,
         "eldar_torpedo": True}
    if boarding:
        d["boarding_torpedoes"] = True
    return d


def _e_bays(s, vampires=False):
    types = ["eldar_fighter", "eldar_bomber"] + (["vampire_assault_boat"] if vampires else [])
    speeds = {"eldar_fighter": 30, "eldar_bomber": 20}
    if vampires:
        speeds["vampire_assault_boat"] = 30
    return {"name": "Launch Bays", "weapon_type": "launch_bay", "range_cm": 30, "strength": s,
            "arcs": [], "craft_types": types, "craft_speeds": speeds, "craft_speed": 30}


def _prow_keel(prow_fp, pulsar_fp, torps, bays):
    """Dragonship / Wraithship (MMS p.6-7): prow weapons battery or pulsar lance;
    keel torpedoes (boarding torpedoes +10) or launch bays (Vampires +10)."""
    return [("prow", f"Prow: Weapons Battery FP{prow_fp}", 0, [_e_batt("Prow", prow_fp)]),
            ("prow", f"Prow: Pulsar Lance FP{pulsar_fp}", 0, [_e_pulsar(pulsar_fp)]),
            ("keel", f"Keel: Torpedoes S{torps}", 0, [_e_torps(torps)]),
            ("keel", f"Keel: Boarding Torpedoes S{torps}", 10, [_e_torps(torps, True)]),
            ("keel", f"Keel: Launch Bays S{bays}", 0, [_e_bays(bays)]),
            ("keel", f"Keel: Launch Bays S{bays} with Vampires", 10, [_e_bays(bays, True)])]


def _ghost(prow_fp, pulsar_fp, keel_fp):
    keel = _e_batt("Keel", keel_fp)
    return [("prow", f"Prow Weapons Battery FP{prow_fp} + Keel Battery FP{keel_fp}", 0,
             [_e_batt("Prow", prow_fp), keel]),
            ("prow", f"Prow Pulsar Lance FP{pulsar_fp} + Keel Battery FP{keel_fp}", 0,
             [_e_pulsar(pulsar_fp), keel])]


# Craftworld ships whose armament is an either / or choice per location (MMS
# v2.0): (location group, option name, cost, weapons). One per location required.
ELDAR_CONFIGS = {
    "Dragonship Class Battle Cruiser": _prow_keel(12, 3, 8, 4),
    "Wraithship Class Attack Cruiser": _prow_keel(8, 2, 4, 2),
    "Ghost Dragon (Ghostship)": _ghost(12, 3, 8),
    "Ghost Wraith (Ghostship)": _ghost(8, 2, 4),
    "Shadowhunter Class Destroyer": [
        ("prow", "Prow: Weapons Battery FP3", 0, [_e_batt("Prow", 3)]),
        ("prow", "Prow: Phantom Lance FP1", 0,
         [{"name": "Prow Phantom Lance", "weapon_type": "lance", "range_cm": 30,
           "strength": 1, "arcs": ["front"], "phantom": True}])],
}


def eldar_configurations(row: dict) -> List[Dict]:
    return [_opt(name, (f"+{cost}pts." if cost else "Free.") + f" One {loc} weapon choice "
                 "required.", cost, {"add_weapons": weapons},
                 [f"group:eldar_{loc}", f"required_group:eldar_{loc}"])
            for loc, name, cost, weapons in ELDAR_CONFIGS.get(row["name"], [])]


def eldar_options(row: dict) -> List[Dict]:
    name = row["name"]
    group = row.get("roster_group") or ""
    ghost = "Ghostship" in name
    capital = "Escorts" not in group and (row.get("hull_type") or "").lower() != "escort" \
        and "Miscellaneous" not in group
    opts: List[Dict] = eldar_configurations(row)
    if capital and not ghost:
        for lords, hero_of, extra, label in (
                (ELDAR_CORSAIR_LORDS, "Dragon Prince (Ld 10)", [25, 50, 100], "Corsair Lord"),
                (ELDAR_CRAFTWORLD_LORDS, "High Admiral (Ld 10)", [25, 50], "Admiral")):
            names = [n for n, *_ in lords]
            for n, ld, cost, rules in lords:
                opts.append(_opt(n, f"Fleet commander, {cost}pts: Ld {ld}, 1 re-roll"
                                    + (", +1 in boarding actions" if rules else "") + ".", cost,
                                 {"set": {"leadership": ld, "leadership_table": ""}, "rerolls": 1,
                                  "add_special_rules": ["fleet_commander"] + rules,
                                  "flagship": True},
                                 ["fleet_unique", "group:fleet_commander"]))
            opts.append(_opt(f"{hero_of.split(' (')[0]}: Hero", "+50pts: Hero status (a Void "
                             "Dragon may be taken; reserves 2:1).", 50,
                             {"add_special_rules": ["eldar_hero"]},
                             [f"requires:{hero_of}", "group:eldar_hero_council"]))
            what = "Farseer" if label == "Admiral" else "re-roll"
            opts += [_opt(f"{label}: {k} extra {what}{'s' if k > 1 else ''}",
                          f"+{c}pts: {k} more fleet re-roll{'s' if k > 1 else ''}.", c,
                          {"rerolls": 1 + k},
                          ["group:commander_rerolls", "requires_any:" + "|".join(names)])
                     for k, c in enumerate(extra, start=1)]
        opts.append(_opt("Seer Council", "+50pts (High Admiral only, not a Hero): Foresight, "
                         "once a battle a retroactive Brace for the commander's ship (4+ "
                         "saves, critical dice re-rolled).", 50, {"add_special_rules": ["seer_council"]},
                         ["requires:High Admiral (Ld 10)", "group:eldar_hero_council"]))
    if capital and not ghost and group.startswith("Craftworld"):
        opts.append(_opt("Aspect Warriors", "+20pts: +1 to its boarding actions and all its "
                         "hit-and-run attacks.", 20, {"add_special_rules": ["aspect_warriors"]}))
    if capital:
        opts.append(_opt("Farseer (ship re-roll)", "+15pts, 0-3: one re-roll for this ship "
                         "only (may go on a Ghostship).", 15, {"set": {"own_rerolls": 1}},
                         ["fleet_max:3"]))
    opts.append(_opt("Gryphon Knight", "+25pts, 0-3: its ship or squadron may attempt a "
                     "command check even if one has been failed this turn.", 25,
                     {"add_special_rules": ["gryphon_knight"]}, ["fleet_max:3"]))
    return opts


# Secondary commanders (s.5): +Ld (or a fixed Ld) and re-rolls usable only
# for their own ship or squadron (`own_rerolls`). (name, Ld effect, cost,
# fleet maximum, re-roll cost or None)
SECONDARY = {
    "Imperial Navy": ("Strategic Commander (+1 Ld, max 9)", "ld_bonus:1:9", 30, 3, 15),
    "Chaos": ("Aspiring Champion (+1 Ld, max 9)", "ld_bonus:1:9", 30, None, 15),
    "Adeptus Mechanicus": ("Magos Explorator (Ld 8)", 8, 25, 3, None),
    # Rogue Trader Fleet Detachment (list-gated): 1 Fortune each (src/fortune.py)
    "Rogue Traders": ("Bond-Captain (+1 Ld, max 8)", "ld_bonus:1:8", 10, 3, 15),
}


def secondary_commander_options(faction: str) -> List[Dict]:
    """A secondary commander can't be the required commander and shares the
    commander group: no ship carries more than one commander of any kind."""
    if faction not in SECONDARY:
        return []
    name, ld, cost, most, rr = SECONDARY[faction]
    effect = ({"add_special_rules": [ld, "secondary_commander"]} if isinstance(ld, str)
              else {"set": {"leadership": ld, "leadership_table": ""},
                    "add_special_rules": ["secondary_commander"]})
    restr = ["group:fleet_commander"] + ([f"fleet_max:{most}"] if most else [])
    opts = [{"name": name, "description": f"Secondary commander, {cost}pts"
             + (" and 1 Fortune." if faction == "Rogue Traders" else "."),
             "points_cost": cost, "effect": effect, "restrictions": restr,
             "fortune": 1 if faction == "Rogue Traders" else 0}]
    if rr:
        opts.append({"name": f"{name.split(' (')[0]}: re-roll",
                     "description": f"+{rr}pts: one re-roll for this ship or its squadron only.",
                     "points_cost": rr, "effect": {"set": {"own_rerolls": 1}},
                     "restrictions": [f"requires:{name}"]})
    return opts


# Named commanders (To do 4). Lord Admiral Rath (Bakka, 1500+pts, list-gated):
# Ld 10, 150, two free re-rolls (Command Genius), +1 defending in boarding
# (Inspiring Presence), The Pride of Bakka (`refits.pride_of_bakka`), more
# re-rolls bought (NAMED_EXTRA_REROLLS). Abaddon (13th Black Crusade, 1000+pts):
# Ld 10, 195, one re-roll each turn that isn't saved (`abaddon`, reset by the
# turn controller), a free Chaos Space Marine crew and Terminators, his retinue
# doubling the troop rating, "You Have Failed Me..." (src/abaddon.py). The
# fleet sizes and Rath's battleship: fleet_lists.named_commander_errors. Kor'O'Mesme (any Tau list): Ld 9, 110, two free
# re-rolls, Superior Pilots (`ordnance.pilots_save`) and Improved Logic Engines on his ship.
NAMED_COMMANDERS = {
    "Imperial Navy": [("Lord Admiral Rath (Ld 10)", 10, 150, 2,
                       ["inspiring_presence", "pride_of_bakka"])],
    "Chaos": [("Warmaster Abaddon (Ld 10)", 10, 195, 1,
               ["abaddon", "csm_crew", "space_marine_crew", "teleport_assault",
                "terminator_honour_guard", "doubles_troops"])],
    "Tau & Allies": [("Kor'O'Mesme (Ld 9)", 9, 110, 2,
                      ["superior_pilots", "refit:logic_engines"])],
}


# Named commanders who "may buy more [re-rolls] normally" (Rath, Command
# Genius): the faction's extra re-roll costs on top of their free ones.
NAMED_EXTRA_REROLLS = {"Lord Admiral Rath (Ld 10)": [25, 50, 75]}


def named_commander_options(faction: str) -> List[Dict]:
    extra = [{"name": f"{n.split(' (')[0]}: {k} extra re-roll{'s' if k > 1 else ''}",
              "description": f"{cost}pts.", "points_cost": cost, "effect": {"rerolls": rr + k},
              "restrictions": ["group:commander_rerolls", f"requires:{n}"]}
             for n, _ld, _c, rr, _r in NAMED_COMMANDERS.get(faction, [])
             for k, cost in enumerate(NAMED_EXTRA_REROLLS.get(n, []), start=1)]
    return extra + [{"name": n, "description": f"Named fleet commander, {cost}pts: Ld {ld}, "
             f"{rr} free re-roll{'s' if rr > 1 else ''}.", "points_cost": cost,
             "effect": {"set": {"leadership": ld, "leadership_table": ""}, "rerolls": rr,
                        "add_special_rules": ["fleet_commander"] + rules, "flagship": True},
             "restrictions": ["fleet_unique", "group:fleet_commander"]}
            for n, ld, cost, rr, rules in NAMED_COMMANDERS.get(faction, [])]


def commander_names(faction_rule: str) -> List[str]:
    if faction_rule == "Orks":
        return [f"Ork {n}" for n, _ in ORK_BOSSES]
    tiers = COMMANDERS.get(faction_rule, ([], 0, []))[0]
    return [f"{n} (Ld {ld})" for n, ld, _ in tiers]


# Wolf-Pack Pirate Fleet (Imperium p.128-129): Pirate Captains (Ld 8, 50pts,
# one free re-roll, up to two more for 25 / 50) on the list's non-xenos
# capital ships, Chaos and Space Marine classes counting as Rogue Trader ships;
# offered only in that list (fleet_lists `list_options`). Not yet: 0-3 captains
# (one per 500pts; the engine keeps one re-roll pool), "most expensive capital
# ship" placement (To do 29), A Problem with Authority (-1 Ld re-rolling).
WOLF_PACK_CAPITALS = ("Murder Cruiser", "Slaughter Cruiser", "Strike Cruiser",
                      "Fanatic Light Cruiser", "Schismatic Light Cruiser",
                      "Heretic Light Cruiser")


def pirate_captain_options(row: dict) -> List[Dict]:
    if row["name"] not in WOLF_PACK_CAPITALS:
        return []
    name = "Pirate Captain (Ld 8)"
    opts = [{"name": name, "description": "Fleet commander (Wolf-Pack), 50pts: Ld 8, "
             "1 free re-roll.", "points_cost": 50,
             "effect": {"set": {"leadership": 8, "leadership_table": ""}, "rerolls": 1,
                        "add_special_rules": ["fleet_commander"], "flagship": True},
             "restrictions": ["fleet_unique", "group:fleet_commander"]}]
    opts += [{"name": f"Pirate Captain: {k} extra re-roll{'s' if k > 1 else ''}",
              "description": f"{cost}pts.", "points_cost": cost, "effect": {"rerolls": 1 + k},
              "restrictions": ["group:commander_rerolls", f"requires:{name}"]}
             for k, cost in ((1, 25), (2, 50))]
    return opts


def fleet_commander_options(row: dict) -> List[Dict]:
    """The faction's fleet commander as options on a capital ship: fixed Ld
    (it supersedes the ship's), free and bought re-rolls, flagship. Ork
    Bosses (one per 500pts) instead keep the ship's rolled Ld and take a title
    for re-rolls."""
    from .booklet_ships import _ship_type
    from .space_hulks import HULKS
    if _ship_type(row) not in ("cruiser", "battleship") and row["name"] not in HULKS:
        return []                        # (a space hulk carries the commander)
    rules = row.get("faction_rules") or []
    name = row["name"]
    if any(k in name for k in ("Commerce Vessel", "Nicassar", "Kroot")):
        return []                        # Demiurg field no commanders; allies
    if "Orks" in rules:
        names = commander_names("Orks")
        opts = [{"name": f"Ork {n}",
                 "description": f"Fleet commander, {cost}pts (one Boss per 500pts; one must "
                                f"lead at 500+pts). Uses the ship's rolled Leadership"
                                + ("; +1 to it." if n == "Freebooter Kaptin" else "."),
                 "points_cost": cost,
                 "effect": {"add_special_rules": ["fleet_commander"]
                            + (["ld_bonus:1"] if n == "Freebooter Kaptin" else [])
                            + (["warboss"] if n == "Warboss" else [])    # doubles troops
                            + (["big_mek"] if n == "Big Mek" else []),   # +1 repair die
                            "flagship": True},
                 "restrictions": ["group:fleet_commander"]} for n, cost in ORK_BOSSES]
        opts.append({"name": "Ork Nob", "description": "Secondary commander, 20pts (up to two "
                     "per 500pts): no bonus of his own; may buy one kustom upgrade.",
                     "points_cost": 20, "effect": {"add_special_rules": ["ork_nob"]},
                     "restrictions": ["group:fleet_commander"]})
        opts += ork_kustom_options(row, names + ["Ork Nob"])
        # Da Ork Clanz (Green Tide list): a Boss backed by a clan for +50% of
        # his cost, its bonus on his own vessel and the ships under his
        # authority ("Clan: X (under a Boss's authority)", ork_clans.authority_errors). Built: Goffs (ram tests always pass,
        # turrets added in boarding actions they start), Evil Sunz (+2D6cm on
        # All Ahead Full), Bad Moons (a random firepower re-rolled a turn,
        # the higher kept), Deathskulls (+1 / -1 on criticals and raids they
        # suffer), Blood Axes (+2 Ld re-rolling command checks); Snakebites
        # free on any ship without a clan (+1 assault point). src/ork_clans.py
        hulk = name == "Ork Space Hulk"
        if not hulk:
            opts.append({"name": "Clan: Snakebites", "description": "Free (a ship or squadron "
                         "without a clan): +1 assault point when it scores assault points.",
                         "points_cost": 0,
                         "effect": {"add_special_rules": ["clan:snakebites"]},
                         "restrictions": ["group:ork_clan"]})
        for clan, key, text in (("Goffs", "goffs", "always pass the ram Leadership test; add "
                                 "turrets to troop rating in boarding actions they start"),
                                ("Evil Sunz", "evil_sunz", "an extra +2D6cm on All Ahead Full"),
                                ("Bad Moons", "bad_moons", "once a turn re-roll one weapon's "
                                 "random firepower / strength, keeping the higher"),
                                ("Deathskulls", "deathskulls", "+1 or -1 to any critical hit or "
                                 "hit-and-run raid result it suffers"),
                                ("Blood Axes", "blood_axes", "+2 Ld when re-rolling a command "
                                 "check")):
            for boss, bcost in ORK_BOSSES:
                if hulk:
                    # "may take any one clan upgrade for free, but gains no clan
                    # bonus; it only marks clan membership for other rules"
                    opts.append({"name": f"Clan: {clan} ({boss})",
                                 "description": "Free: marks the hulk's clan (no bonus).",
                                 "points_cost": 0,
                                 "effect": {"add_special_rules": [f"clan_member:{key}"]},
                                 "restrictions": ["group:ork_clan", f"requires:Ork {boss}"]})
                    continue
                opts.append({"name": f"Clan: {clan} ({boss})",
                             "description": f"+{bcost // 2}pts (+50% of the {boss}): {text}.",
                             "points_cost": bcost // 2,
                             "effect": {"add_special_rules": [f"clan:{key}", key]},
                             "restrictions": ["group:ork_clan", f"requires:Ork {boss}"]})
            if not hulk:
                # a ship under a clan Boss's direct authority: his own escort
                # squadron, or one of a Big Boss's / Mega Boss's further ships
                # or squadrons (ork_clans.authority_errors)
                opts.append({"name": f"Clan: {clan} ({AUTHORITY})",
                             "description": f"Free: {text} (a {clan} Boss's escort squadron, "
                                            "or a ship or squadron under a Big Boss's (1) or "
                                            "Mega Boss's (2) further authority).",
                             "points_cost": 0,
                             "effect": {"add_special_rules": [f"clan:{key}", key]},
                             "restrictions": ["group:ork_clan"]})
        opts += [{"name": f"Boss title: {t}",
                  "description": f"+{cost}pts: {r} fleet commander re-roll{'s' if r > 1 else ''}.",
                  "points_cost": cost, "effect": {"rerolls": r},
                  "restrictions": ["group:boss_title", "requires_any:" + "|".join(names)]}
                 for t, r, cost in ORK_TITLES]
        return opts
    if "Necrons" in rules:
        return necron_options(row)
    faction = next((f for f in COMMANDERS if f in rules), None)
    if faction is None:
        return []
    tiers, free, extra = COMMANDERS[faction]
    names = commander_names(faction)
    named = named_commander_options(faction)
    opts = [{"name": f"{n} (Ld {ld})",
             "description": f"Fleet commander, {cost}pts: Ld {ld}"
                            + (f", {free} free re-roll." if free else "."),
             "points_cost": cost,
             "effect": {"set": {"leadership": ld, "leadership_table": ""},
                        "rerolls": free,
                        "add_special_rules": ["fleet_commander"], "flagship": True},
             "restrictions": ["fleet_unique", "group:fleet_commander"]}
            for n, ld, cost in tiers]
    opts += secondary_commander_options(faction)
    opts += [{"name": f"Commander: {k} extra re-roll{'s' if k > 1 else ''}",
              "description": f"{cost}pts.",
              "points_cost": cost, "effect": {"rerolls": free + k},
              "restrictions": ["group:commander_rerolls", "requires_any:" + "|".join(names)]}
             for k, cost in enumerate(extra, start=1)]
    return opts + named


# ── Imperial Navy profile refits (bfgxr/rules/01_imperial-navy.md roster notes) ──

_NC = {"name": "Prow Nova Cannon", "weapon_type": "nova_cannon", "range_cm": 150,
       "strength": 0, "arcs": ["front"], "min_range_cm": 30}


def _torps(strength: int) -> Dict:
    return {"name": "Prow Torps", "weapon_type": "torpedo", "range_cm": 30, "strength": strength,
            "arcs": ["front"], "torpedo_type": "standard", "torpedo_speed": 30}


def _macro(side_range: int, sets: Dict) -> List[Dict]:
    return [{"match": {"name": f"{side} Macrobatteries", "range_cm": side_range}, "set": sets}
            for side in ("Port", "Starboard")]


def _opt(name, desc, cost, effect, restrictions=()):
    return {"name": name, "description": desc, "points_cost": cost, "effect": effect,
            "restrictions": list(restrictions)}


def mechanicus_refit_options(row: dict) -> List[Dict]:
    """The "Mechanicus Refits" printed in Adeptus Mechanicus profiles (To do 32:
    they weren't offered). Matched on the note text like the Navy's. The prow
    swap is "or refitted torpedoes instead", so it excludes the torpedo types
    (refitted torpedoes are refitted_torpedo_options, group torpedo_type)."""
    notes = row.get("notes") or ""
    if "Mechanicus Refits" not in notes:
        return []
    opts: List[Dict] = []
    m = re.search(r"swap prow torpedoes for a prow nova cannon \(30-150cm Template F\) "
                  r"\+(\d+)pts", notes)
    if m:
        cost = int(m.group(1))
        opts.append(_opt("Refit: prow nova cannon for the torpedoes",
                         f"+{cost}pts. A prow nova cannon (30-150cm, F) instead of the prow "
                         "torpedoes (not with refitted torpedoes).",
                         cost, {"remove_weapons": ["Prow Torps"], "add_weapon": dict(_NC)},
                         ["group:mech_prow", "excludes_group:torpedo_type"]))
    if "swap prow torpedoes for a dorsal lance (30cm FP1 L/F/R) free" in notes:
        opts.append(_opt("Refit: dorsal lance for the prow torpedoes",
                         "Free. A dorsal lance 30cm FP1 (L/F/R) instead of the prow torpedoes "
                         "(not with refitted torpedoes).", 0,
                         {"remove_weapons": ["Prow Torps"],
                          "add_weapon": {"name": "Dorsal Lance", "weapon_type": "lance",
                                         "range_cm": 30, "strength": 1,
                                         "arcs": ["left", "front", "right"]}},
                         ["group:mech_prow", "excludes_group:torpedo_type"]))
    if "plasma-boosted gunnery (30cm Macrobatteries to 45cm) +10pts" in notes or \
            "plasma-boosted gunnery (Macrobatteries to 45cm) +10pts" in notes:
        opts.append(_opt("Refit: plasma-boosted gunnery (30cm macrobatteries to 45cm)",
                         "+10pts.", 10,
                         {"modify_weapons": [
                             {"match": {"name": f"{side} Macrobatteries", "range_cm": 30},
                              "set": {"range_cm": 45}}
                             for side in ("Port", "Starboard", "Prow")]}))
    return opts


def navy_refit_options(row: dict) -> List[Dict]:
    """The refits printed in Imperial Navy profiles. Each is matched on its note
    text, so a reworded export drops the option instead of keeping a stale one.
    Torpedo bomber purchases are torpedo_bomber_options."""
    notes = row.get("notes") or ""
    opts: List[Dict] = []
    torps_from = ""                   # option names that give the ship torpedoes
    torp_strength = 0

    if "AB 30cm +5pts" in notes:
        from .booklet_ships import _IN_CRAFT
        opts.append(_opt("Attack craft: assault boats", "+5pts. Its launch bays may also "
                         "launch assault boats (30cm).", 5,
                         {"add_craft": {_IN_CRAFT["AB"]: 30}}))
    if "swap prow nova cannon for prow torpedoes (30cm S9 F), -10pts" in notes:      # Victory
        opts.append(_opt("Refit: prow torpedoes (S9) for the nova cannon",
                         "-10pts. Prow torpedoes 30cm S9 (F) instead of the prow nova cannon.",
                         -10, {"remove_weapons": ["Prow Nova Cannon"], "add_weapon": _torps(9)},
                         ["group:navy_prow"]))
        torps_from, torp_strength = opts[-1]["name"], 9
    if "swap prow torpedoes for prow nova cannon (30-150cm Template F) +20pts" in notes or \
            "May swap prow torpedoes for a prow nova cannon (30-150cm, Template, F), +20pts" in notes:
        opts.append(_opt("Refit: prow nova cannon for the torpedoes",
                         "+20pts. A prow nova cannon (30-150cm, F) instead of the prow torpedoes.",
                         20, {"remove_weapons": ["Prow Torps"], "add_weapon": dict(_NC)},
                         ["group:navy_prow", "excludes_group:torpedo_type"]))
    if "swap nova cannon for torpedo salvo (30cm S6 F), -20pts" in notes:            # Mercury
        opts.append(_opt("Refit: prow torpedoes (S6) for the nova cannon",
                         "-20pts. A torpedo salvo 30cm S6 (F) instead of the prow nova cannon.",
                         -20, {"remove_weapons": ["Prow Nova Cannon"], "add_weapon": _torps(6)},
                         ["group:navy_prow"]))
        torps_from, torp_strength = opts[-1]["name"], 6
    if "swap prow lances for prow torpedoes (30cm S6 F), no cost change" in notes:   # Dauntless
        opts.append(_opt("Refit: prow torpedoes (S6) for the lances",
                         "Free. Prow torpedoes 30cm S6 (F) instead of the prow lances.",
                         0, {"remove_weapons": ["Prow Lances"], "add_weapon": _torps(6)},
                         ["group:navy_prow"]))
        torps_from, torp_strength = opts[-1]["name"], 6
    if "45cm Macrobatteries to 60cm +10pts" in notes:                                 # Mercury
        opts.append(_opt("Refit: 45cm macrobatteries to 60cm", "+10pts.", 10,
                         {"modify_weapons": _macro(45, {"range_cm": 60})}))
    if "30cm Macrobatteries to 45cm +10pts" in notes:                                 # Tyrant
        opts.append(_opt("Refit: 30cm macrobatteries to 45cm", "+10pts.", 10,
                         {"modify_weapons": _macro(30, {"range_cm": 45})}))
    if "Macrobatteries to FP6 for 45cm range, -5pts" in notes:                        # Dominator
        opts.append(_opt("Refit: macrobatteries 45cm FP6", "-5pts. Port and starboard "
                         "macrobatteries 45cm FP6 instead of 30cm FP12.", -5,
                         {"modify_weapons": _macro(30, {"range_cm": 45, "strength": 6})}))
    if ("reduce its macrobatteries' range to 30cm to increase their firepower to 10" in notes
            or "reduce the range of its macrobatteries to 30cm in order to increase their "
               "firepower to 10" in notes):
        opts.append(_opt("Refit: macrobatteries 30cm FP10", "Free. Port and starboard "    # Exorcist
                         "macrobatteries 30cm FP10 instead of 45cm FP8.", 0,
                         {"modify_weapons": _macro(45, {"range_cm": 30, "strength": 10})}))
    if "Targeting Matrix (Macrobatteries get +1 left column-shift) +15pts" in notes:
        opts.append(_opt("Refit: Targeting Matrix", "+15pts. Macrobatteries get a column "
                         "shift to the left.", 15, {"add_special_rules": ["targeting_matrix"]}))
    if "Extra Turrets 2→3 +10pts" in notes:
        opts.append(_opt("Refit: Extra Turrets (2 to 3)", "+10pts.", 10,
                         {"stat_delta": {"turrets": 1}}))
    if "May buy one of: Prow Torps 30cm S6 (F) +25pts; Comms Uplink +1 Ld +20pts; " \
            "Improved Thrusters (+D6cm on All Ahead Full) +5pts" in notes \
            or "May also buy one of: Prow Torps 30cm S6 (F) +25pts; Comms Uplink +1 Ld +20pts; " \
            "Improved Thrusters (+D6cm on All Ahead Full) +5pts" in notes:            # grand cruisers
        opts += [
            _opt("Refit: Prow Torps (S6)", "+25pts. Prow torpedoes 30cm S6 (F); the ship "
                 "loses Ablative Prow Armour.", 25,
                 {"add_weapon": _torps(6), "remove_special_rules": ["ablative_prow_armor"]},
                 ["group:grand_cruiser_refit"]),
            _opt("Refit: Comms Uplink (+1 Ld)", "+20pts. +1 Leadership (max 10).", 20,
                 {"add_special_rules": ["ld_always:1"]}, ["group:grand_cruiser_refit"]),
            _opt("Refit: Improved Thrusters", "+5pts. +D6cm on All Ahead Full.", 5,
                 {"add_special_rules": ["improved_thrusters"]}, ["group:grand_cruiser_refit"]),
        ]
        torps_from, torp_strength = "Refit: Prow Torps (S6)", 6
    if "swap Macrobatteries for improved sensor array (+2 Ld vs enemy on special orders " \
            "instead of +1 Ld), no cost change" in notes:                             # Cobra
        opts.append(_opt("Refit: improved sensor array", "Free. No macrobattery; enemy "
                         "ships on special orders give +2 Ld instead of +1. The whole "
                         "squadron must match.", 0,
                         {"remove_weapons": ["Macrobattery"],
                          "add_special_rules": ["improved_sensor_array"]}))
    if torps_from and not torpedo_strength(row):
        opts += torpedo_type_options(row, torp_strength, torps_from)
    from .booklet_ships import _ship_type
    if _ship_type(row) in ("cruiser", "battleship"):
        # Bakka only (fleet_lists list_options): Fleet Defence Turrets from the
        # Mechanicus Gifts, and Veteran Captains as the secondary commanders
        opts.append(_opt("Refit: Fleet Defence Turrets", "+5pts (Bakka). -2 Turrets, but "
                         "+1 massed turret to every friendly ship within 15cm, itself "
                         "included (+3 at most as normal).", 5,
                         {"stat_delta": {"turrets": -2},
                          "add_special_rules": ["fleet_defence_turrets"]}))
        # Dominion only: a Space Marine Captain on an Imperial Navy reserve
        # capital ship (Space Marine Ld table; no longer an ally of convenience)
        smc = "Space Marine Captain"
        opts += [_opt(smc, "25pts (Dominion). The ship rolls Leadership on the Space Marine "
                      "table.", 25, {"set": {"leadership_table": "Astartes"},
                                     "add_special_rules": ["space_marine_captain"]},
                      ["group:fleet_commander"]),
                 _opt("Veteran honour guard (Space Marine Captain)", "+10pts. Double teleport "
                      "range; teleport attacks roll 2D6 and use the best.", 10,
                      {"add_special_rules": ["veteran_honour_guard"]}, [f"requires:{smc}"])]
        vc = "Veteran Captain (+1 Ld, max 10)"
        opts += [_opt(vc, "Secondary commander (Bakka), 30pts.", 30,
                      {"add_special_rules": ["ld_bonus:1:10", "secondary_commander"]},
                      ["group:fleet_commander", "fleet_max:3"]),
                 _opt("Veteran Captain: re-roll", "+15pts: one re-roll for this ship or its "
                      "squadron only.", 15, {"set": {"own_rerolls": 1}}, [f"requires:{vc}"])]
    return opts


# ── Adeptus Mechanicus Gifts (02_adeptus-mechanicus.md; one per capital ship) ──
# (D6, name, cost, effect). Vault of Technology's game-start roll uses the
# same table (mechanicus.roll_vault_of_technology).
MECHANICUS_GIFTS = [
    (1, "Emergency Energy Reserves", 0, {"add_special_rules": ["emergency_energy_reserves"]}),
    (2, "Fleet Defence Turrets", 5, {"stat_delta": {"turrets": -2},
                                     "add_special_rules": ["fleet_defence_turrets"]}),
    (3, "Advanced Engines", 5, {"stat_delta": {"speed": 5},          # Auxiliary Power Relays
                                "add_special_rules": ["secondary_reactors"]}),   # +2D6cm AAF
    (4, "Advanced Shields", 10, {"add_special_rules": ["overloaded_shields", "advanced_shields"]}),
    (5, "Advanced Weapons", 10, {"add_special_rules": ["targeting_matrix"],
                                 "modify_weapons": [{"match": {"name_prefix": "Dorsal Lance",
                                                               "weapon_type": "lance"},
                                                     "add": {"strength": 1}}]}),
    (6, "Vault of Technology", 0, {"add_special_rules": ["vault_of_technology"]}),
]
_GIFT_TEXT = {
    1: "While crippled, shields, turrets and weapons lose 25% instead of 50% (round down); "
       "Speed can't drop below 15cm.",
    2: "-2 Turrets, but +1 massed turret to every friendly ship within 15cm, itself included "
       "(+3 at most as normal).",
    3: "Auxiliary Power Relays (+5cm Speed) and Secondary Reactors (+2D6cm on All Ahead Full).",
    4: "Overloaded Shield Capacitors (a D6 per active shield after the enemy rolls to hit; "
       "each 6 discards a hit) and a right column shift on gunnery against it while its "
       "shields are up.",
    5: "Targeting Matrix (a left column shift on all gunnery) and +1 dorsal lance FP.",
    6: "Roll a D6 at the start of the game for a free Gift (on a 6 choose one).",
}


def mechanicus_gift_options(row: dict) -> List[Dict]:
    from .booklet_ships import _ship_type
    if _ship_type(row) not in ("cruiser", "battleship"):
        return []
    return [_opt(f"Gift: {name}", (f"+{cost}pts. " if cost else "Free. ") + _GIFT_TEXT[n],
                 cost, effect, ["group:mechanicus_gift"])
            for n, name, cost, effect in MECHANICUS_GIFTS]


# ── Chaos: Marks of Chaos, Chaos Space Marine crews (07_chaos.md) ─────────────
# Which lists offer them and on which ships is checked by
# fleet_lists._chaos_option_errors (each list's "chaos_options").
CHAOS_MARKS = {"khorne": "the marked ship doubles its troop rating",
               "nurgle": "+1 hit",
               "slaanesh": "enemy ships within 15cm suffer -1 Ld (not cumulative)",
               "tzeentch": "the ship may re-roll a Critical Hits result it suffers (the "
                           "second stands)"}
CSM_CREW = "Chaos Space Marine crew"
CHAOS_TERMINATORS = "Chaos Terminators"


def chaos_options(row: dict) -> List[Dict]:
    from .booklet_ships import _ship_type
    if _ship_type(row) not in ("cruiser", "battleship") or "Space Hulk" in row.get("name", "") \
            or "Planet Killer" in row.get("name", ""):
        return []
    if "Free Mark of" in (row.get("notes") or ""):
        marks = []                     # dedicated battleships: their god's mark, no other
    else:
        marks = [_opt(f"Mark of {god.title()}", f"+15pts. {text}.", 15,
                      dict({"add_special_rules": [f"mark:{god}"]},
                           **({"stat_delta": {"hits_max": 1}} if god == "nurgle" else {})),
                      ["group:chaos_mark"]) for god, text in CHAOS_MARKS.items()]
        marks.append(_opt("Mark of Chaos Undivided", "+25pts (the Warmaster's or Lord's "
                          "ship). Once per game, before a Leadership test or command check, "
                          "the whole fleet may use this ship's Leadership until the end of "
                          "the turn.", 25, {"add_special_rules": ["mark:undivided"]},
                          ["group:chaos_mark",
                           "requires_any:" + "|".join(commander_names("Chaos"))]))
    csm = [] if "csm_crew" in _built_in_csm(row) else [
        _opt(CSM_CREW, "+35pts. Space Marine boarding, hit-and-run and teleport rules (instead "
             "of the Chaos crew bonus); Leadership on the Astartes table, or +1 to a "
             "commander's fixed Ld (max 10).", 35,
             {"add_special_rules": ["csm_crew", "space_marine_crew", "teleport_assault"]}),
        _opt(CHAOS_TERMINATORS, "+25pts. Teleport attacks roll 3D6 and use the best two.", 25,
             {"add_special_rules": ["terminator_honour_guard"]}, [f"requires:{CSM_CREW}"])]
    # Stormbird gunships (07_chaos.md): any Chaos Space Marine vessel may
    # replace its attack craft with Stormbirds (multi-role fighter / bomber /
    # assault boat, 4+ resilient, 20cm), halving its launch capacity (rounding
    # up; each bay halved, as the owner ruled for Venerable Strike Cruiser
    # hangars); it may launch no other type, so no torpedo bombers
    storm = []
    if any(w.get("kind") == "launch_bays" for w in row.get("weapons", [])):
        need = [] if "csm_crew" in _built_in_csm(row) else [f"requires:{CSM_CREW}"]
        storm = [_opt(STORMBIRDS, "No cost given. Stormbird gunships (multi-role fighter / "
                      "bomber / assault boat, 4+ resilient, 20cm) replace its attack craft; "
                      "each launch bay's strength is halved (rounding up).", 0,
                      {"set_craft": {"stormbird": 20}, "halve_bays": True},
                      ["group:chaos_craft"] + need)]
    return marks + csm + storm + god_boon_options(row) + daemonship_options(row)


STORMBIRDS = "Stormbird gunships"
DAEMONSHIP = "Daemonship"
# 07_chaos.md: "Upgrade cost by size: Battleship +50, Grand Cruiser +30, Heavy
# Cruiser or Cruiser +25"; light cruisers can't be (the fleet lists)
_DAEMON_COST = {"Battleships": 50, "Grand Cruisers": 30, "Heavy Cruisers": 25, "Cruisers": 25}


def daemonship_options(row: dict) -> List[Dict]:
    """The daemonship upgrade (src/daemonships.py), in the lists that allow it
    (fleet_lists `list_options`); not a ship that always has a Chaos Space
    Marine crew (a daemonship can't have one)."""
    cost = _DAEMON_COST.get(row.get("roster_group") or "")
    if cost is None or "csm_crew" in _built_in_csm(row):
        return []
    return [_opt(DAEMONSHIP, f"+{cost}pts. Begins in the Warp and arrives by warp "
                 "translation; spectral (untouchable, -1 Ld to enemies within 15cm) until it "
                 "materialises; may return to the Warp to haunt. Never squadroned; no Chaos "
                 "Space Marine crew, Chaos Lord or Warmaster aboard. One per full 1000pts.",
                 cost, {"add_special_rules": ["daemonship"]})]

# God-fleet boons (07_chaos.md; offered only in that god's fleet list,
# "Boon of <god>:"). Built: Veil of Lust, Siren's Summon, Miasma of Pestilence
# (its gunnery part), Plague Arks. Not yet: Miasma's ordnance part, the
# Berzerker Tide, Warp Beasts, Strands of Fortune.
GOD_BOONS = [
    ("Slaanesh", "Veil of Lust", 20, None, "veil_of_lust",
     "enemies firing gunnery at it suffer an automatic right column shift"),
    ("Slaanesh", "Siren's Summon", 25, 2, "sirens_summon",
     "enemy vessels within 15cm cannot use special orders or take Leadership tests "
     "(a forced test fails)"),
    ("Nurgle", "Miasma of Pestilence", 10, None, "miasma",
     "enemies within 15cm gain no left column shift against it"),
    ("Nurgle", "Plague Arks", 5, 3, "plague_ark",
     "a ship that boards or is boarded by it suffers an automatic Plague (Fire) critical"),
    ("Tzeentch", "Warp Beasts", 25, 2, "warp_beasts",
     "once per game, D6 automatic damage on one enemy within 15cm, ignoring shields and "
     "defences (a Brace saves); src/chaos_boons.py"),
]


def god_boon_options(row: dict) -> List[Dict]:
    out = []
    for god, name, cost, most, rule, text in GOD_BOONS:
        restr = [f"requires:Mark of {god}"] + ([f"fleet_max:{most}"] if most else [])
        if most is None:
            restr.append("fleet_unique")
        out.append(_opt(f"Boon of {god}: {name}", f"+{cost}pts. {text}.", cost,
                        {"add_special_rules": [rule]}, restr))
    # Strands of Fortune (+25 on a commander): no Mark needed
    out.append(_opt("Boon of Tzeentch: Strands of Fortune", "+25pts (on a commander's ship). "
                    "Once, a failed re-roll for its own ship or squadron becomes a success.", 25,
                    {"add_special_rules": ["strands_of_fortune"]},
                    ["requires_any:" + "|".join(commander_names("Chaos")
                                                + ["Aspiring Champion (+1 Ld, max 9)"])]))
    return out


def _built_in_csm(row: dict) -> List[str]:
    """Dedicated battleships' crews and free Marks, from their notes."""
    import re
    notes = row.get("notes") or ""
    rules = []
    m = re.search(r"Free Mark of (\w+)", notes)
    if m:
        rules.append(f"mark:{m.group(1).lower()}")
    if "Always has a Chaos Space Marine crew" in notes or "CSM + Terminator crew" in notes:
        rules += ["csm_crew", "space_marine_crew", "teleport_assault"]
    if "CSM + Terminator crew" in notes:
        rules.append("terminator_honour_guard")
    return rules


def demiurg_war_host_options(row: dict) -> List[Dict]:
    """Demiurg War Host (Xenos p.101): no fleet commander, but up to two re-rolls
    for any Demiurg vessel in the fleet: one 25pts, two 75pts. Bought once, on
    any Demiurg commerce vessel (the re-rolls aren't lost with it)."""
    return [_opt(f"War Host re-roll{'s' if n > 1 else ''}: {n}",
                 f"{cost}pts (Demiurg War Host). {n} re-roll{'s' if n > 1 else ''} for any "
                 f"Demiurg vessel in the fleet.", cost, {"set": {"war_host_rerolls": n}},
                 ["group:war_host_rerolls"]) for n, cost in ((1, 25), (2, 75))]


# Mine launcher swaps (s.17; each fleet list's upgrades): "up to two cruisers
# [or battlecruisers / or heavy cruisers] in the fleet may replace all of their
# launch bays with mine launchers for +5 points per bay replaced". The roster
# groups each list's wording names; Tau: any cruiser that isn't a light
# cruiser ("up to two cruisers ... regardless of faction"). One mine launcher
# per launch bay (strength), in the same location.
MINE_SWAP_GROUPS = {
    "Imperial Navy": ("Cruisers", "Battlecruisers"),
    "Adeptus Mechanicus": ("Cruisers",),
    "Space Marines": ("Cruisers",),
    "Inquisition & Grey Knights": ("Cruisers",),
    "Chaos": ("Cruisers", "Heavy Cruisers"),
    # Eldar "Booklet Hybrid Options (from XR)" (update 58, Xenos pp.33-34):
    # up to two cruisers, +5 per bay; mines don't benefit from stealth
    "Eldar": ("Corsair Cruisers",),
}
# Light cruisers count as cruisers when their fleet list places them in its
# Cruisers category (update 58, sign-off answer 49): offered here, checked
# against the chosen list in fleet_lists.fleet_list_errors
LIGHT_CRUISER_GROUPS = {"Imperial Navy": "Light Cruisers", "Adeptus Mechanicus": "Light Cruisers"}
MINE_SWAP = "Mine launchers (replace all launch bays)"


def mine_launcher_options(row: dict) -> List[Dict]:
    bays = [w for w in row.get("weapons", []) if w.get("kind") == "launch_bays"]
    modular = "Modular Launch Bays" in (row.get("armament_raw") or "")
    if not bays and not modular:
        return []
    fac = row.get("faction")
    rules = row.get("faction_rules") or []
    group = row.get("roster_group") or ""
    name = row["name"]
    if "Demiurg" in group or "Bastion" in name:
        if "Bastion" not in name:
            return []
        # Bastion: mines become a third mode of its modular bays (launch
        # strength equal to its attack craft), keeping the bays
        cost = 5 * 2
        return [_opt(MINE_SWAP, f"+{cost}pts: mines as a third mode of the modular bays "
                     "(strength 2; one mode per turn).", cost,
                     {"add_weapons": [{"name": "Dorsal Mine Launchers",
                                       "weapon_type": "mine_launcher", "strength": 2,
                                       "range_cm": 0, "arcs": ["left", "front", "right"],
                                       "mine_speed": 10}]},
                     ["fleet_max:2"])]
    if fac == "Tau & Allies":
        # "Up to two cruisers": the Emissary light cruiser counts, as the Tau
        # list places it under Kor'or'vesh Cruisers (update 58 ruling)
        if _ship_type_of(row) != "cruiser":
            return []
    elif fac not in MINE_SWAP_GROUPS or (group not in MINE_SWAP_GROUPS[fac]
                                         and LIGHT_CRUISER_GROUPS.get(fac) != group):
        return []
    if fac == "Space Marines" and not rules:
        return []
    side_name = {"port": "Port", "stbd": "Starboard", "prow": "Prow", "dorsal": "Dorsal"}
    arcs_for = {"Port": ["left"], "Starboard": ["right"], "Prow": ["front"],
                "Dorsal": ["left", "front", "right"]}
    removed, added, total = [], [], 0
    for w in bays:
        loc = (w.get("location") or "").title()
        for bay in w["bays"]:
            try:
                n = int(bay["strength"])
            except (TypeError, ValueError):
                return []                 # random-strength bays (Orks): not offered
            side = side_name.get(bay.get("side") or "", "")
            removed.append(f"{side} Launch Bays".strip())
            where = side or loc or "Dorsal"
            added.append({"name": f"{where} Mine Launchers", "weapon_type": "mine_launcher",
                          "strength": n, "range_cm": 0, "arcs": arcs_for.get(where, ["front"]),
                          "mine_speed": 10})
            total += n
    cost = 5 * total
    extra = ["group:emissary_bays"] if name == "Emissary Light Cruiser" else []
    return [_opt(MINE_SWAP, f"+{cost}pts (5 per bay): {total} mine launcher"
                 f"{'s' if total > 1 else ''} instead of the launch bays; up to two ships "
                 "in the fleet.", cost,
                 {"remove_weapons": sorted(set(removed)), "add_weapons": added},
                 ["fleet_max:2"] + extra)]


def ork_profile_options(row: dict) -> List[Dict]:
    """Ork profile options built so far: the Kustom force field ("+Npts":
    one shield replaced by +D3 shields rolled each game turn, src/orks.py) and
    the Onslaught's free swap ("reduce gunz to FP2 to add a zzapp gun (30cm FP1
    F)"), soopa boostas (+5cm, +1D6cm on All Ahead Full), grabbin' klaws
    (src/orks.grabbin_klaws_hold). Magno-tracktor beams (src/orks.magno_stop). The kroozers' zzapp gunz swaps: ork_launcha_options."""
    notes = row.get("notes") or ""
    opts = []
    m = re.search(r"[Gg]rabbin' klaws \+(\d+)pts", notes)
    if m:
        cost = int(m.group(1))
        opts.append(_opt("Grabbin' klaws", f"+{cost}pts: after a boarding that fails to "
                         "destroy the defender, two 4+ on 2D6 lock the ships together "
                         "(as a drawn combat) until the end of the next turn.", cost,
                         {"add_special_rules": ["grabbin_klaws"]}))
    m = re.search(r"[Mm]agno-[Tt]racktor [Bb]eam \+(\d+)pts", notes)
    if m:
        cost = int(m.group(1))
        opts.append(_opt("Magno-tracktor beam", f"+{cost}pts: on moving into base contact "
                         "with an enemy vessel the ship may stop there and must board it.",
                         cost, {"add_special_rules": ["magno_tracktor"]}))
    m = re.search(r"[Ss]oopa boostas \+(\d+)pts", notes)
    if m:
        cost = int(m.group(1))
        opts.append(_opt("Soopa boostas", f"+{cost}pts: +5cm speed, and an extra +1D6cm on "
                         "All Ahead Full.", cost,
                         {"stat_delta": {"speed": 5}, "add_special_rules": ["soopa_boostas"]}))
    m = re.search(r"Kustom force field \+(\d+)pts", notes)
    if m:
        cost = int(m.group(1))
        opts.append(_opt("Kustom force field", f"+{cost}pts: one shield replaced by +D3 "
                         "shields, rolled each game turn.", cost,
                         {"stat_delta": {"shields_max": -1},
                          "add_special_rules": ["kustom_force_field"]}))
    if "reduce gunz to FP2 to add a zzapp gun (30cm FP1 F)" in notes:
        opts.append(_opt("Zzapp gun (gunz to FP2)", "Free: the gunz drop to FP2 and the ship "
                         "gains a zzapp gun (30cm FP1, front). The squadron must match.", 0,
                         {"modify_weapons": [{"match": {"name": "Gunz"},
                                              "set": {"strength": 2, "strength_dice": None}}],
                          "add_weapon": {"name": "Prow Zzapp Gunz", "weapon_type": "lance",
                                         "range_cm": 30, "strength": 1, "arcs": ["front"],
                                         "hits_on": 5, "zzapp": True}}))
    return opts


def tau_profile_options(row: dict) -> List[Dict]:
    """The Emissary's Bor'kan / Sa'cea Configurations (no extra cost): ion
    cannons (30cm S1, L/F and R/F) for the gravitic hooks, and / or a prow
    gravitic launcher (20-40cm S3, F) for the prow launch bays; a Deflector
    +10pts (6+ prow Armour, lost to a prow critical)."""
    if row["name"] != "Emissary Light Cruiser":
        return []
    ion = [{"name": "Port Ion Cannon", "weapon_type": "lance", "range_cm": 30, "strength": 1,
            "arcs": ["left", "front"]},
           {"name": "Starboard Ion Cannon", "weapon_type": "lance", "range_cm": 30,
            "strength": 1, "arcs": ["right", "front"]}]
    launcher = {"name": "Prow Gravitic Launcher", "weapon_type": "torpedo", "range_cm": 40,
                "strength": 3, "arcs": ["front"], "torpedo_type": "guided",
                "torpedo_speed": 40, "torpedo_speed_min": 20}
    return [
        _opt("Configuration: ion cannons for the gravitic hooks", "Free (Bor'kan / Sa'cea): "
             "port and starboard ion cannons 30cm S1 (L/F, R/F); no Wardens towed.", 0,
             {"add_weapons": ion, "remove_special_rules": ["hooks:warden:2"]}),
        _opt("Configuration: prow gravitic launcher for the launch bays", "Free (Bor'kan / "
             "Sa'cea): prow gravitic launcher 20-40cm S3 (F) instead of the launch bays.", 0,
             {"remove_weapons": ["Launch Bays"], "add_weapon": launcher},
             ["group:emissary_bays"]),
        _opt("Deflector", "+10pts: 6+ prow Armour against all attacks to that facing; "
             "disabled by a prow critical (restored when repaired).", 10,
             {"set": {"armor_prow": "6+"}, "add_special_rules": ["deflector"]}),
    ]


def torpedo_bomber_options(row: dict) -> List[Dict]:
    """Torpedo bomber purchases (s.21): "Attack craft: TB 20cm +Npts" (Navy,
    Mechanicus, Chaos profiles) lets the launch bays also carry torpedo
    bombers; Tau "Mantas to / replace Mantas with Tiger Shark drone carriers
    +Npts" swaps the Mantas for Tiger Sharks (torpedo bombers firing Tau missile
    salvos, 4+ resilient, 20cm; owner ruling). Not yet: Chaos "not if Stormbird
    gunships taken" (Stormbirds aren't built), the Explorer's cheaper price with
    the Bor'kan Configuration (not built)."""
    notes = row.get("notes") or ""
    opts = []
    m = re.search(r"TB 20cm \+(\d+)pts", notes)
    if m:
        cost = int(m.group(1))
        opts.append(_opt("Attack craft: torpedo bombers", f"+{cost}pts. Its launch bays may "
                         "also launch torpedo bombers (20cm), which fire a strength-2 salvo "
                         "per squadron instead of attacking.", cost,
                         {"add_craft": {"torpedo_bomber": 20}},
                         # Chaos: "not if Stormbird gunships taken"
                         ["group:chaos_craft"] if "Stormbird" in notes else []))
    m = re.search(r"(?:Mantas to|replace Mantas with|replace Manta bombers with) Tiger Shark "
                  r"drone carriers \+(\d+)pts", notes)
    if m:
        cost = int(m.group(1))
        opts.append(_opt("Tiger Shark drone carriers", f"+{cost}pts. Tiger Sharks (torpedo "
                         "bombers firing Tau missile salvos, 4+ resilient, 20cm) instead of "
                         "the Mantas.", cost, {"swap_craft": {"manta": ["tiger_shark", 20]}}))
    return opts


def options_for(row: dict) -> List[Dict]:
    """Every option for one booklet ship (_options_for) plus the mine launcher
    swap its fleet lists allow and torpedo bomber purchases."""
    return (_options_for(row) + mine_launcher_options(row) + torpedo_bomber_options(row)
            + tau_profile_options(row) + ork_profile_options(row)
            + pirate_captain_options(row) + warsphere_options(row) + _man_o_war(row)
            + _star_fort(row) + _inquisition(row) + veteran_bond_captain_options(row)
            + named_flagship_options(row) + _radical(row) + refit_purchases(row)
            + _warrants(row))


def _warrants(row: dict) -> List[Dict]:
    from .fortune import warrant_options, exemption_options
    return warrant_options(row.get("faction") or "") + exemption_options(row)


def refit_purchases(row: dict) -> List[Dict]:
    """Where the booklet lets a ship buy Appendix 2 refits (05_rogue-traders.md):
    a Man O' War's Special Refits ("up to two total from the Imperial and/or
    Xenos Refits tables"), a Carrack's "one refit only: an Imperial or Xenos
    refit", a Xenos Cutter squadron's "one Xenos Refit costing 10pts or less
    (applied to all)". Their Fortune: src/fortune.py. The radical Ordo Xenos's Xenos
    refit: inquisition.radical_options."""
    from .refits import purchase_options
    name = row.get("name") or ""
    if name == "Rogue Trader Man O' War (base Brig)":
        return purchase_options(row, limit=3)    # two, or three by Warrant (src/fortune.py)
    if name == "Rogue Trader Carrack":
        return purchase_options(row, limit=1)
    if name == "Xenos Cutter":
        return purchase_options(row, which=("Xenos",), max_cost=10, limit=1)
    if name == "Strike Cruiser":
        # the Wolf-Pack's pirate strike cruiser "may instead buy one upgrade
        # each from the Imperial and/or Xenos Refits tables" (list-gated)
        return (purchase_options(row, which=("Imperial",), prefix="Pirate ", limit=2,
                                 extra=["max_group:pirate_imperial:1"])
                + purchase_options(row, which=("Xenos",), prefix="Pirate ", limit=2,
                                   extra=["max_group:pirate_xenos:1"]))
    return []


def _radical(row: dict) -> List[Dict]:
    from .inquisition import radical_options
    return radical_options(row)


DOMINUS_ASTRA, SEARLE = "The Dominus Astra", "The Se'arle O'Mesme"


def named_flagship_options(row: dict) -> List[Dict]:
    """The named commanders' own flagships, each an existing class: "(0-1) The
    Dominus Astra 365, a standard Emperor class battleship in all respects"
    (Rath, 01_imperial-navy.md); "(0-1) The Se'arle O'Mesme 400, a unique
    Custodian class battleship equipped with Tiger Shark drone carriers in
    addition to its usual attack craft" (Kor'O'Mesme, 12_tau-allies.md). Their
    commanders must ride them (fleet_lists.named_commander_errors)."""
    name = row.get("name") or ""
    if name == "Emperor Battleship" and row.get("faction") == "Imperial Navy":
        return [_opt(DOMINUS_ASTRA, "0pts (365, as an Emperor). Rath's flagship (a fleet led "
                     "by Lord Admiral Rath).", 0, {"add_special_rules": ["dominus_astra"]},
                     ["fleet_max:1"])]
    if name == "Custodian Battleship":
        return [_opt(SEARLE, "+70pts (400). Kor'O'Mesme's flagship: Tiger Shark drone "
                     "carriers as well as its Mantas.", 70,
                     {"add_craft": {"tiger_shark": 20},
                      "add_special_rules": ["searle_omesme"]},
                     ["fleet_max:1"])]
    return []


VET_BOND_CAPTAIN = "Veteran Bond-Captain (Ld 8)"


def veteran_bond_captain_options(row: dict) -> List[Dict]:
    """Rogue Trader Expedition Fleet (05_rogue-traders.md): "Veteran
    Bond-Captains. Up to one per two Men O' War; Ld8 50, one free re-roll for
    its own ship or squadron" (fleet_lists `list_options`; the limit:
    `fleet_lists`). Offered on Men O' War and Rogue Trader convoy ships.
    Reading: the re-roll serves its own ship or squadron only (an escort
    squadron with a convoy ship elsewhere in the fleet isn't offered it)."""
    if row.get("faction") != "Rogue Traders" or row.get("roster_group") not in (
            "Man O' War", "Convoy Ships"):
        return []
    return [_opt(VET_BOND_CAPTAIN, "Secondary commander, 50pts (one per two Men O' War): Ld 8, "
                 "one free re-roll for this ship or its squadron.", 50,
                 {"set": {"leadership": 8, "leadership_table": "", "own_rerolls": 1},
                  "add_special_rules": ["secondary_commander"]},
                 ["group:fleet_commander"])]


def _inquisition(row: dict) -> List[Dict]:
    from .inquisition import options
    return options(row)


def _star_fort(row: dict) -> List[Dict]:
    """Ramilies / Fortress-Monastery: "before the game the owner chooses
    whether it rotates" (45 degrees each movement phase, always the same way)."""
    from .star_forts import UNITS, ROTATE_CW, ROTATE_ACW
    if row.get("name") not in UNITS:
        return []
    free = 1 if "Ramilies" in row.get("name", "") else 0
    return [_opt(name, "Free. The station pivots exactly 45 degrees at the start of each of its "
                 "movement phases, always this way; allied ships may not dock.", 0,
                 {"add_special_rules": [name]}, ["group:sf_rotation"])
            for name in (ROTATE_CW, ROTATE_ACW)] + [
        # "May buy up to three more re-rolls at +25pts each, usable only by the
        # fort itself unless a fleet commander is aboard" (star_forts.expand)
        _opt(f"Station: {n} re-roll{'s' if n > 1 else ''}", f"+{25 * n}pts. Re-rolls for the "
             f"station only (its fleet commander's, the fleet's, if he is aboard).", 25 * n,
             {"set": {"own_rerolls": free + n}}, ["group:sf_rerolls"]) for n in (1, 2, 3)]


def _man_o_war(row: dict) -> List[Dict]:
    from .man_o_war import options
    return options(row)


def warsphere_options(row: dict) -> List[Dict]:
    """The Kroot Warsphere's scalable profile (its notes): "buy starting hits up
    to 16 at +10pts per hit (each added hit gives +1 battery firepower) or sell
    down to 6 at -10pts per hit (each hit lost gives -1 battery firepower); at
    10+ hits it may also add +1 Shield +15pts, +1 Turret +5pts, and/or extend
    battery range to 45cm +25pts (each once)". The hits as one choice of a
    group (6-9 also in group warsphere_small, which the 10+ extras exclude)."""
    if row.get("name") != "Kroot Warsphere":
        return []
    opts = []
    for n in list(range(6, 10)) + list(range(11, 17)):
        d = n - 10
        opts.append(_opt(f"Warsphere: {n} hits", f"{'+' if d > 0 else ''}{10 * d}pts: {n} "
                         f"starting hits, battery FP{12 + d}.", 10 * d,
                         {"stat_delta": {"hits_max": d},
                          "modify_weapons": [{"match": {"name": "Macrobatteries"},
                                              "add": {"strength": d}}]},
                         ["group:warsphere_hits"] + (["group:warsphere_small"] if n < 10 else [])))
    big = "excludes_group:warsphere_small"
    opts += [
        _opt("Warsphere: +1 Shield", "+15pts (10+ hits).", 15,
             {"stat_delta": {"shields_max": 1}}, [big]),
        _opt("Warsphere: +1 Turret", "+5pts (10+ hits).", 5,
             {"stat_delta": {"turrets": 1}}, [big]),
        _opt("Warsphere: battery range 45cm", "+25pts (10+ hits).", 25,
             {"modify_weapons": [{"match": {"name": "Macrobatteries"},
                                  "set": {"range_cm": 45}}]}, [big]),
    ]
    return opts


def _options_for(row: dict) -> List[Dict]:
    """Options for one booklet ship: Space Marine and Inquisition options,
    torpedo types and refits, and each faction's fleet commander."""
    rules = row.get("faction_rules") or []
    if row.get("roster_group") == "Venerable Strike Cruisers":
        # its own design options, plus the Master of the Fleet and honour guards
        return venerable_strike_cruiser_options(row) + [
            o for o in space_marine_options(row) if not o["name"].startswith("Torpedoes")]
    if "Space Marines" in rules:
        return space_marine_options(row)
    if row.get("faction") == "Dark Eldar":
        return dark_eldar_options(row)
    if row.get("faction") == "Eldar":
        return eldar_options(row)
    if row.get("faction") == "Tyranids":
        from .booklet_ships import _ship_type
        from .tyranids import options as tyranid_options
        return tyranid_options(row, _ship_type(row) or "cruiser")
    opts: List[Dict] = []
    if "Imperial Navy" in rules or "Chaos" in rules:
        opts = torpedo_type_options(row)
    if "Chaos" in rules:
        opts += chaos_options(row)
    if "Imperial Navy" in rules:
        opts += navy_refit_options(row)
    elif "Adeptus Mechanicus" in rules or "Orks" in rules:
        opts = refitted_torpedo_options(row)
        if "Adeptus Mechanicus" in rules:
            opts += mechanicus_refit_options(row)
            opts += mechanicus_gift_options(row)       # Tech-Priest Enginseers
    elif "Inquisition & Grey Knights" in rules or "Grey Knights" in rules:
        return inquisition_options(row)
    if "demiurg" in (row.get("roster_group") or "").lower() and \
            _ship_type_of(row) in ("cruiser", "battleship"):
        opts += demiurg_war_host_options(row)
    return opts + fleet_commander_options(row)


def _ship_type_of(row: dict) -> str:
    from .booklet_ships import _ship_type
    return _ship_type(row)


# ── Dark Eldar (Xenos p.4-13) ───────────────────────────────────────────────
DE_CRAFT = ["raptor", "razorwing", "slavebringer"]
DE_CRAFT_SPEEDS = {"raptor": 30, "razorwing": 20, "slavebringer": 30, "voidraven": 20}


def _de_bay(strength: int, voidravens: bool = False) -> Dict:
    craft = DE_CRAFT + (["voidraven"] if voidravens else [])
    return {"name": "Keel Launch Bays", "weapon_type": "launch_bay", "range_cm": 30,
            "strength": strength, "arcs": [], "craft_types": craft,
            "craft_speeds": {c: DE_CRAFT_SPEEDS[c] for c in craft}, "craft_speed": 30}


def _de_torps(where: str, strength: int) -> Dict:
    # plasma (standard torpedoes that re-roll misses, the dark_eldar rule),
    # leech (a bought-type kind, torpedo_type:leech) and boarding torpedoes
    return {"name": f"{where} Torps", "weapon_type": "torpedo", "range_cm": 30,
            "strength": strength, "arcs": ["front"], "torpedo_type": "standard",
            "torpedo_speed": 30, "boarding_torpedoes": True, "plasma_torpedoes": True}


def _de_lance(fp: int) -> Dict:
    return {"name": "Prow Phantom Lance", "weapon_type": "lance", "range_cm": 30,
            "strength": fp, "arcs": ["front"], "de_phantom": True}


def _de_impaler(modules: int) -> Dict:
    # Launched like attack craft (craft "impaler"); not yet a separate launch
    # capacity from the fleet's launch bays
    return {"name": "Prow Impaler Bay", "weapon_type": "launch_bay", "range_cm": 30,
            "strength": modules, "arcs": ["front"], "craft_types": ["impaler"],
            "craft_speeds": {"impaler": 30}, "craft_speed": 30, "impaler_bay": True}


def _de_battery(fp: int) -> Dict:
    return {"name": "Weapons Battery (variant)", "weapon_type": "battery", "range_cm": 30,
            "strength": fp, "arcs": ["front"], "de_battery": True}


# Kabal Variants (Xenos p.7-10): (variant name, cost, effect) per class; exactly one
_KABAL = {
    "Mortalis Class Grand Cruiser": [
        ("Obsidian Rose (prow phantom lance FP3)", 0, {"add_weapon": _de_lance(3)}),
        ("Iron Thorn (keel launch bays, 6)", 20, {"add_weapon": _de_bay(6)}),
        ("Iron Thorn (keel launch bays, 6, with Voidravens)", 80,
         {"add_weapon": _de_bay(6, True)}),
        ("Iron Thorn (keel mine launcher, S6)", 80,
         {"add_weapon": {"name": "Keel Mine Launcher", "weapon_type": "mine_launcher",
                         "strength": 6, "range_cm": 0, "arcs": ["left", "front", "right"],
                         "mine_speed": 10}}),
        ("Dying Sun (prow impaler bay, 3 modules)", 0, {"add_weapon": _de_impaler(3)}),
        ("Falling Moon (keel torpedo salvo S6)", 0, {"add_weapon": _de_torps("Keel", 6)}),
    ],
    "Torture Class Cruiser": [
        ("Flayed Skull (prow phantom lance FP2)", 0, {"add_weapon": _de_lance(2)}),
        ("Fiend Ascendant (keel launch bays, 4)", 20, {"add_weapon": _de_bay(4)}),
        ("Fiend Ascendant (keel launch bays, 4, with Voidravens)", 60,
         {"add_weapon": _de_bay(4, True)}),
        ("Fiend Ascendant (keel mine launcher, S4)", 60,
         {"add_weapon": {"name": "Keel Mine Launcher", "weapon_type": "mine_launcher",
                         "strength": 4, "range_cm": 0, "arcs": ["left", "front", "right"],
                         "mine_speed": 10}}),
        ("Bleaksoul (prow impaler bay, 2 modules)", 0, {"add_weapon": _de_impaler(2)}),
        ("Bloodied Claw (keel torpedo salvo S4)", 0, {"add_weapon": _de_torps("Keel", 4)}),
    ],
    "Succubus Class Light Cruiser": [
        ("Dark Mirror (prow phantom lance FP2)", 0, {"add_weapon": _de_lance(2)}),
        ("Burning Scale (keel launch bays, 2)", 10, {"add_weapon": _de_bay(2)}),
        ("Burning Scale (keel launch bays, 2, with Voidravens)", 30,
         {"add_weapon": _de_bay(2, True)}),
        ("Burning Scale (keel mine launcher, S2)", 30,
         {"add_weapon": {"name": "Keel Mine Launcher", "weapon_type": "mine_launcher",
                         "strength": 2, "range_cm": 0, "arcs": ["left", "front", "right"],
                         "mine_speed": 10}}),
        ("Baleful Gaze (prow impaler bay, 2 modules)", 10, {"add_weapon": _de_impaler(2)}),
        ("Bladed Lotus (keel torpedo salvo S4)", 10, {"add_weapon": _de_torps("Keel", 4)}),
    ],
    "Corsair Class Frigate": [
        ("Phantom lance FP1", 0, {"add_weapon": _de_lance(1)}),
        ("Impaler bay, 1 module", 0, {"add_weapon": _de_impaler(1)}),
        ("Torpedo salvo S2", 0, {"add_weapon": _de_torps("Prow", 2)}),
        ("Weapons battery FP3", 0, {"add_weapon": _de_battery(3)}),
    ],
    "Subjugation Class Raider": [
        ("Weapons battery FP3", 0, {"add_weapon": _de_battery(3)}),
        ("Torpedo salvo S2", 0, {"add_weapon": _de_torps("Prow", 2)}),
    ],
}
DE_CREW = [("Wych Cult", 15, "Doubles its troop rating; counts enemy capital ships as "
            "crippled for Pain Frenzy and boarding modifiers.", ["wych_cult", "doubles_troops"]),
           ("Incubi", 20, "Its raids roll 2D6 and choose (both vs a crippled ship); enemy "
            "raids on it -1.", ["incubi"]),
           ("Haemonculi Coven", 25, "Boarding / Impaler crits are Fire results; +1 hit.",
            ["haemonculi"])]
DE_ARCHON_REROLLS = [(1, 25), (2, 50), (3, 100)]


def dark_eldar_options(row: dict) -> List[Dict]:
    """Kabal Variants (exactly one each), the Dread Archon (+2 Ld, re-rolls
    bought one 25 / two 50 / three 100), up to three Dracons (+1 Ld), and one
    of Wych Cult / Incubi / Haemonculi Coven per capital ship (Raiders list,
    Xenos p.13)."""
    from .booklet_ships import _ship_type
    name = row["name"]
    opts: List[Dict] = []
    for vname, cost, effect in _KABAL.get(name, []):
        eff = dict(effect)
        w = eff.get("add_weapon", {})
        if w.get("plasma_torpedoes"):
            eff = {**eff, "add_special_rules": ["torpedo_type:leech"]}
        opts.append(_opt(f"Kabal Variant: {vname}",
                         (f"+{cost}pts." if cost else "Free.") + " One Kabal Variant required.",
                         cost, eff, ["group:kabal_variant", "required_group:kabal_variant"]))
    capital = _ship_type(row) in ("cruiser", "battleship")
    # the Tormentor: "a fleet's commander may lead the battle aboard the
    # Tormentor ... allowing it to use his or her leadership instead" (Xenos
    # p.11; reading: the Archon's +2 on the station's nominal 8, max 10)
    if capital or name == "Tormentor Class Spire":
        opts.append({"name": "Dread Archon (+2 Ld)",
                     "description": "Fleet commander, 50pts: +2 Ld (max 10); no free re-roll.",
                     "points_cost": 50,
                     "effect": {"add_special_rules": ["ld_bonus:2:10", "fleet_commander"],
                                "rerolls": 0, "flagship": True},
                     "restrictions": ["fleet_unique", "group:fleet_commander"]})
        opts += [{"name": f"Dread Archon: {k} re-roll{'s' if k > 1 else ''}",
                  "description": f"{cost}pts.", "points_cost": cost, "effect": {"rerolls": k},
                  "restrictions": ["group:commander_rerolls", "requires:Dread Archon (+2 Ld)"]}
                 for k, cost in DE_ARCHON_REROLLS]
    if capital:
        opts += [_opt(n, f"+{c}pts. {d}", c,
                      {"add_special_rules": rules,
                       **({"stat_delta": {"hits_max": 1}} if n == "Haemonculi Coven" else {})},
                      ["group:de_crew"]) for n, c, d, rules in DE_CREW]
    if name not in ("Dark Eldar Transport", "Tormentor Class Spire"):
        opts.append({"name": "Dracon (+1 Ld)",
                     "description": "Secondary commander, 25pts (up to three): +1 Ld (max 10).",
                     "points_cost": 25,
                     "effect": {"add_special_rules": ["ld_bonus:1:10", "secondary_commander"]},
                     "restrictions": ["group:fleet_commander", "fleet_max:3"]})
    return opts


def ship_option_errors(entry, chosen: List[str]) -> List[str]:
    """Problems with one ship's chosen options: two from one group, or an
    option without the one it requires."""
    by_name = {u.name: u for u in entry.upgrades_available}
    errors, groups, capped = [], {}, {}
    for name in chosen:
        u = by_name.get(name)
        if u is None:
            continue
        for r in u.restrictions:
            if r.startswith("max_group:"):
                # at most N options of a kind on the ship (refits bought)
                _t, key, most = r.split(":")
                capped.setdefault(key, [int(most), []])[1].append(name)
            if r.startswith("group:"):
                groups.setdefault(r[6:], []).append(name)
            elif r.startswith("requires:") and r[9:] not in chosen:
                errors.append(f"{name} needs {r[9:]}.")
            elif r.startswith("excludes_group:"):
                g = "group:" + r[len("excludes_group:"):]
                clash = [n for n in chosen if n in by_name and g in by_name[n].restrictions]
                if clash:
                    errors.append(f"{name} can't be taken with {', '.join(clash)}.")
            elif r.startswith("requires_any:"):
                need = r[len("requires_any:"):].split("|")
                if not any(n in chosen for n in need):
                    errors.append(f"{name} needs one of: {', '.join(need)}.")
    for names in groups.values():
        if len(names) > 1:
            errors.append(f"Choose only one of: {', '.join(names)}.")
    for key, (most, names) in capped.items():
        if len(names) > most:
            errors.append(f"At most {most} {key.replace('_', ' ')} on one ship "
                          f"({len(names)} chosen).")
    # Groups one option of which must be taken (Dark Eldar Kabal Variants)
    required = {r[len("required_group:"):] for u in entry.upgrades_available
                for r in u.restrictions if r.startswith("required_group:")}
    for g in sorted(required):
        if g not in groups:
            errors.append(f"Choose one {g.replace('_', ' ').title()}.")
    errors += kustom_count_errors(chosen)
    from .man_o_war import errors as _mow_errors
    errors += _mow_errors(entry, chosen)
    if entry.faction == "tyranids":
        from .tyranids import config_errors
        errors += config_errors(entry, chosen)
    return errors


def fleet_option_errors(rows: List[tuple], total_points: int = 0) -> List[str]:
    """Fleet-wide option limits. rows: (ShipClassEntry, chosen option names).
    One Master of the Fleet (required at 750+ pts in a Space Marine fleet), and
    Strike Cruiser Variants on at most half the fleet's strike cruisers (round
    down)."""
    errors = []
    restr = [(e, n, r) for e, chosen in rows for n in chosen
             for u in e.upgrades_available if u.name == n for r in u.restrictions]
    unique = {}
    for e, n, r in restr:
        if r == "fleet_unique":
            unique[n] = unique.get(n, 0) + 1
    for n, c in unique.items():
        if c > 1:
            errors.append(f"Only one ship may take {n} ({c} chosen).")
    capped: Dict[str, List[int]] = {}
    for e, n, r in restr:
        if r.startswith("fleet_max:"):
            capped.setdefault(n, [int(r.split(":")[1]), 0])[1] += 1
        elif r.startswith("fleet_max_group:"):
            # several options sharing one fleet-wide limit (Elite Daemonhunters)
            _tag, key, most = r.split(":")
            capped.setdefault(key.replace("_", " "), [int(most), 0])[1] += 1
    for n, (most, c) in capped.items():
        if c > most:
            errors.append(f"At most {most} ships may take {n} ({c} chosen).")
    strike = [chosen for e, chosen in rows if e.ship_class == "Strike Cruiser"]
    with_variant = sum(1 for chosen in strike if any(n.startswith("Variant:") for n in chosen))
    if with_variant > len(strike) // 2:
        errors.append(f"Strike Cruiser Variants: at most {len(strike) // 2} of the fleet's "
                      f"{len(strike)} strike cruisers (half, round down); {with_variant} chosen.")
    # Master of the Fleet: on a battle barge if the fleet has one (the Chapter
    # flagship, a Venerable Battle Barge or the Ultima, if present)
    # (owner ruling: a standard Space Marine Battle Barge is the Chapter flagship
    # only when bought in the 0-1 Chapter Flagship slot; if every barge is a
    # Command Ship there is no flagship and he may ride any battle barge)
    barge_rows = [i for i, (e, _) in enumerate(rows) if "Battle Barge" in e.ship_class]
    flag_rows = [i for i in barge_rows if is_chapter_flagship(*rows[i])]
    for i, (e, chosen) in enumerate(rows):
        if "Master of the Fleet (Ld 10)" not in chosen:
            continue
        if flag_rows and i not in flag_rows:
            errors.append(f"The Master of the Fleet must ride the Chapter flagship "
                          f"({rows[flag_rows[0]][0].ship_class}), not the {e.ship_class}.")
        elif barge_rows and i not in barge_rows:
            errors.append(f"The Master of the Fleet must ride a battle barge, not the "
                          f"{e.ship_class}.")
    sm = [e for e, _ in rows if "space_marine_crew" in e.special_rules]
    if sm and len(sm) == len(rows) and total_points >= 750 and not unique.get(
            "Master of the Fleet (Ld 10)"):
        errors.append("A Space Marine fleet of 750+ pts needs a Master of the Fleet "
                      "(option on a battle barge).")
    return errors


def tactical_flexibility_refund(fleet_upgrades: List[List[str]], entries) -> int:
    """Points to add back when the fleet takes a Chapter tactic: its Strike
    Cruiser Variant refits lose the Tactical Flexibility discount.
    fleet_upgrades: each ship's chosen options; entries: the matching
    ShipClassEntry objects."""
    if not any(n.startswith("Chapter tactic:") for ups in fleet_upgrades for n in ups):
        return 0
    extra = 0
    for ups, entry in zip(fleet_upgrades, entries):
        for u in entry.upgrades_available:
            if u.name in ups:
                for r in u.restrictions:
                    if r.startswith("base_cost:"):
                        extra += int(r[10:]) - u.points_cost
    return extra
