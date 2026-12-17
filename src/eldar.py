"""Eldar MMS v2.0 rules (bfgxr/rules/09_eldar.md, MMS pp.3-5; CLAUDE.md To do
14), pure logic. First slice: speeds by the sun, the two-move movement
(turn on the spot at the start of each move), special-order limits, holofields
and Fragile. Wiring into the catalog, combat, movement dialogs and the AI comes
on top of this.

Readings to confirm with the owner are marked "reading"."""
import math
import re
from typing import List, Optional, Tuple

from .order_rules import ELDAR_ALLOWED_ORDERS, order_allowed as _order_allowed

SUN, AWAY, ABEAM = "sun", "away", "abeam"

# The battle's sunward edge (GameState.sunward_edge; set by the TurnController),
# which Eldar speeds depend on whether or not Fighting Sunward is played
_SUNWARD = {"edge": "north"}


def set_sunward_edge(edge: str) -> None:
    _SUNWARD["edge"] = edge or "north"


def sunward_edge() -> str:
    return _SUNWARD["edge"]

# Compass bearing of each sunward edge in the engine's frame (x right, y up;
# celestial.SUN_ANGLE uses the same convention)
_SUN_ANGLE = {"north": 90.0, "south": 270.0, "east": 0.0, "west": 180.0}


def parse_speeds(raw: str) -> Optional[Tuple[int, int, int]]:
    """'10/15/20' -> (into the sun, away from the sun, abeam), the order the
    rules list them (MMS p.3: "the first is into the sun, the second is away
    from the sun and the third is abeam")."""
    m = re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*/\s*(\d+)\s*(?:cm)?\s*", raw or "")
    return tuple(int(g) for g in m.groups()) if m else None


def parse_holofield(raw: str) -> Optional[int]:
    """'2+H' -> 2 shields with a holofield; None when not a holofield value."""
    m = re.fullmatch(r"\s*(\d+)\s*\+\s*H\s*", raw or "")
    return int(m.group(1)) if m else None


def sun_aspect(heading: float, sunward_edge: str = "north") -> str:
    """Which of the three speeds applies to a heading (MMS: "dependent on the
    Eldar's facing to the nearest point of the sunward table edge"). Reading:
    the nearest point of a straight edge is always straight towards it, so
    within 45 degrees of that direction is into the sun, within 45 degrees of
    the opposite away, otherwise abeam (exactly 45 counts as abeam)."""
    sun = _SUN_ANGLE.get(sunward_edge or "north", 90.0)
    d = abs((heading - sun + 180.0) % 360.0 - 180.0)
    if d < 45.0:
        return SUN
    if d > 135.0:
        return AWAY
    return ABEAM


def speed_for(speeds: Tuple[int, int, int], heading: float, sunward_edge: str = "north") -> int:
    return dict(zip((SUN, AWAY, ABEAM), speeds))[sun_aspect(heading, sunward_edge)]


ALLOWED_ORDERS = ELDAR_ALLOWED_ORDERS


def order_allowed(order: str) -> bool:
    """Eldar may not use Burn Retros (MMS p.3)."""
    return _order_allowed(order, ("eldar_mms",))


def validate_mms_move(speeds: Tuple[int, int, int], start_heading: float, turn_limit: float,
                      legs: List[Tuple[float, float]], order: str = "",
                      sunward_edge: str = "north", aaf_bonus: float = 0.0,
                      extra_turn: float = 0.0, crippled: bool = False,
                      slowed_at: Optional[Tuple[int, float]] = None) -> List[str]:
    """Check an Eldar move (MMS p.3): up to two legs, each a turn on the spot
    (up to the ship's turn angle) then a move of any length up to the speed
    for the new heading; no minimum move. Lock On: no turns; All Ahead Full:
    no turns, +aaf_bonus (5D6cm, rolled by the caller) to one leg; Come to New
    Heading: one extra turn after the second move (`extra_turn`); Burn Retros
    not allowed. Crippled: -5cm on every speed (the core rule, reading).
    legs: [(turn degrees, signed; distance cm)]. Returns the errors.
    slowed_at: (leg index, cm into that leg) where the ship first touches a
    blast marker (sign-off answer 58: MMS has no blast marker exemption):
    -5cm from that point (s.11 owner ruling: with nothing left it stops where
    it first touches) and on every later move."""
    errs = []
    if not order_allowed(order):
        errs.append("Eldar may not use Burn Retros")
    if len(legs) > 2:
        errs.append("Eldar move at most twice a movement phase")
    no_turn = order in ("lock_on", "all_ahead_full")
    h = start_heading
    bonus_left = aaf_bonus if order == "all_ahead_full" else 0.0
    for i, (turn, dist) in enumerate(legs):
        if abs(turn) > 1e-9:
            if no_turn:
                errs.append(f"no turns on {order}")
            elif abs(turn) > turn_limit + 1e-9:
                errs.append(f"move {i + 1}: turn {abs(turn):g} exceeds {turn_limit:g} degrees")
        h = (h + turn) % 360.0
        cap = speed_for(speeds, h, sunward_edge) - (5 if crippled else 0)
        if slowed_at is not None and i == slowed_at[0]:
            cap = max(slowed_at[1], cap - 5)
        elif slowed_at is not None and i > slowed_at[0]:
            cap = max(0, cap - 5)
        if dist > cap + bonus_left + 1e-9:
            errs.append(f"move {i + 1}: {dist:g}cm exceeds {cap:g}cm "
                        f"({sun_aspect(h, sunward_edge)})")
        elif dist > cap + 1e-9:
            bonus_left = 0.0                     # the AAF bonus goes to one move
        if dist < -1e-9:
            errs.append("negative distance")
    if extra_turn:
        if order != "come_to_new_heading":
            errs.append("an extra turn needs Come to New Heading")
        elif abs(extra_turn) > turn_limit + 1e-9:
            errs.append(f"extra turn exceeds {turn_limit:g} degrees")
    return errs


def mms_end(x: float, y: float, heading: float, legs, extra_turn: float = 0.0):
    """(x, y, heading) after the legs (and Come to New Heading's last turn)."""
    for turn, dist in legs:
        heading = (heading + turn) % 360.0
        x += dist * math.cos(math.radians(heading))
        y += dist * math.sin(math.radians(heading))
    return x, y, (heading + extra_turn) % 360.0


# --- Holofields (MMS p.4) -------------------------------------------------------
def holofield_gunnery_shift(range_cm: float) -> int:
    """Gunnery at an Eldar ship: one extra right column shift, not under 15cm."""
    return 0 if range_cm < 15.0 else 1


def holofield_save(range_cm: float) -> Optional[int]:
    """Save against lances and other direct attacks that don't use the gunnery
    table (not nova cannons, Armageddon guns or ordnance): 5+ beyond 30cm, 6+
    at 15-30cm, none under 15cm. A save stops the blast marker (the hit is
    thwarted); it works even with every shield down."""
    if range_cm < 15.0:
        return None
    return 5 if range_cm > 30.0 else 6


def holofield_saves(dice, hits: int, range_cm: float, label: str = "Holofield") -> int:
    """Roll the holofield save per hit; returns how many hits are thwarted."""
    need = holofield_save(range_cm)
    if need is None or hits <= 0:
        return 0
    rolls = dice.roll_d6(hits, f"{label} save ({need}+)")
    return sum(1 for r in rolls if r >= need)


def p_holofield_save(range_cm: float) -> float:
    need = holofield_save(range_cm)
    return 0.0 if need is None else (7 - need) / 6.0


# --- Fragile, Natural Spacefarers -----------------------------------------------
FRAGILE_CRIT_ON = 5          # Eldar take critical hits on 5+ (Ghostships excepted)


def crit_threshold(ship) -> int:
    rules = getattr(ship, "special_rules", None) or []
    if "fragile" in rules and "ghostship" not in rules:
        return FRAGILE_CRIT_ON
    return 6


def ship_speeds(ship) -> Optional[Tuple[int, int, int]]:
    for r in getattr(ship, "special_rules", None) or []:
        if r.startswith("eldar_speeds:"):
            return parse_speeds(r.split(":", 1)[1])
    return None


def commands_to_legs(commands):
    """MoveCommands -> ([(turn, distance)] legs, extra turn): a turn starts a
    leg, forward moves add to it; a turn after the second leg's move is Come to
    New Heading's extra turn. Left turns are positive."""
    legs, extra = [], 0.0
    cur_turn, cur_dist, moved = 0.0, 0.0, False
    for c in commands:
        if c.action in ("turn_left", "turn_right"):
            signed = c.value if c.action == "turn_left" else -c.value
            if moved:
                legs.append((cur_turn, cur_dist))
                cur_turn, cur_dist, moved = signed, 0.0, False
            else:
                cur_turn += signed
        elif c.action == "forward":
            cur_dist += c.value
            moved = True
    if moved or cur_turn:
        legs.append((cur_turn, cur_dist))
    if len(legs) == 3 and legs[2][1] == 0:
        extra = legs.pop()[0]
    return legs, extra


# --- Ghostships (MMS p.20) -------------------------------------------------
# "A Ghostship which fails a special order may only move in the following
# turn." Kept as a special rule counting the owner's turn ends left: 2 when it
# fails in its own turn (its next turn is the following one), 1 when it fails
# in the enemy's (a Brace): it is held to moving while 1 is left and it is its
# own turn, until the end of that turn. In alternate activation the count
# goes down at the end of each round and a failure always starts at 2.
GHOST_RULE = "ghost_move_only:"


def ghost_failed_order(gs, ship_id: str) -> None:
    """A Ghostship's special order (Brace included) failed, re-rolls spent."""
    fresh = gs.get_ship_by_id(ship_id)
    if fresh is None or "ghostship" not in (fresh.special_rules or []):
        return
    # alternate activation: the following turn is always the next round
    aa = getattr(gs, "turn_system", "igougo") == "aa"
    n = 2 if (aa or gs.active_player == fresh.player) else 1
    fresh.special_rules = [r for r in fresh.special_rules if not r.startswith(GHOST_RULE)] \
        + [f"{GHOST_RULE}{n}"]
    gs.update_ship(fresh)
    gs.add_log(f"  {fresh.name} (Ghostship) failed a special order: it may only move "
               f"in its following turn")


def ghost_order_passed(gs, ship_id: str) -> None:
    """A re-roll passed after all: the failure doesn't stand."""
    fresh = gs.get_ship_by_id(ship_id)
    if fresh is None or not any(r.startswith(GHOST_RULE) for r in fresh.special_rules):
        return
    fresh.special_rules = [r for r in fresh.special_rules if not r.startswith(GHOST_RULE)]
    gs.update_ship(fresh)


def ghost_move_only(gs, ship) -> bool:
    """A Ghostship in the turn after failing a special order: it may only move
    (no shooting, ordnance launches or special orders)."""
    if getattr(gs, "active_player", None) != getattr(ship, "player", None):
        return False
    return f"{GHOST_RULE}1" in (getattr(ship, "special_rules", None) or [])


def end_of_turn_ghosts(gs, player: int) -> None:
    """At the end of a player's turn its held Ghostships count down."""
    for d in gs.ships:
        if d.get("player") != player:
            continue
        rules = d.get("special_rules") or []
        out = []
        for r in rules:
            if r.startswith(GHOST_RULE):
                left = int(r.split(":")[1]) - 1
                if left > 0:
                    out.append(f"{GHOST_RULE}{left}")
            else:
                out.append(r)
        if out != rules:
            d["special_rules"] = out


# --- Seer Council: Foresight (MMS p.15) --------------------------------------
FORESIGHT_USED = "foresight_used"


def foresight_available(ship) -> bool:
    """The fleet commander's ship with a Seer Council that hasn't used its
    Foresight yet (the option needs the High Admiral on the same ship)."""
    rules = getattr(ship, "special_rules", None) or []
    return ("seer_council" in rules and FORESIGHT_USED not in rules
            and getattr(ship, "status", "active") == "active")


def use_foresight(gs, target, hits: int) -> bool:
    """Foresight (MMS p.15): "allows the fleet commander's ship to go onto
    Brace for Impact (automatically) after the dice have been rolled to hit,
    gaining a 4+ retroactive save against each hit scored (re-roll
    criticals)", once a battle. Asked when the ship, not braced, is about to
    take hull hits from an attack rolled to hit: a human owner through
    `GameState.foresight_hook` (with "Auto"); the AI and "Auto" use it when
    the Brace is worth it (ai_player.brace_value, passing for certain). If
    used, the ship is on Brace for Impact from now (its usual effects) and
    the save applies to this attack; True."""
    if gs is None or not foresight_available(target):
        return False
    from .scenarios import orders_forbidden, BRACE
    if orders_forbidden(gs, target, BRACE):
        return False               # reading: where Brace is barred, Foresight's Brace too
    from .ai_player import brace_value
    best = brace_value(gs, target, hits, p_pass=1.0) > 0.0
    hook = getattr(gs, "foresight_hook", None)
    answer = hook(target, hits, best) if hook is not None else None
    use = best if answer is None else bool(answer)
    if not use:
        return False
    from .models import SpecialOrder
    fresh = gs.get_ship_by_id(target.id) or target
    for s in {id(fresh): fresh, id(target): target}.values():
        if s.special_order != SpecialOrder.BRACE_FOR_IMPACT.value:
            s.previous_order = s.special_order
        s.special_order = SpecialOrder.BRACE_FOR_IMPACT.value
        s.brace_set_on_turn = gs.turn_number
        s.special_rules = list(s.special_rules) + [FORESIGHT_USED]
    gs.update_ship(fresh)
    gs.add_log(f"  {target.name}: the Seer Council's Foresight - Brace for Impact after the "
               f"hits are rolled (4+ saves, critical dice re-rolled; once a battle)")
    return True


# --- Optional: Dying Race (MMS p.5) -----------------------------------------
# "With your opponent's agreement: All capital ships have +2 hits. When reduced
# to 2 hits, Eldar capital ships may do nothing except attempt to disengage,
# moving towards the nearest celestial phenomena or table edge to do so ...
# Disabled Eldar ships may not fire or use any special orders except Brace for
# Impact. Disabled Eldar ships give 100% VPs to the opponent, and destroyed
# Eldar capital ships give +50% VPs. Disabled ships are ignored for target
# priority purposes and do not count their launch bays towards the fleet's
# attack craft limit." GameState.rule_dying_race (off by default).
DYING_RACE = "dying_race"


def dying_race_start(gs) -> None:
    """At the start of the game: every Eldar capital ship +2 hits (marked, so
    it is done once)."""
    if not getattr(gs, "rule_dying_race", False):
        return
    for s in gs.get_ships():
        rules = s.special_rules or []
        if "eldar_mms" in rules and s.ship_type != "escort" and DYING_RACE not in rules:
            s.hits_max += 2
            s.hits_remaining = (s.hits_remaining or 0) + 2
            s.special_rules = list(rules) + [DYING_RACE]
            gs.update_ship(s)
            gs.add_log(f"Dying Race: {s.name} +2 hits ({s.hits_max})")


def dying_race_disabled(gs, ship) -> bool:
    """An Eldar capital ship under the Dying Race reduced to 2 hits or fewer
    (but not destroyed)."""
    if not getattr(gs, "rule_dying_race", False):
        return False
    if DYING_RACE not in (getattr(ship, "special_rules", None) or []):
        return False
    return 0 < (ship.hits_remaining or 0) <= 2


FLEE_TO = "flee_to:"


def dying_race_turn_start(gs, player: int) -> None:
    """A disabled ship tries to disengage every turn (`must_flee`, and the
    forced test at the end of its movement phase), "moving towards the
    nearest celestial phenomena or table edge to do so (player discretion)"
    (MMS p.4; owner review C21): its player chooses once, as it is disabled
    (`gs.flee_target_hook`, "Auto" the AI's: the nearest table edge,
    judgement); a phenomenon is kept as the rule `flee_to:<id>`."""
    for s in gs.get_ships():
        if (s.player == player and not s.is_destroyed and not s.is_disengaged
                and not s.must_flee and dying_race_disabled(gs, s)):
            target = "edge"
            ph = nearest_phenomenon(gs, s.x, s.y)
            hook = getattr(gs, "flee_target_hook", None)
            if ph is not None and hook is not None:
                target = hook(s, ph) or "edge"
            s.must_flee = True
            if target != "edge":
                s.special_rules = [r for r in s.special_rules if not r.startswith(FLEE_TO)] \
                    + [FLEE_TO + target]
            gs.update_ship(s)
            gs.add_log(f"{s.name} is disabled (Dying Race): it may only try to disengage, "
                       + ("towards the nearest table edge" if target == "edge"
                          else f"towards {ph.phenomenon_type.replace('_', ' ')}"))


def phenomenon_distance(p, x: float, y: float) -> float:
    """From (x, y) to a celestial phenomenon's edge (0 inside it)."""
    import math
    if "planet" in (p.phenomenon_type or "") and (p.radius or 0) > 0:
        return max(0.0, math.hypot(x - p.x, y - p.y) - p.radius)
    dx = max(0.0, abs(x - p.x) - (p.width or 0) / 2.0)
    dy = max(0.0, abs(y - p.y) - (p.height or 0) / 2.0)
    return math.hypot(dx, dy)


def nearest_phenomenon(gs, x: float, y: float):
    """The nearest tabletop celestial phenomenon (asteroid field, gas cloud,
    planet...: one with a place and a size), or None."""
    best, best_d = None, None
    for p in gs.get_phenomena():
        if not ((p.radius or 0) > 0 or ((p.width or 0) > 0 and (p.height or 0) > 0)):
            continue
        d = phenomenon_distance(p, x, y)
        if best is None or d < best_d - 1e-9:
            best, best_d = p, d
    return best


def flee_target(gs, ship):
    """The phenomenon a disabled ship chose to head for, or None (an edge)."""
    pid = next((r[len(FLEE_TO):] for r in (ship.special_rules or [])
                if r.startswith(FLEE_TO)), None)
    if pid is None:
        return None
    return next((p for p in gs.get_phenomena() if p.id == pid), None)


def mms_help(ship, order: str = "") -> str:
    """The move dialog's summary of Eldar MMS movement (MMS p.3) for this ship
    and order; "" for other ships."""
    speeds = ship_speeds(ship)
    if speeds is None or "eldar_mms" not in (getattr(ship, "special_rules", None) or []):
        return ""
    edge = sunward_edge()
    here = speed_for(speeds, ship.heading or 0.0, edge)
    lines = [f"Eldar MMS: two moves, each a turn on the spot (up to {ship.turn_angle} deg) then "
             f"a move of any length up to the speed for the new heading.",
             f"Speeds: into the sun {speeds[0]} / away {speeds[1]} / abeam {speeds[2]}cm "
             f"(sunward edge: {edge}; now {sun_aspect(ship.heading or 0.0, edge)}, {here}cm)."]
    if order in ("lock_on", "all_ahead_full"):
        lines.append("Lock On / All Ahead Full: no turns" + (
            "; +5D6cm on one move." if order == "all_ahead_full" else "."))
    elif order == "come_to_new_heading":
        lines.append("Come to New Heading: one extra turn after the second move.")
    lines.append("No Burn Retros.")
    return "\n".join(lines)
