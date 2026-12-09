"""Scenario fleets (To do 36, owner 2026-12-02): defence stations, minefields
and transports are taken by scenario, not by fleet list, so a fleet can be
built for one scenario and checked against any other.

Scenario units (`unit_kind`): the Support Assets (06_support-assets.md: "Scenarios
say when they may or must be used") and each faction's own defences (roster
groups "Defences", "Planetary Defences", "Orbital Defences", the Haven Spire)
and transports, unless the fleet's list offers the class: a list's own ships
(the Rogue Trader convoy ships, space hulks, hive ships) are ordinary ships.
Kinds: "minefield", "defence" (stations, platforms, ground facilities, system
ships, fortresses) and "transport".

What each scenario allows (`SCENARIO_UNITS`, from 14_scenarios.md and the
Support Assets rules) and `fleet_errors(data, mode, side, agreed)`: the points
(the side's limit, scenario_forces; planetary defences from the scenario's
extra points first, then from the fleet's limit where allowed), the scenario
units allowed, the fleet list's own rules for the rest of the fleet, Cruiser
Clash's cruisers and the scenario's force rules (scenarios.force_errors).

Owner rulings (2026-12-02, docs/TODO.md 36): dice-based extra points (D6x10
per 500pts) are rolled and spent at deployment, not in the fleet
(src/defence_purchase.py); "a third of the points limit on planetary
defences in any scenario with a planet (present)" means the scenarios that
always place a planet (Macharia's End is the one that lists no defences of
its own)."""
from functools import lru_cache
from typing import Dict, List, Optional, Tuple

from .scenario_forces import limit_for, side_limits

MINEFIELDS = {"Minefield", "Orbital Mine", "Spore Field", "Orbital Defence Spores",
              "Deathseed Minefield", "Deathseed Mine"}
PLATFORMS = {"Orbital Weapons Platform", "Orbital Defence Laser Platform",
             "Orbital Torpedo Launcher"}
LOW_ORBIT_GROUP = "Low Orbit Defences (Ground Facilities)"
# the Rulebook's (p.75) "Orbital Stations", barred to Tau (booklet update 63, C5)
TAU_BARRED = {"Space Station", "Orbital Dock"} | PLATFORMS
_DEFENCE_GROUPS = {"Defences", "Planetary Defences", "Orbital Defences"}


@lru_cache(maxsize=1)
def _groups() -> Dict[str, Tuple[str, str]]:
    """ship class -> (booklet faction, roster group)."""
    from .booklet_ships import load_rows
    return {r["name"]: (r["faction"], r.get("roster_group") or "") for r in load_rows()}


@lru_cache(maxsize=None)
def _list_classes(list_key: str) -> frozenset:
    from .fleet_model import list_catalog
    try:
        return frozenset(e.ship_class for e, *_ in list_catalog(list_key) if e is not None)
    except KeyError:
        return frozenset()


@lru_cache(maxsize=None)
def _faction_list_classes(faction: str) -> frozenset:
    """Every class some fleet list of `faction` offers (a fleet built without
    a list keeps its faction's list ships ordinary)."""
    from .fleet_lists import ALL_LISTS
    out = set()
    for fl in ALL_LISTS:
        if fl.get("faction") == faction:
            out |= _list_classes(fl["key"])
    return frozenset(out)


def kind_of_class(ship_class: str, special_rules=()) -> Optional[str]:
    """"minefield" / "defence" / "transport" for a class that is a scenario
    unit wherever no fleet list offers it, else None."""
    faction, group = _groups().get(ship_class, ("", ""))
    if ship_class in MINEFIELDS:
        return "minefield"
    if faction == "Support Assets":
        return "transport" if group == "Convoy Ships" else "defence"
    if group in _DEFENCE_GROUPS or ship_class == "Haven Class Spire":
        return "defence"
    if group == "Convoy Ships" or any(str(r).startswith("transport:") for r in special_rules) \
            or ship_class.endswith(" Transport"):
        return "transport"
    return None


def unit_kind(ship_class: str, special_rules=(), list_key: str = "",
              faction: str = "") -> Optional[str]:
    """The scenario-unit kind of a ship in a fleet built from `list_key` (or
    without a list, of `faction`), or None for an ordinary ship."""
    kind = kind_of_class(ship_class, special_rules)
    if kind is None:
        return None
    offered = _list_classes(list_key) if list_key else _faction_list_classes(faction)
    return None if ship_class in offered else kind


def fleet_units(data: dict) -> List[Tuple[dict, str]]:
    """[(ship, kind)] for the scenario units in a saved fleet's contents."""
    lk, fac = data.get("fleet_list") or "", data.get("faction") or ""
    out = []
    for s in data.get("ships", []):
        sl = s.get("fleet_list") or lk            # the list (or reserve list) it came from
        if sl.startswith("reserve:"):
            sl = sl.split(":", 1)[1]
        k = unit_kind(s.get("ship_class", ""), s.get("special_rules") or (), sl, fac)
        if k:
            out.append((s, k))
    return out


def has_scenario_units(data: dict) -> bool:
    return bool(fleet_units(data))


# ── what each scenario allows ─────────────────────────────────────────────────
# per side: "kinds" the scenario units allowed; "only" a set of classes (the
# only ones allowed), "max" {class: count}; "extra"(agreed, fleet points) the
# extra points for planetary defences; "third" up to a third of the side's
# limit may go on planetary defences (a scenario that always has a planet);
# "no_low_orbit" ground facilities barred.

ROLLED = "rolled"   # "extra": D6 x 10 per 500pts (or part), rolled and spent at deployment (C3)


_PLANET = {"kinds": {"defence", "minefield"}, "third": True}

SCENARIO_UNITS: Dict[str, Dict[str, dict]] = {
    "parols_bait": {"defender": {"kinds": {"minefield"}, "only": {"Orbital Mine"},
                                 "max": {"Orbital Mine": 6}}},
    "navigate_storm": {"defender": {"kinds": {"transport"}}},
    "convoy_narrative": {"defender": {"kinds": {"transport"}}},
    "gauntlet": {"defender": {"kinds": {"transport"}}},
    "gauntlet_running": {"defender": {"kinds": {"transport"}}},
    "convoy_matched": {"defender": {"kinds": {"transport"}}},
    "destroy_docks": {"defender": dict(_PLANET)},
    "exterminatus": {"defender": dict(_PLANET, extra=ROLLED),
                     "attacker": {"kinds": {"defence"},
                                  "only": {"Activated Blackstone Fortress"},
                                  "max": {"Activated Blackstone Fortress": 1}}},
    "surprise_attack": {"defender": dict(_PLANET, extra=ROLLED)},
    "planetary_assault": {"defender": dict(_PLANET, extra=ROLLED),
                          "attacker": {"kinds": {"transport"}}},
    "craftworld_assault": {"attacker": {"kinds": {"transport"}}},
    "pelucidar": {"defender": {"kinds": {"minefield"}, "only": {"Minefield"},
                               "max": {"Minefield": 4}}},
    "macharia": {"defender": dict(_PLANET)},
    "line_breaker": {"defender": {"kinds": {"defence"}, "only": set(PLATFORMS)}},
    "space_assault": {"defender": {"kinds": {"defence"}, "only": {"Space Station"} | PLATFORMS,
                                   "max": {"Space Station": 1}}},
    "planet_strike": {"defender": dict(_PLANET, extra=lambda a, f: a // 5, no_low_orbit=True),
                      "attacker": {"kinds": {"transport"}}},
}


def allowed(mode: str, side: str) -> dict:
    return SCENARIO_UNITS.get(mode, {}).get(side, {})


def rules_text(mode: str, agreed: int = 1000) -> str:
    """The scenario's fleet rules for the fleet builder's scenario view."""
    from .scenario_forces import describe
    from .scenarios import SCENARIOS
    name = SCENARIOS.get(mode, {}).get("name", mode)
    lines = [name, describe(mode, agreed)]
    for side in ("attacker", "defender"):
        a = allowed(mode, side)
        if not a:
            lines.append(f"{side.capitalize()}: no minefields, defence stations or transports.")
            continue
        what = ", ".join(sorted(a.get("only") or a["kinds"]))
        bits = [f"{side.capitalize()} may take: {what}"]
        if a.get("max"):
            bits.append("at most " + ", ".join(f"{n} {c}" for c, n in a["max"].items()))
        if a.get("extra") == ROLLED:
            bits.append("plus D6x10pts per 500pts of its fleet (or part) on planetary "
                        "defences, rolled and bought at deployment (not in the fleet)")
        elif a.get("extra"):
            bits.append(f"plus up to {a['extra'](agreed, agreed)}pts extra on planetary "
                        f"defences (at {agreed}pts)")
        if a.get("third"):
            bits.append("up to a third of its limit on planetary defences")
        if a.get("no_low_orbit"):
            bits.append("no ground facilities")
        lines.append("; ".join(bits) + ".")
    return "\n".join(lines)


def _points(s: dict) -> int:
    return int(s.get("points_value") or 0)


def fleet_errors(data: dict, mode: str, side: str, agreed: int = 1000) -> List[str]:
    """Why a saved fleet (its file's contents) can't be `side` ("attacker" /
    "defender") in scenario `mode` at the agreed points limit; [] if it can.
    The D6 x 10 extra defence points (Surprise Attack, Planetary Assault,
    Exterminatus) aren't the fleet's: they are rolled and spent at deployment
    (owner ruling C3, src/defence_purchase.py)."""
    errs: List[str] = []
    lim = side_limits(mode, agreed)[side]
    ships = data.get("ships", [])
    from .scenario_forces import ARRIVES
    if lim == ARRIVES:
        return ["This side brings no fleet in this scenario (its forces arrive in game)."] \
            if ships else []
    units = fleet_units(data)
    unit_ids = {id(s) for s, _ in units}
    a = allowed(mode, side)
    # the scenario units allowed
    counts: Dict[str, int] = {}
    kinds: Dict[str, str] = {}
    for s, k in units:
        cls = s.get("ship_class", "")
        counts[cls] = counts.get(cls, 0) + 1
        kinds[cls] = k
    for cls, k in kinds.items():
        n = f" (x{counts[cls]})" if counts[cls] > 1 else ""
        if k not in a.get("kinds", set()) or (a.get("only") and cls not in a["only"]):
            errs.append(f"{cls}{n}: a {k} isn't allowed for the {side} in this scenario.")
        elif a.get("no_low_orbit") and _groups().get(cls, ("", ""))[1] == LOW_ORBIT_GROUP:
            errs.append(f"{cls}{n}: no low orbit defences in this scenario.")
    for cls, n in (a.get("max") or {}).items():
        if counts.get(cls, 0) > n:
            errs.append(f"At most {n} {cls} ({counts[cls]} taken).")
    # points: planetary defences from the extra points first, then the limit
    limit = limit_for(mode, side, agreed)
    ships_pts = sum(_points(s) for s in ships if id(s) not in unit_ids)
    defs = sum(_points(s) for s, k in units if k in ("defence", "minefield"))
    other_units = sum(_points(s) for s, k in units if k == "transport")
    if limit is not None:
        if a.get("extra") == ROLLED:
            extra = 0                     # bought at deployment, not in the fleet
        else:
            extra = a["extra"](agreed, ships_pts + other_units) if a.get("extra") else 0
        from_limit = max(0, defs - extra)
        total = ships_pts + other_units + from_limit
        if total > limit:
            errs.append(f"{total}pts against the {side}'s {limit}pts"
                        + (f" (after {min(defs, extra)}pts of planetary defences from the "
                           f"scenario's extra {extra}pts)" if extra else "") + ".")
        if a.get("third") and from_limit > limit // 3:
            errs.append(f"Planetary defences from the fleet's points: {from_limit}pts, at most "
                        f"a third of {limit}pts.")
    if mode == "cruiser_clash":
        errs += _cruiser_clash_errors(ships)
    errs += ships_support_errors(ships, mode)
    errs += _list_errors(data, unit_ids)
    errs += _force_errors(data, mode, side, agreed)
    return errs


def _cruiser_clash_errors(ships: List[dict]) -> List[str]:
    """Cruiser Clash (p.84): one to four cruisers, each up to 185pts (the
    same number a side is checked when both fleets are known)."""
    out = []
    bad = [s.get("ship_class", "") for s in ships if s.get("ship_type") != "cruiser"]
    if bad:
        out.append("Cruiser Clash: cruisers only (" + ", ".join(sorted(set(bad))) + ").")
    n = len(ships) - len(bad)
    if not 1 <= n <= 4:
        out.append(f"Cruiser Clash: one to four cruisers ({n}).")
    dear = [s.get("name") or s.get("ship_class", "") for s in ships if _points(s) > 185]
    if dear:
        out.append("Cruiser Clash: each cruiser up to 185pts (" + ", ".join(dear) + ").")
    return out


def _list_errors(data: dict, unit_ids) -> List[str]:
    """The fleet list's own rules for the fleet without its scenario units
    (points are checked by the scenario)."""
    from .fleet_model import rows_from_fleet_data, validate_fleet
    lk = data.get("fleet_list") or ""
    if not lk:
        return []
    keep = dict(data, ships=[s for s in data.get("ships", []) if id(s) not in unit_ids])
    rows = rows_from_fleet_data(keep)
    if not rows:
        return []
    dets = data.get("detachments") or [""]
    from .fleet_lists import NEED_TORMENTOR
    tormentor = any(s.get("ship_class") == "Tormentor Class Spire"
                    for s in data.get("ships", []))
    return [e for e in validate_fleet(rows, lk, dets[0], limit=10 ** 9)
            if not (tormentor and e == NEED_TORMENTOR)]   # a scenario unit, set aside


def _force_errors(data: dict, mode: str, side: str, agreed: int) -> List[str]:
    """The scenario's own force rules (scenarios.force_errors) with this fleet
    on its side and nothing on the other."""
    from .game_state import GameState
    from .fleet_loader import fleet_to_ships
    from .scenarios import force_errors, SCENARIOS
    if mode not in SCENARIOS:
        return []
    gs = GameState()
    gs.scenario_mode, gs.points_limit, gs.scenario_attacker = mode, agreed, 1
    player = 1 if side == "attacker" else 2
    try:
        for sh in fleet_to_ships(data, player):
            gs.add_ship(sh)
    except Exception as exc:                     # an unreadable fleet
        return [f"Fleet can't be loaded: {exc}"]
    errs = force_errors(gs)
    # force_errors checks the defender's rules (and Planet Strike's attacker)
    return errs if (side == "defender" or mode in ("planet_strike", "planetary_assault")) else []


def valid_sides(data: dict, mode: str, agreed: int = 1000) -> List[str]:
    """The sides ("attacker", "defender") the fleet is valid for."""
    return [side for side in ("attacker", "defender") if not fleet_errors(data, mode, side, agreed)]


def support_allowed(faction: str, ship_class: str) -> bool:
    """Support Assets' "Who may use them": any fleet but Necrons and Tyranids
    the defences and system ships; convoy ships not Eldar or Dark Eldar either;
    Tau no orbital stations but their own: the Rulebook's (p.75) "Orbital
    Stations" heading covers all five, the Space Station, Orbital Dock and the
    three platforms (booklet update 63, C5)."""
    if faction in ("necrons", "tyranids"):
        return False
    group = _groups().get(ship_class, ("", ""))[1]
    if group == "Convoy Ships" and faction in ("eldar", "dark_eldar"):
        return False
    if faction.startswith("tau") and ship_class in TAU_BARRED:
        return False
    return True


def catalog_units(faction: str, list_key: str = "") -> list:
    """The scenario units a fleet of `faction` may add (the fleet builder's
    "Show scenario units"): the Support Assets it may use, then its faction's
    own defences and transports that its list doesn't offer."""
    from .ship_catalog import get_faction_ships
    out = [e for e in get_faction_ships("support_assets", include_unsupported=True)
           if support_allowed(faction, e.ship_class)]
    out += [e for e in get_faction_ships(faction, include_unsupported=True)
            if unit_kind(e.ship_class, e.special_rules, list_key, faction)]
    return out


def game_fleet_errors(files: Dict[int, Optional[str]], mode: str, agreed: int,
                      attacker: int) -> List[str]:
    """At a booklet scenario's start: each player's fleet file checked for its
    side (fleet_errors), and Cruiser Clash's same number of cruisers a side."""
    import json
    out, counts = [], {}
    for p in (1, 2):
        path = files.get(p)
        side = "attacker" if p == attacker else "defender"
        if not path:
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        counts[p] = len(data.get("ships", []))
        out += [f"Player {p} ({side}): {e}" for e in fleet_errors(data, mode, side, agreed)]
    if mode == "cruiser_clash" and len(counts) == 2 and counts[1] != counts[2]:
        out.append(f"Cruiser Clash: both sides take the same number of cruisers "
                   f"({counts[1]} and {counts[2]}).")
    return out


# ── The Support Assets' limits (06_support-assets.md, "Limits") ─────────────────
SUPPORT_LIMITS = {"Air Base": 4, "Defence Laser Silo": 8, "Missile Silo": 8, "Minefield": 2,
                  "Fire Ship": 6}
BLACKSTONES = ("Blackstone Fortress", "Activated Blackstone Fortress")
# scenarios that set their own count (Pelucidar: "up to four minefields")
SCENARIO_LIMITS = {"pelucidar": {"Minefield": 4}}


def support_limit_errors(classes: List[str], other_points: int, mode: str = "") -> List[str]:
    """"0-4 Air Bases, 0-8 Defence Laser Silos, 0-8 Missile Silos, 0-2
    Minefields, 0-6 Fire Ships, and 0-3 Blackstone Fortresses (all must be the
    same type, with at most one Activated Blackstone Fortress per full 750
    points of other ships)". classes: the fleet's classes (one per ship);
    other_points: the points of its ships other than Blackstone Fortresses."""
    errs = []
    limits = dict(SUPPORT_LIMITS)
    limits.update(SCENARIO_LIMITS.get(mode, {}))
    for cls, most in limits.items():
        n = classes.count(cls)
        if n > most:
            errs.append(f"At most {most} {cls}{'s' if most > 1 else ''} ({n} taken).")
    bs = [c for c in classes if c in BLACKSTONES]
    if len(bs) > 3:
        errs.append(f"At most 3 Blackstone Fortresses ({len(bs)} taken).")
    if len(set(bs)) > 1:
        errs.append("Blackstone Fortresses must all be the same type.")
    act = bs.count("Activated Blackstone Fortress")
    if act > other_points // 750:
        errs.append(f"At most one Activated Blackstone Fortress per full 750pts of other ships "
                    f"({other_points // 750}).")
    return errs


def ships_support_errors(ships, mode: str = "") -> List[str]:
    """support_limit_errors for ship dicts or Ship objects."""
    def cls(s):
        return s.get("ship_class", "") if isinstance(s, dict) else s.ship_class

    def pts(s):
        return int((s.get("points_value") if isinstance(s, dict) else s.points_value) or 0)
    classes = [cls(s) for s in ships]
    other = sum(pts(s) for s in ships if cls(s) not in BLACKSTONES)
    return support_limit_errors(classes, other, mode)
