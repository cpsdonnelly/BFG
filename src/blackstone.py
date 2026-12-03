"""The Activated Blackstone Fortress's Super Mega-Death Shot (Rulebook p.69,
06_support-assets.md):

"if not crippled, it may charge a single devastating shot by not moving or
firing for two turns; on the following turn it must stay still and fire in the
shooting phase. Trace a straight 90cm line from its stem in any direction with
the nova cannon template: any ship (friend or foe) whose stem the template
touches takes 8 lance shots ignoring shields and all other defences, and any
ship whose stem touches the template's centre is destroyed outright. ...
While charging, any ordnance or escorts touching the template are immediately
destroyed. A capital ship may disrupt the charge by touching the template,
taking 8 unbraceable shield-ignoring lance shots per charging Fortress; if it
does, each Fortress takes D6 hits, cannot move or shoot next turn, and must
recharge."

Answers (owner review 2026-12-03, docs/RULINGS.md "Activated Blackstone
Fortress"): the direction is chosen when it fires; while charging the template
sits on the fortress (the rulebook places a combined shot's template over the
fortresses' bases, clear of their stems; for one fortress, by analogy, reading
pending the owner: centred on its base edge straight ahead, `charging_template`);
the shot's template is swept along the 90cm line; the charge is begun at the
start of the fortress's turn and counts that turn, so it charges in two of its
turns and fires in the third, at the start of that shooting phase, firing
nothing else; the targets' existing Brace saves against the shot; ordnance is
checked along its whole move, escorts after every move and at the start of
every phase; a capital ship (either side) that ends a move touching the
template may disrupt (its controller's choice); the fortress's D6 hits are hits
(shields first). Not built: several fortresses combining the shot; Exterminatus.

State: the ship rule `mds:<stage>` (stage 1-2 charging, 3 fires this turn),
`mds_stunned` (no move or fire this turn) and `mds_stunned_next`. Pure logic;
the engine and the AI call these."""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

from . import recorder as _rec

RANGE_CM = 90.0
SHOTS = 8
TAG = "mds:"
STUNNED = "mds_stunned"
STUNNED_NEXT = "mds_stunned_next"
DIRECTIONS = tuple(range(0, 360, 15))       # the AI's and the prompt's choices


def has_shot(ship) -> bool:
    return "free_direction" in (getattr(ship, "special_rules", None) or []) and \
        "warp_cannons" in (ship.special_rules or [])


def charge_state(ship) -> Optional[int]:
    """The stage (1-2 charging, 3 fires this turn), else None."""
    for r in getattr(ship, "special_rules", None) or []:
        if r.startswith(TAG):
            return int(r.split(":")[1])
    return None


def held(ship) -> bool:
    """No move and no fire: charging, firing this turn or stunned."""
    rules = getattr(ship, "special_rules", None) or []
    return STUNNED in rules or any(r.startswith(TAG) for r in rules)


def _set(gs, ship_id: str, stage: Optional[int]) -> None:
    s = gs.get_ship_by_id(ship_id)
    rules = [r for r in s.special_rules if not r.startswith(TAG)]
    if stage:
        rules.append(f"{TAG}{stage}")
    s.special_rules = rules
    gs.update_ship(s)


def _radii():
    from .geometry import (NOVA_CANNON_TEMPLATE_RADIUS_CM as TR,
                           NOVA_CANNON_CENTER_HOLE_RADIUS_CM as CR)
    return TR, CR


def charging_template(fort) -> Tuple[float, float]:
    """The charging template's centre: on the fortress's base edge straight
    ahead (it overlaps the base and is clear of the stem; reading pending)."""
    h = math.radians(fort.heading or 0.0)
    return fort.x + fort.base_radius * math.cos(h), fort.y + fort.base_radius * math.sin(h)


def line(ship, direction: float) -> Tuple[float, float, float, float]:
    r = math.radians(direction)
    return ship.x, ship.y, ship.x + RANGE_CM * math.cos(r), ship.y + RANGE_CM * math.sin(r)


def _seg(px, py, seg) -> float:
    x0, y0, x1, y1 = seg
    dx, dy = x1 - x0, y1 - y0
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L))
    return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))


def in_shot(target, seg) -> str:
    """'centre' (destroyed outright), 'template' (8 lance shots) or '' for a
    ship's stem against the template swept along the line."""
    tr, cr = _radii()
    d = _seg(target.x, target.y, seg)
    return "centre" if d <= cr + 1e-9 else ("template" if d <= tr + 1e-9 else "")


def touches(target, centre) -> bool:
    """A base touching a charging template."""
    return math.hypot(target.x - centre[0], target.y - centre[1]) <= \
        _radii()[0] + target.base_radius + 1e-9


def templates(gs) -> List[Tuple[object, Tuple[float, float]]]:
    """[(fortress, its charging template's centre)] for every charging
    fortress (stages 1-2)."""
    if not any(r.startswith(TAG) for sd in gs.ships for r in sd.get("special_rules") or ()):
        return []
    out = []
    for s in gs.get_ships():
        st = charge_state(s)
        if st and st < 3 and not s.is_destroyed and not s.is_disengaged:
            out.append((s, charging_template(s)))
    return out


def ordnance_path_hit(gs, start, end, radius: float) -> Optional[str]:
    """The name of a fortress whose charging template a marker of `radius`
    touches anywhere along its move from `start` to `end`, else None."""
    tps = templates(gs)
    if not tps:
        return None
    seg = (start[0], start[1], end[0], end[1]) if start else (end[0], end[1], end[0], end[1])
    tr = _radii()[0]
    for f, c in tps:
        if _seg(c[0], c[1], seg) <= tr + radius + 1e-9:
            return f.name
    return None


# ── The turn's steps ─────────────────────────────────────────────────────────

def turn_start(gs, player: int, dice=None) -> None:
    """The start of `player`'s turn: stunning moves on a turn; a charge moves
    a stage (the third: it fires this shooting phase); a fortress not charging
    may begin (a human via `gs.mds_charge_hook`, else `ai_charge_choice`)."""
    with _rec.flow():
        _turn_start(gs, player, dice)


def _turn_start(gs, player: int, dice=None) -> None:
    for s in gs.get_ships():
        if s.player != player or not has_shot(s) or s.is_destroyed or s.is_disengaged:
            continue
        rules = [r for r in s.special_rules if r != STUNNED]
        if STUNNED_NEXT in rules:
            rules = [r for r in rules if r != STUNNED_NEXT] + [STUNNED]
        if rules != s.special_rules:
            s.special_rules = rules
            gs.update_ship(s)
        st = charge_state(s)
        if st:
            _set(gs, s.id, min(3, st + 1))
            gs.add_log(f"{s.name}: Super Mega-Death Shot "
                       + ("charging (second turn)" if st == 1 else "fires this turn"))
            continue
        if STUNNED in rules or s.is_crippled or s.status != "active":
            continue
        hook = getattr(gs, "mds_charge_hook", None)
        want = hook(s) if hook is not None else ai_charge_choice(gs, s)
        if want:
            begin_charge(gs, s.id)
    sweep(gs, dice)


@_rec.logged("mds_charge", lambda r, A: (A["gs"], dict(ship=A["ship_id"])))
def begin_charge(gs, ship_id: str) -> bool:
    s = gs.get_ship_by_id(ship_id)
    if s is None or not has_shot(s) or s.is_crippled or held(s):
        return False
    _set(gs, ship_id, 1)
    gs.report(f"{s.name} begins charging its Super Mega-Death Shot")
    return True


def sweep(gs, dice=None) -> None:
    """While charging, ordnance and escorts touching the template are
    destroyed (the escort's blast marker as a destroyed escort's)."""
    for fort, c in templates(gs):
        tr, _cr = _radii()
        gone = [o for o in gs.ordnance if math.hypot(o["x"] - c[0], o["y"] - c[1]) <= tr + 1e-9]
        if gone:
            ids = {o["id"] for o in gone}
            gs.ordnance = [o for o in gs.ordnance if o["id"] not in ids]
            gs.report(f"{fort.name}'s charging shot destroys {len(gone)} ordnance marker(s)")
        for s in gs.get_ships():
            if s.ship_type == "escort" and s.status == "active" and not s.is_disengaged \
                    and touches(s, c):
                from .combat import replace_with_blast_marker
                gs.report(f"{s.name} touches {fort.name}'s charging shot")
                replace_with_blast_marker(gs.get_ship_by_id(s.id), gs)


def shooting_start(gs, player: int, dice) -> None:
    """A fortress at stage 3 fires at the start of `player`'s shooting phase,
    in the direction its player chooses then (`gs.mds_fire_hook`, else
    `ai_fire_direction`)."""
    with _rec.flow():
        for s in gs.get_ships():
            st = charge_state(s)
            if s.player == player and st and st >= 3 and not s.is_destroyed \
                    and not s.is_disengaged:
                hook = getattr(gs, "mds_fire_hook", None)
                d = hook(s) if hook is not None else ai_fire_direction(gs, s)
                fire(gs, dice, s.id, float(d))


def fire(gs, dice, ship_id: str, direction: float) -> Dict:
    """The shot along `direction`: every other ship whose stem lies within the
    swept template takes 8 lance shots (4+) past shields and every defence (an
    existing Brace saves), a stem under the centre hole is destroyed outright.
    The shot is the turn's fire: the fortress is held until its next turn."""
    from . import actions
    fort = gs.get_ship_by_id(ship_id)
    _set(gs, ship_id, None)
    f2 = gs.get_ship_by_id(ship_id)
    f2.special_rules = list(f2.special_rules) + [STUNNED]
    gs.update_ship(f2)
    seg = line(fort, direction)
    gs.report(f"{fort.name} fires its SUPER MEGA-DEATH SHOT ({direction % 360:.0f} deg)")
    out = {"destroyed": [], "hits": {}}
    for t in gs.get_ships():
        if t.id == fort.id or t.is_destroyed or t.is_disengaged or t.status == "reserve":
            continue
        where = in_shot(t, seg)
        if where == "centre":
            t = gs.get_ship_by_id(t.id)
            t.hits_remaining, t.status = 0, "destroyed"
            gs.update_ship(t)
            gs.report(f"  {t.name} is DESTROYED outright (the template's centre)")
            out["destroyed"].append(t.id)
        elif where == "template":
            rolls = dice.roll_d6(SHOTS, f"Super Mega-Death Shot vs {t.name} (8 lances, 4+)")
            hits = sum(1 for r in rolls if r >= 4)
            out["hits"][t.id] = hits
            gs.report(f"  {t.name}: {hits} hit(s) (ignore shields and defences)")
            if hits:
                actions.apply_hits(gs, dice, t.id, hits, 6, fort.id, bypass_hits=hits)
    return out


@_rec.logged("mds_disrupt", lambda r, A: (A["gs"], dict(ship=A["ship_id"])))
def disrupt(gs, dice, ship_id: str) -> Dict:
    """A capital ship touching a charging template disrupts it: 8 unbraceable
    lance shots past shields per charging fortress it touches; each of those
    takes D6 hits, can't move or shoot in its next turn and must recharge."""
    from .combat import apply_damage, resolve_catastrophic
    ship = gs.get_ship_by_id(ship_id)
    forts = [f for f, c in templates(gs) if touches(ship, c)]
    total = 0
    for f in forts:
        rolls = dice.roll_d6(SHOTS, f"{ship.name} disrupts {f.name}'s charge (8 lances, 4+)")
        total += sum(1 for r in rolls if r >= 4)
    gs.report(f"{ship.name} disrupts the charging shot: {total} hit(s) on it")
    if total:
        t = gs.get_ship_by_id(ship_id)
        apply_damage(t, total, dice, gs, target_braced=False, attacker_key=forts[0].id,
                     bypass_hits=total)
        t = gs.get_ship_by_id(ship_id)
        if t.hits_remaining <= 0 and t.status == "active":
            resolve_catastrophic(t, dice, gs)
    for f in forts:
        n = dice.roll_d6(1, f"{f.name} disrupted: D6 hits")[0]
        _set(gs, f.id, None)
        g = gs.get_ship_by_id(f.id)
        g.special_rules = [r for r in g.special_rules if r != STUNNED_NEXT] + [STUNNED_NEXT]
        gs.update_ship(g)
        gs.report(f"  {f.name} takes {n} hit(s), can't move or shoot next turn and must "
                  f"recharge")
        apply_damage(gs.get_ship_by_id(f.id), n, dice, gs, rolled_to_hit=False)
        g = gs.get_ship_by_id(f.id)
        if g.hits_remaining <= 0 and g.status == "active":
            resolve_catastrophic(g, dice, gs)
    return {"hits": total, "fortresses": [f.id for f in forts]}


def after_move(gs, dice, ship_id: str) -> None:
    """After a ship's move: escorts and ordnance touching a charging template
    go; a capital ship touching one may disrupt it (`gs.mds_disrupt_hook`,
    else the AI)."""
    if not templates(gs):
        return
    sweep(gs, dice)
    ship = gs.get_ship_by_id(ship_id)
    if ship is None or ship.ship_type in ("escort", "defense") or ship.status != "active" \
            or has_shot(ship):
        return
    if not any(touches(ship, c) for _f, c in templates(gs)):
        return
    hook = getattr(gs, "mds_disrupt_hook", None)
    want = hook(ship) if hook is not None else ai_disrupt_choice(gs, ship)
    if want:
        disrupt(gs, dice, ship_id)


# ── The AI (expected VP) ─────────────────────────────────────────────────────

def _lance_pmf() -> List[float]:
    from .ai_hazards import binomial_pmf
    return binomial_pmf(SHOTS, 0.5)


def shot_vp(gs, fort, direction: float) -> float:
    """Expected VP for the fortress's side of a shot fired now along
    `direction` at the ships as they stand: enemies' losses less our own
    (each ship's 8 lance shots as exact hull hits, `hits_vp`; the centre hole
    its whole loss, `lost_ship_vp`)."""
    from .ai_hazards import hits_vp, lost_ship_vp
    seg = line(fort, direction)
    pmf = _lance_pmf()
    v = 0.0
    for t in gs.get_ships():
        if t.id == fort.id or t.is_destroyed or t.is_disengaged or t.status == "reserve":
            continue
        where = in_shot(t, seg)
        if not where:
            continue
        val = lost_ship_vp(t, gs) if where == "centre" else sum(
            p * hits_vp(t, gs, k) for k, p in enumerate(pmf) if k)
        v += val if t.player != fort.player else -val
    return v


def best_direction(gs, fort) -> Tuple[float, float]:
    """(direction, value) of the shot worth most now, of `DIRECTIONS`."""
    best, best_d = None, 0.0
    for d in DIRECTIONS:
        v = shot_vp(gs, fort, float(d))
        if best is None or v > best + 1e-9:
            best, best_d = v, float(d)
    return best_d, best or 0.0


def ai_fire_direction(gs, fort) -> float:
    """It must fire: the direction worth most expected VP now (the prompt's
    "Auto")."""
    return best_direction(gs, fort)[0]


def cannon_vp(gs, fort) -> float:
    """One turn of the warp cannons at their best target now (`shot_vp`)."""
    from .ai_hazards import shot_vp as _w_vp
    from .combat import check_weapon_in_arc, check_weapon_in_range
    best = 0.0
    for w in fort.weapons:
        for t in gs.get_ships():
            if t.player == fort.player or t.is_destroyed or t.is_disengaged or t.status != "active":
                continue
            if check_weapon_in_arc(fort, w, t.x, t.y) and check_weapon_in_range(fort, w, t.x, t.y, t):
                best = max(best, _w_vp(fort, w, t, gs))
    return best


def ai_charge_choice(gs, fort) -> bool:
    """Begin charging when the best line now is worth more than the three
    turns of warp cannon fire it gives up (judgement, To do 33: the targets
    valued where they stand now, two turns before it fires; the moves it gives
    up and the chance of a disruption aren't counted)."""
    _d, v = best_direction(gs, fort)
    return v > 0 and v > 3 * cannon_vp(gs, fort)


def ai_disrupt_choice(gs, ship) -> bool:
    """Disrupt when the fortresses' best shot (its value to the other side, at
    the ships as they stand) and their D6 hits past shields are worth more
    than the 8 lance shots it takes for each fortress touched."""
    from .ai_hazards import hits_vp, binomial_pmf
    from .geometry import current_shields
    forts = [f for f, c in templates(gs) if touches(ship, c)]
    if not forts:
        return False
    gain = 0.0
    for f in forts:
        shot = max(0.0, best_direction(gs, f)[1])
        sh = current_shields(f, gs.get_blast_markers())
        d6 = sum(hits_vp(f, gs, n - sh) for n in range(1, 7) if n > sh) / 6.0
        gain += (shot + d6) if f.player != ship.player else -(shot + d6)
    pmf = binomial_pmf(SHOTS * len(forts), 0.5)
    cost = sum(p * hits_vp(ship, gs, k) for k, p in enumerate(pmf) if k)
    return gain > cost


def hazard_vp(ship, x: float, y: float, gs) -> float:
    """What ending a move at (x, y) touching a charging template risks (the
    move score's hazards): an escort is destroyed. (A capital ship touching
    one only gets the choice to disrupt.)"""
    if ship.ship_type != "escort":
        return 0.0
    tps = templates(gs)
    if not tps:
        return 0.0
    from types import SimpleNamespace
    at = SimpleNamespace(x=x, y=y, base_radius=ship.base_radius)
    if any(f.id != ship.id and touches(at, c) for f, c in tps):
        from .ai_hazards import lost_ship_vp
        return lost_ship_vp(ship, gs)
    return 0.0
