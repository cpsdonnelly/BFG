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

Readings (docs/RULINGS.md): the direction is chosen as the charge begins (the
template lies on the table while charging, so ships can touch it); the template
is swept along the 90cm line (every point within its radius of the line); the
charge is begun at the start of the fortress's turn and counts that turn, so it
charges in two of its turns and fires in the third, at the start of that
shooting phase; the fortress's own Brace isn't possible (no special orders),
the targets' existing Brace saves against the shot; ordnance and escorts are
checked when the charge begins, after every move and at the start of every
phase; a capital ship that ends a move touching the template may disrupt (its
controller's choice); the fortress's D6 hits are hits (shields first).
Not built: several fortresses combining the shot; Exterminatus.

State: the ship rule `mds:<stage>:<direction>` (stage 1-2 charging, 3 fires
this turn), `mds_stunned` (no move or fire this turn) and `mds_stunned_next`.
Pure logic; the engine and the AI call these."""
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


def charge_state(ship) -> Optional[Tuple[int, float]]:
    """(stage, direction) while charging or about to fire, else None."""
    for r in getattr(ship, "special_rules", None) or []:
        if r.startswith(TAG):
            _, st, d = r.split(":")
            return int(st), float(d)
    return None


def held(ship) -> bool:
    """No move and no fire: charging, firing this turn or stunned."""
    rules = getattr(ship, "special_rules", None) or []
    return STUNNED in rules or any(r.startswith(TAG) for r in rules)


def _set(gs, ship_id: str, stage: Optional[int], direction: float = 0.0) -> None:
    s = gs.get_ship_by_id(ship_id)
    rules = [r for r in s.special_rules if not r.startswith(TAG)]
    if stage:
        rules.append(f"{TAG}{stage}:{direction % 360:g}")
    s.special_rules = rules
    gs.update_ship(s)


def line(ship, direction: float) -> Tuple[float, float, float, float]:
    r = math.radians(direction)
    return ship.x, ship.y, ship.x + RANGE_CM * math.cos(r), ship.y + RANGE_CM * math.sin(r)


def _seg(px, py, seg) -> float:
    x0, y0, x1, y1 = seg
    dx, dy = x1 - x0, y1 - y0
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L))
    return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))


def _radii():
    from .geometry import (NOVA_CANNON_TEMPLATE_RADIUS_CM as TR,
                           NOVA_CANNON_CENTER_HOLE_RADIUS_CM as CR)
    return TR, CR


def in_shot(target, seg) -> str:
    """'centre' (destroyed outright), 'template' (8 lance shots) or ''."""
    tr, cr = _radii()
    d = _seg(target.x, target.y, seg)
    return "centre" if d <= cr + 1e-9 else ("template" if d <= tr + 1e-9 else "")


def touches(target, seg) -> bool:
    """A base touching the template."""
    return _seg(target.x, target.y, seg) <= _radii()[0] + target.base_radius + 1e-9


def templates(gs) -> List[Tuple[object, Tuple[float, float, float, float]]]:
    """[(fortress, its template line)] for every charging fortress (stages 1-2)."""
    if not any(r.startswith(TAG) for sd in gs.ships for r in sd.get("special_rules") or ()):
        return []
    out = []
    for s in gs.get_ships():
        st = charge_state(s)
        if st and st[0] < 3 and not s.is_destroyed and not s.is_disengaged:
            out.append((s, line(s, st[1])))
    return out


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
            _set(gs, s.id, min(3, st[0] + 1), st[1])
            gs.add_log(f"{s.name}: Super Mega-Death Shot "
                       + ("charging (second turn)" if st[0] == 1 else "fires this turn"))
            continue
        if STUNNED in rules or s.is_crippled or s.status != "active":
            continue
        hook = getattr(gs, "mds_charge_hook", None)
        d = hook(s) if hook is not None else ai_charge_choice(gs, s)
        if d is not None:
            begin_charge(gs, s.id, float(d))
    sweep(gs, dice)


@_rec.logged("mds_charge", lambda r, A: (A["gs"], dict(ship=A["ship_id"],
                                                       direction=A["direction"])))
def begin_charge(gs, ship_id: str, direction: float) -> bool:
    s = gs.get_ship_by_id(ship_id)
    if s is None or not has_shot(s) or s.is_crippled or held(s):
        return False
    _set(gs, ship_id, 1, direction)
    gs.report(f"{s.name} begins charging its Super Mega-Death Shot "
              f"({direction % 360:.0f} deg; 90cm)")
    return True


def sweep(gs, dice=None) -> None:
    """While charging, ordnance and escorts touching the template are
    destroyed (the escort's blast marker as a destroyed escort's)."""
    for fort, seg in templates(gs):
        tr, _cr = _radii()
        gone = [o for o in gs.ordnance if _seg(o["x"], o["y"], seg) <= tr + 1e-9]
        if gone:
            ids = {o["id"] for o in gone}
            gs.ordnance = [o for o in gs.ordnance if o["id"] not in ids]
            gs.report(f"{fort.name}'s charging shot destroys {len(gone)} ordnance marker(s)")
        for s in gs.get_ships():
            if s.ship_type == "escort" and s.status == "active" and not s.is_disengaged \
                    and touches(s, seg):
                from .combat import replace_with_blast_marker
                gs.report(f"{s.name} touches {fort.name}'s charging shot")
                replace_with_blast_marker(gs.get_ship_by_id(s.id), gs)


def shooting_start(gs, player: int, dice) -> None:
    """A fortress at stage 3 fires at the start of `player`'s shooting phase."""
    with _rec.flow():
        for s in gs.get_ships():
            st = charge_state(s)
            if s.player == player and st and st[0] >= 3 and not s.is_destroyed \
                    and not s.is_disengaged:
                fire(gs, dice, s.id)


def fire(gs, dice, ship_id: str) -> Dict:
    """The shot: every other ship whose stem lies within the swept template
    takes 8 lance shots (4+) past shields and every defence (an existing
    Brace saves), a stem under the centre hole is destroyed outright."""
    from . import actions
    fort = gs.get_ship_by_id(ship_id)
    st = charge_state(fort)
    _set(gs, ship_id, None)
    if st is None:
        return {}
    seg = line(fort, st[1])
    f2 = gs.get_ship_by_id(ship_id)              # the shot is this turn's fire: held
    f2.special_rules = list(f2.special_rules) + [STUNNED]   # until its next turn starts
    gs.update_ship(f2)
    gs.report(f"{fort.name} fires its SUPER MEGA-DEATH SHOT ({st[1] % 360:.0f} deg)")
    out = {"destroyed": [], "hits": {}}
    for t in gs.get_ships():
        if t.id == fort.id or t.is_destroyed or t.is_disengaged:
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
    forts = [f for f, seg in templates(gs) if touches(ship, seg)]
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
        g.special_rules = [r for r in g.special_rules if r not in (STUNNED_NEXT,)] + [STUNNED_NEXT]
        gs.update_ship(g)
        gs.report(f"  {f.name} takes {n} hit(s), can't move or shoot next turn and must "
                  f"recharge")
        apply_damage(gs.get_ship_by_id(f.id), n, dice, gs, rolled_to_hit=False)
        g = gs.get_ship_by_id(f.id)
        if g.hits_remaining <= 0 and g.status == "active":
            resolve_catastrophic(g, dice, gs)
    return {"hits": total, "fortresses": [f.id for f in forts]}


def after_move(gs, dice, ship_id: str) -> None:
    """After a ship's move: escorts and ordnance in the template go; a capital
    ship touching one may disrupt it (`gs.mds_disrupt_hook`, else the AI)."""
    if not templates(gs):
        return
    sweep(gs, dice)
    ship = gs.get_ship_by_id(ship_id)
    if ship is None or ship.ship_type == "escort" or ship.status != "active" \
            or ship.ship_type == "defense" or has_shot(ship):
        return
    if not any(touches(ship, seg) for _f, seg in templates(gs)):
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


def cannon_vp(gs, fort) -> float:
    """One turn of the warp cannons at their best target now (`shot_vp`)."""
    from .ai_hazards import shot_vp as _w_vp
    best = 0.0
    for w in fort.weapons:
        for t in gs.get_ships():
            if t.player == fort.player or t.is_destroyed or t.is_disengaged or t.status != "active":
                continue
            from .combat import check_weapon_in_arc, check_weapon_in_range
            if check_weapon_in_arc(fort, w, t.x, t.y) and check_weapon_in_range(fort, w, t.x, t.y, t):
                best = max(best, _w_vp(fort, w, t, gs))
    return best


def ai_charge_choice(gs, fort) -> Optional[float]:
    """Begin charging along the direction whose shot is worth most, when it is
    worth more than the three turns of warp cannon fire it gives up (judgement,
    To do 33: the targets valued where they stand now, not where they will be
    two turns on; the move it gives up isn't counted)."""
    best, best_d = 0.0, None
    for d in DIRECTIONS:
        v = shot_vp(gs, fort, float(d))
        if v > best + 1e-9:
            best, best_d = v, float(d)
    if best_d is None or best <= 3 * cannon_vp(gs, fort):
        return None
    return best_d


def ai_disrupt_choice(gs, ship) -> bool:
    """Disrupt when the shot it stops (its value to the other side, as aimed,
    at the ships as they stand) and the fortresses' D6 hits are worth more than
    the 8 lance shots it takes (each fortress touched)."""
    from .ai_hazards import hits_vp, binomial_pmf
    forts = [(f, seg) for f, seg in templates(gs) if touches(ship, seg)]
    if not forts:
        return False
    gain = 0.0
    for f, _seg_ in forts:
        st = charge_state(f)
        if f.player != ship.player:
            gain += max(0.0, shot_vp(gs, f, st[1]))
        else:
            gain -= max(0.0, shot_vp(gs, f, st[1]))
        from .geometry import current_shields
        sh = current_shields(f, gs.get_blast_markers())
        d6 = sum(hits_vp(f, gs, n - sh) for n in range(1, 7) if n > sh) / 6.0
        gain += d6 if f.player != ship.player else -d6
    pmf = binomial_pmf(SHOTS * len(forts), 0.5)
    cost = sum(p * hits_vp(ship, gs, k) for k, p in enumerate(pmf) if k)
    return gain > cost


def hazard_vp(ship, x: float, y: float, gs) -> float:
    """What ending a move at (x, y) near a charging template risks (the move
    score's hazards): an escort touching it is destroyed; a ship whose stem
    lies in the shot's path takes it when it fires (8 lance shots, the centre
    its loss), unless it disrupts, which costs its own 8 shots a fortress: the
    cheaper of the two (judgement: valued where it ends now)."""
    tps = templates(gs)
    if not tps:
        return 0.0
    from types import SimpleNamespace
    from .ai_hazards import hits_vp, lost_ship_vp, binomial_pmf
    at = SimpleNamespace(x=x, y=y, base_radius=ship.base_radius)
    touched = [(f, seg) for f, seg in tps if f.id != ship.id and touches(at, seg)]
    if not touched:
        return 0.0
    if ship.ship_type == "escort":
        return lost_ship_vp(ship, gs)
    shot = 0.0
    for f, seg in touched:
        where = in_shot(at, seg)
        if where == "centre":
            shot += lost_ship_vp(ship, gs)
        elif where == "template":
            shot += sum(p * hits_vp(ship, gs, k) for k, p in enumerate(_lance_pmf()) if k)
    if ship.ship_type == "defense":
        return shot
    pmf = binomial_pmf(SHOTS * len(touched), 0.5)
    disrupt_cost = sum(p * hits_vp(ship, gs, k) for k, p in enumerate(pmf) if k)
    return min(shot, disrupt_cost)
