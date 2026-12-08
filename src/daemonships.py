"""Chaos daemonships (07_chaos.md, Imperium pp.21-22).

States (ship rules): `daemonship` (the upgrade); `ds_warp` (in the Warp: off
the table, status "reserve" before it first arrives, "disengaged" while
haunting); `ds_spectral` (on the table, only partly real); solid otherwise.
Also `ds_no_orders:<turn>` (materialised: no special orders until the end of
its next turn), `ds_haunt:<turn>` (the turn it began haunting), `ds_crippled`
(crippled at some point: crippled for victory points).

All the steps happen at the end of its player's movement phase
(`movement_end`): daemonships in the Warp may translate (a D6, 2+ arrives
spectral within 20cm of a capital ship, facing any way), spectral ones that
arrived earlier may materialise (a Leadership test, failed: half armament to
the end of the turn), any on the table may return to the Warp (haunting).

Readings (docs/RULINGS.md): materialising is in its own movement phases
(the rule says "any movement phase after it arrives"); the arrival spot is
chosen by its player (the AI: `ai_arrival`); a spectral ship is never a target,
takes no damage, places no ordnance, fires nothing and takes no orders, is not
slowed by blast markers and ignores celestial phenomena; enemy vessels within
15cm of a spectral daemonship take -1 Ld on every command check and Leadership
test (not cumulative). Pure logic; the engine calls these."""
from __future__ import annotations

import math
from typing import Optional, Tuple

from . import recorder as _rec

RULE = "daemonship"
WARP, SPECTRAL = "ds_warp", "ds_spectral"
NO_ORDERS, HAUNT, CRIPPLED = "ds_no_orders:", "ds_haunt:", "ds_crippled"
ARRIVED = "ds_arrived:"           # the turn it arrived (no materialising that phase)
REACH = 20.0                      # arrives within 20cm of the chosen capital ship
AURA = 15.0                       # spectral: -1 Ld to enemy vessels within 15cm


def is_daemonship(ship) -> bool:
    return RULE in (getattr(ship, "special_rules", None) or [])


def spectral(ship) -> bool:
    return SPECTRAL in (getattr(ship, "special_rules", None) or [])


def in_warp(ship) -> bool:
    return WARP in (getattr(ship, "special_rules", None) or [])


def haunting(ship) -> bool:
    """In the Warp after being on the table (it still repairs, on 4+, and its
    fires still burn)."""
    rules = getattr(ship, "special_rules", None) or []
    return WARP in rules and any(r.startswith(HAUNT) for r in rules)


def end_phase_skipped(ship) -> bool:
    """No damage control and no fire damage in the end phase: destroyed,
    disengaged (but a haunting daemonship still repairs and burns), or a
    spectral daemonship ("no ... repairs", not harmed "by fire criticals")."""
    if ship.is_destroyed or spectral(ship):
        return True
    return ship.is_disengaged and not haunting(ship)


def _edge_gap(a, b) -> float:
    return math.hypot(a.x - b.x, a.y - b.y) - a.base_radius - b.base_radius


def _tag(rules, prefix: str) -> Optional[int]:
    for r in rules or []:
        if r.startswith(prefix):
            return int(r[len(prefix):])
    return None


def _set_rules(gs, ship_id: str, add=(), drop_prefixes=()) -> None:
    s = gs.get_ship_by_id(ship_id)
    rules = [r for r in s.special_rules if not any(r.startswith(p) for p in drop_prefixes)]
    rules += [a for a in add if a not in rules]
    s.special_rules = rules
    gs.update_ship(s)


def start_in_warp(gs) -> None:
    """"All daemonships begin off the table and enter play only by warp
    translation" (before deployment)."""
    for sd in gs.ships:
        rules = sd.get("special_rules") or []
        if RULE in rules and WARP not in rules and sd.get("status") == "active":
            sd["special_rules"] = list(rules) + [WARP]
            sd["status"] = "reserve"


def orders_blocked(gs, ship) -> Optional[str]:
    if spectral(ship):
        return "a spectral daemonship may only move and turn"
    n = _tag(ship.special_rules, NO_ORDERS)
    if n is not None and gs.turn_number <= n:
        return "the daemonship materialised: no special orders until the end of its next turn"
    return None


def ld_aura(gs, ship) -> int:
    """-1 if an enemy spectral daemonship is within 15cm ("enemy vessels
    within 15cm suffer -1Ld at all times", not cumulative)."""
    if gs is None:
        return 0
    for d in gs.get_ships():
        if d.player != ship.player and spectral(d) and not d.is_disengaged \
                and _edge_gap(d, ship) <= AURA + 1e-6:
            return -1
    return 0


# ── The end of its movement phase ───────────────────────────────────────────

def movement_end(gs, player: int, dice, checks_blocked: bool = False) -> None:
    """`checks_blocked`: a command check failed this turn (s.2: no more orders)."""
    with _rec.flow():
        for s in gs.get_ships():
            if s.player != player or not is_daemonship(s) or s.is_destroyed:
                continue
            if haunting(s) and not checks_blocked and needs_reload(s) \
                    and not orders_blocked(gs, s):
                # "It may use Reload Ordnance ... in the Warp with no Leadership
                # bonus to the enemy" (reading: tested here, at the end of its
                # movement phase, its only step while off the table)
                hook = getattr(gs, "ds_choice_hook", None)
                if hook(s, "reload") if hook is not None else ai_reload(gs, s):
                    if not warp_reload(gs, dice, s.id):
                        checks_blocked = True
                s = gs.get_ship_by_id(s.id)
            if in_warp(s):
                hook = getattr(gs, "ds_translate_hook", None)
                choice = hook(s) if hook is not None else ai_arrival(gs, s)
                if choice:
                    translate(gs, dice, s.id, *choice)
                continue
            if s.status != "active":
                continue
            hook = getattr(gs, "ds_choice_hook", None)
            arrived = _tag(s.special_rules, ARRIVED)
            if spectral(s) and arrived != gs.turn_number and not _contact_enemy(gs, s):
                want = hook(s, "materialise") if hook is not None else ai_materialise(gs, s)
                if want:
                    materialise(gs, dice, s.id)
                    continue
            want = hook(s, "haunt") if hook is not None else ai_haunt(gs, s)
            if want:
                haunt(gs, s.id)


def needs_reload(s) -> bool:
    has = {w.get("weapon_type") for w in s.weapons}
    return ("torpedo" in has and not s.ordnance_loaded_torps) or (
        "launch_bay" in has and not s.ordnance_loaded_craft) or (
        "mine_launcher" in has and not s.ordnance_loaded_mines)


@_rec.logged("ds_reload", lambda r, A: (A["gs"], dict(ship=A["ship_id"], passed=r)))
def warp_reload(gs, dice, ship_id: str) -> bool:
    """Reload Ordnance while haunting: a command check with no Enemy Contacts
    bonus (an off-table ship is no contact either way)."""
    from .movement import do_command_check
    from .ordnance import reload_ship_ordnance
    s = gs.get_ship_by_id(ship_id)
    check = do_command_check(s, "reload_ordnance", dice, gs=gs)
    if not check["passed"]:
        gs.report(f"{s.name} fails to reload in the Warp (rolled {check['roll']})")
        return False
    s = gs.get_ship_by_id(ship_id)
    for line in reload_ship_ordnance(s):
        gs.report(line + " (in the Warp)")
    gs.update_ship(s)
    return True


def _contact_enemy(gs, s) -> bool:
    from .boarding import ships_in_base_contact
    return any(e.player != s.player and e.status == "active" and ships_in_base_contact(s, e)
               for e in gs.get_ships())


@_rec.logged("ds_translate", lambda r, A: (A["gs"], dict(ship=A["ship_id"], near=A["near_id"],
                                                         x=A["x"], y=A["y"],
                                                         heading=A["heading"])))
def translate(gs, dice, ship_id: str, near_id: str, x: float, y: float, heading: float) -> bool:
    """Warp translation: a D6, 2+ it arrives spectral at (x, y) (within 20cm
    of the capital ship `near_id`), facing `heading`; 1, it stays in the Warp
    another turn. A daemonship back from haunting may regain hits."""
    s = gs.get_ship_by_id(ship_id)
    near = gs.get_ship_by_id(near_id)
    if s is None or near is None or not in_warp(s) or not anchor_ok(near, s):
        return False
    r = dice.roll_d6(1, f"{s.name} warp translation (2+ arrives)")[0]
    if r < 2:
        gs.report(f"{s.name} fails to translate from the Warp (rolled 1)")
        return False
    if math.hypot(x - near.x, y - near.y) - near.base_radius - s.base_radius > REACH + 1e-6:
        x, y = _nearest_in_reach(near, x, y, s.base_radius)
    started = _tag(s.special_rules, HAUNT)
    s = gs.get_ship_by_id(ship_id)
    s.x, s.y, s.heading = x, y, heading % 360.0
    s.status, s.is_disengaged = "active", False
    gs.update_ship(s)
    _set_rules(gs, ship_id, add=[SPECTRAL, f"{ARRIVED}{gs.turn_number}"],
               drop_prefixes=(WARP, ARRIVED))
    gs.report(f"{s.name} translates from the Warp near {near.name}, spectral")
    if started is not None:
        _regain(gs, dice, ship_id, started)
    return True


def anchor_ok(near, s) -> bool:
    """"Any capital ship on the table (friend or foe)", not itself."""
    return near.id != s.id and near.status == "active" and not near.is_disengaged \
        and near.ship_type in ("cruiser", "battleship")


def _nearest_in_reach(near, x, y, own_r: float = 0.0) -> Tuple[float, float]:
    """Within 20cm base edge to base edge."""
    d = math.hypot(x - near.x, y - near.y) or 1.0
    k = (REACH + near.base_radius + own_r) / d
    return near.x + (x - near.x) * k, near.y + (y - near.y) * k


def _regain(gs, dice, ship_id: str, started: int) -> None:
    """Returning from haunting below its starting hits: a D6, +1 for a
    battleship, +1 per full turn spent haunting; 4-5 regain 1 hit, 6+ 2 hits.
    Reading: a "turn" is one of its player's turns (two game turns in
    IGOUGO numbering, one round in alternate activation)."""
    s = gs.get_ship_by_id(ship_id)
    _set_rules(gs, ship_id, drop_prefixes=(HAUNT,))
    if s.hits_remaining >= s.hits_max:
        return
    step = 1 if getattr(gs, "turn_system", "igougo") == "aa" else 2
    full = max(0, (gs.turn_number - started) // step - 1)
    r = dice.roll_d6(1, f"{s.name} back from haunting: regain hits (D6+{full}"
                        f"{'+1 battleship' if s.ship_type == 'battleship' else ''})")[0]
    total = r + full + (1 if s.ship_type == "battleship" else 0)
    gain = 2 if total >= 6 else (1 if total >= 4 else 0)
    if gain:
        s = gs.get_ship_by_id(ship_id)
        s.hits_remaining = min(s.hits_max, s.hits_remaining + gain)
        gs.update_ship(s)
        gs.report(f"  {s.name} regains {gain} hit(s) (rolled {r}, total {total})")


@_rec.logged("ds_materialise", lambda r, A: (A["gs"], dict(ship=A["ship_id"])))
def materialise(gs, dice, ship_id: str) -> bool:
    """It becomes solid: a Leadership test, failed its armament is at half
    effectiveness to the end of the turn; no special orders until the end of
    its next turn."""
    s = gs.get_ship_by_id(ship_id)
    if s is None or not spectral(s):
        return False
    step = 1 if getattr(gs, "turn_system", "igougo") == "aa" else 2
    _set_rules(gs, ship_id, add=[f"{NO_ORDERS}{gs.turn_number + step}"],
               drop_prefixes=(SPECTRAL, NO_ORDERS))
    s = gs.get_ship_by_id(ship_id)
    from .chaos_undivided import before_test as _undivided
    _undivided(gs, s, "materialising")
    roll = dice.roll_2d6(f"{s.name} materialises: Leadership test (Ld {s.leadership})")
    if roll > s.leadership:
        _set_rules(gs, ship_id, add=["half_armament", f"ds_half:{gs.turn_number}"])
        gs.report(f"{s.name} materialises shakily (rolled {roll}): half armament this turn")
    else:
        gs.report(f"{s.name} materialises (rolled {roll})")
    return True


@_rec.logged("ds_haunt", lambda r, A: (A["gs"], dict(ship=A["ship_id"])))
def haunt(gs, ship_id: str) -> bool:
    """It returns to the Warp: removed as a disengaged ship, to re-enter by
    warp translation."""
    s = gs.get_ship_by_id(ship_id)
    if s is None or s.status != "active" or in_warp(s):
        return False
    s.is_disengaged, s.status = True, "disengaged"
    gs.update_ship(s)
    _set_rules(gs, ship_id, add=[WARP, f"{HAUNT}{gs.turn_number}"],
               drop_prefixes=(SPECTRAL, ARRIVED))
    gs.report(f"{s.name} returns to the Warp (haunting)")
    return True


def turn_end(gs) -> None:
    """End of a turn: a failed materialisation's half armament ends; a
    daemonship ever crippled stays crippled for victory points."""
    for s in gs.get_ships():
        if not is_daemonship(s):
            continue
        n = _tag(s.special_rules, "ds_half:")
        if n is not None and n <= gs.turn_number:
            _set_rules(gs, s.id, drop_prefixes=("ds_half:", "half_armament"))
        if s.damage_crippled and CRIPPLED not in s.special_rules:
            _set_rules(gs, s.id, add=[CRIPPLED])


# ── The AI (judgement, To do 33) ────────────────────────────────────────────

def ai_arrival(gs, ship) -> Optional[Tuple[str, float, float, float]]:
    """Always try to translate; arrive 12cm from the enemy capital ship worth
    most (its points), on the side away from the other enemies, facing it.
    Judgement (To do 33): spectral, it can't be harmed, so it closes in to
    materialise next turn."""
    enemies = [e for e in gs.get_ships() if e.player != ship.player and e.status == "active"
               and not e.is_disengaged and e.ship_type in ("cruiser", "battleship")
               and not spectral(e)]
    if not enemies:
        mine = [e for e in gs.get_ships() if e.player == ship.player and e.status == "active"
                and e.ship_type in ("cruiser", "battleship") and not e.is_disengaged
                and e.id != ship.id]
        if not mine:
            return None
        t = max(mine, key=lambda e: (e.points_value, e.id))
        return t.id, t.x, t.y - (REACH * 0.6), 90.0
    t = max(enemies, key=lambda e: (e.points_value, e.id))
    others = [e for e in enemies if e.id != t.id]
    ang = 0.0
    if others:
        cx = sum(e.x for e in others) / len(others)
        cy = sum(e.y for e in others) / len(others)
        ang = math.atan2(t.y - cy, t.x - cx)
    x = t.x + 12.0 * math.cos(ang)
    y = t.y + 12.0 * math.sin(ang)
    x = max(5.0, min(gs.table_width - 5.0, x))
    y = max(5.0, min(gs.table_height - 5.0, y))
    face = math.degrees(math.atan2(t.y - y, t.x - x)) + 90.0     # a broadside on it
    return t.id, x, y, face % 360.0


def arrival_near(gs, ship, near) -> Tuple[str, float, float, float]:
    """The arrival spot next to a chosen capital ship (a human's minimal
    choice): 12cm from it on the side away from its own fleet, a broadside on
    it."""
    others = [e for e in gs.get_ships() if e.player == near.player and e.id != near.id
              and e.status == "active" and not e.is_disengaged]
    ang = 0.0
    if others:
        cx = sum(e.x for e in others) / len(others)
        cy = sum(e.y for e in others) / len(others)
        ang = math.atan2(near.y - cy, near.x - cx)
    x = max(5.0, min(gs.table_width - 5.0, near.x + 12.0 * math.cos(ang)))
    y = max(5.0, min(gs.table_height - 5.0, near.y + 12.0 * math.sin(ang)))
    face = math.degrees(math.atan2(near.y - y, near.x - x)) + 90.0
    return near.id, x, y, face % 360.0


def ai_materialise(gs, ship) -> bool:
    """Materialise when an enemy is in range of its guns (it fires in the
    shooting phase that follows). Judgement (To do 33)."""
    from .combat import check_weapon_in_range, check_weapon_in_arc
    for e in gs.get_ships():
        if e.player == ship.player or e.status != "active" or e.is_disengaged or spectral(e):
            continue
        for w in ship.weapons:
            if w.get("weapon_type") in ("battery", "lance") and \
                    check_weapon_in_arc(ship, w, e.x, e.y) and \
                    check_weapon_in_range(ship, w, e.x, e.y, e):
                return True
    return False


def ai_reload(gs, ship) -> bool:
    """Reload while haunting whenever it can (judgement, To do 33: tested last
    in the phase, so a failure blocks no other order)."""
    return True


def ai_haunt(gs, ship) -> bool:
    """Return to the Warp when solid and crippled (to repair on 4+ and
    perhaps regain hits). Judgement (To do 33)."""
    return not spectral(ship) and ship.is_crippled
