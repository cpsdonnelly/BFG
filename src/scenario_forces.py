"""Each side's points limit in the booklet scenarios (14_scenarios.md, each
scenario's Forces paragraph). Owner: the simulator must handle scenarios where
the two fleets have different limits (Navigate the Storm 750 / 1000; the
Defence of Pelucidar 1500 for the defender while the Ork attacker has no fleet
at all: its forces arrive at random during the game).

`side_limits(mode, agreed)` gives {"attacker": limit, "defender": limit,
"note": text}. A limit is points, or one of:
  ARRIVES  - no fleet: the side's forces arrive during the game (Pelucidar);
  RANDOM   - its forces are rolled at set-up from its fleet's faction (the
             narrative Convoy: the fleet chosen names the faction only);
  None     - no points limit to check (Cruiser Clash: 185pts a cruiser; limits
             that depend on a transport capacity, given in the note).
`agreed` is the battle's agreed points limit (the set-up's "Points limit").
Free extras (planetary defences, daemon mines, the Planet Killer, Destroy the
Docks' stations) are not in the limits; the notes name them."""
from typing import Dict, List, Optional

ARRIVES = "arrives"
RANDOM = "random"
DEFAULT_AGREED = 1000


def _half(n: int) -> int:
    return n // 2


# mode -> (attacker, defender, note); a callable takes the agreed limit
_FORCES = {
    "the_bait": (500, 750, "The defender: one ship or squadron up to 250pts on the table, up "
                 "to 500pts of reinforcements (XR p.86)."),
    "parols_bait": (500, 750, "Orks pursue; the Imperial pursued forces only light cruisers "
                    "and escorts, up to six orbital mines from the 500pts of reinforcements "
                    "(p.87)."),
    "chance_encounter": (lambda a: a + 250, lambda a: a,
                         "The attacker receives 250pts beyond the agreed limit (p.88)."),
    "raiders": (_half, lambda a: a, "The attacker up to half the agreed limit (p.91)."),
    "blockade_run": (_half, lambda a: a, "The attacker up to half the agreed limit (p.92)."),
    "daemon_blockade": (_half, lambda a: a - 100,
                        "The Chaos defender the agreed limit less 100pts, plus ten daemon "
                        "mines free (p.93)."),
    "rearguard": (_half, lambda a: a, "The defender splits at least 25% off as "
                  "reinforcements; the attacker up to half (p.97)."),
    "navigate_storm": (750, 1000, "The defender must take 10 transport capacity of convoy "
                       "ships (p.98)."),
    "destroy_docks": (1500, 750, "The attacker in two equal forces; the defender no "
                      "battleships, plus free stations, dock, mines, monitor, escorts and "
                      "platforms (p.99)."),
    "alien_intervention": (lambda a: a, lambda a: a,
                           "The defender's 75% main fleet and 25% allies of another faction "
                           "together (p.103)."),
    "pelucidar": (ARRIVES, 1500, "The Imperial fleet only cruisers, battlecruisers and "
                  "battleships (and up to four minefields); the Orks start with no ships: "
                  "their forces arrive at random each turn (p.111)."),
    "macharia": (1500, 2000, "Chaos also takes the Planet Killer free; the Imperial fleet may "
                 "split 500pts off as its vanguard (p.112)."),
    "ambush": (_half, lambda a: a, "The attacker up to half the agreed limit (p.119)."),
    "convoy_narrative": (RANDOM, None, "The attacker's forces are rolled at set-up from its "
                         "fleet's faction (the fleet's own ships aren't used); the defender's "
                         "limit is half its transport capacity requirement x 100 (p.94)."),
    "gauntlet": (None, lambda a: a, "The Ork attacker escorts only, up to half the "
                 "defender's transport capacity (rounding up) x 100 (p.96)."),
    "gauntlet_running": (None, lambda a: a, "The Ork attacker escorts only, up to half the "
                         "defender's transport capacity (rounding up) x 100 (p.96)."),
    "cruiser_clash": (None, None, "One to four cruisers a side, the same number, each up to "
                      "185pts (p.84)."),
    "exterminatus": (lambda a: a, lambda a: a, "The defender may add D6x10pts of planetary "
                     "defences for every 500pts (p.101)."),
    "surprise_attack": (lambda a: a, lambda a: a, "The defender may add D6x10pts of planetary "
                        "defences for every 500pts (p.104)."),
    "planetary_assault": (lambda a: a, lambda a: a, "The attacker must take 2 transport "
                          "capacity per 500pts; the defender may add D6x10pts of defences "
                          "per 500pts (p.105)."),
    "planet_strike": (lambda a: a, lambda a: a, "The defender may add up to 20% of the agreed "
                      "limit in planetary defences (p.124)."),
}


def side_limits(mode: str, agreed: int = DEFAULT_AGREED) -> Dict:
    """{"attacker", "defender", "note"} for a scenario (both sides the agreed
    limit unless its Forces paragraph says otherwise)."""
    a, d, note = _FORCES.get(mode, (lambda x: x, lambda x: x, ""))
    agreed = int(agreed or DEFAULT_AGREED)
    return {"attacker": a(agreed) if callable(a) else a,
            "defender": d(agreed) if callable(d) else d, "note": note}


def unequal(mode: str, agreed: int = DEFAULT_AGREED) -> bool:
    """The two sides' limits differ (or a side has no fleet of its own)."""
    lim = side_limits(mode, agreed)
    return lim["attacker"] != lim["defender"]


def describe(mode: str, agreed: int = DEFAULT_AGREED) -> str:
    """One line for the set-up: each side's limit and the note."""
    lim = side_limits(mode, agreed)

    def word(v):
        return {ARRIVES: "no fleet (arrives during the game)",
                RANDOM: "rolled at set-up", None: "see note"}.get(v, f"{v}pts")
    text = f"Attacker: {word(lim['attacker'])}; defender: {word(lim['defender'])}."
    return text + (f" {lim['note']}" if lim["note"] else "")


def needs_fleet(mode: str, side: str, agreed: int = DEFAULT_AGREED) -> bool:
    """Does `side` ("attacker" / "defender") bring a fleet chosen at set-up?"""
    return side_limits(mode, agreed)[side] != ARRIVES


def limit_for(mode: str, side: str, agreed: int = DEFAULT_AGREED) -> Optional[int]:
    """The side's points limit as a number, or None (no fleet, rolled, not
    checkable here)."""
    v = side_limits(mode, agreed)[side]
    return v if isinstance(v, int) else None


def points_warnings(mode: str, agreed: int, attacker: int, totals: Dict[int, int]) -> List[str]:
    """The fleets over their side's limit: totals {player: fleet points}
    (a player missing from totals brought no fleet)."""
    out = []
    for p, side in ((attacker, "attacker"), (3 - attacker, "defender")):
        lim = limit_for(mode, side, agreed)
        pts = totals.get(p)
        if lim is not None and pts is not None and pts > lim:
            out.append(f"Player {p} ({side}): {pts}pts is over the scenario's {lim}pts.")
        if side_limits(mode, agreed)[side] == ARRIVES and pts:
            out.append(f"Player {p} ({side}) brings no fleet in this scenario: its forces "
                       f"arrive during the game, so the chosen fleet isn't used.")
    return out


# ── fleet choices at set-up ──────────────────────────────────────────────────

FLEET_RANDOM = "random"      # a set-up fleet choice: built by the AI list builder
FLEET_NONE = "none"          # a set-up fleet choice: no fleet (forces arrive in game)


def choice_errors(mode: str, agreed: int, attacker: Optional[int], choices: Dict) -> List[str]:
    """Set-up choices that can't be resolved: a random fleet whose side isn't
    known yet (the attacker decided by attack ratings) when the sides' limits
    differ; "no fleet" for a side that brings one."""
    out = []
    for p, c in choices.items():
        if c == FLEET_RANDOM and attacker is None and unequal(mode, agreed):
            out.append(f"Player {p}: a random fleet needs its side's points limit; with the "
                       f"attacker decided by attack ratings it isn't known yet. Choose the "
                       f"attacker, or a saved fleet.")
        if c == FLEET_NONE and (attacker is None or needs_fleet(
                mode, "attacker" if p == attacker else "defender", agreed)):
            out.append(f"Player {p}: only a side whose forces arrive during the game "
                       f"(the Orks at Pelucidar) may start with no fleet.")
    return out


def resolve_choices(mode: str, agreed: int, attacker: Optional[int], choices: Dict,
                    make_random) -> Dict:
    """{player: fleet file or None}: a saved fleet as chosen; FLEET_RANDOM
    built by `make_random(points)` at the side's limit (the agreed limit when
    the side's limit isn't a number, e.g. a faction only); FLEET_NONE -> None.
    A side whose forces arrive during the game gets None whatever was chosen."""
    out = {}
    for p, c in choices.items():
        side = None if attacker is None else ("attacker" if p == attacker else "defender")
        if side and not needs_fleet(mode, side, agreed):
            out[p] = None
        elif c == FLEET_NONE:
            out[p] = None
        elif c == FLEET_RANDOM:
            pts = (limit_for(mode, side, agreed) if side else None) or int(agreed)
            out[p] = make_random(pts)
        else:
            out[p] = c
    return out


def fleet_points_warnings(gs) -> List[str]:
    """points_warnings for the fleets on the table (the ships' points, the
    agreed limit gs.points_limit), at the start of a booklet scenario, once
    the attacker is known."""
    totals: Dict[int, int] = {}
    for s in gs.get_ships():
        totals[s.player] = totals.get(s.player, 0) + int(s.points_value or 0)
    return points_warnings(getattr(gs, "scenario_mode", ""), gs.points_limit,
                           gs.scenario_attacker, totals)
