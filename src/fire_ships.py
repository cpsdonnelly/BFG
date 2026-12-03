"""Fire Ships (support assets, 06_support-assets.md): "May detonate
(non-braced) during its move: D3 Fire criticals on all ships within 3D6cm,
ignoring shields, removing ordnance in range; then destroyed (blast marker).
-1 Ld extra on All Ahead Full. If destroyed by damage, on a D6 of 6 it
detonates instead."

Readings (docs/RULINGS.md): it may detonate after any stage of its move (the
engine's moves are made in stages; a move can stop at any point first); one
3D6 for the range and one D3 for the Fire criticals of the detonation, the
range measured base edge to base edge (ordnance markers within the range of
its base); every ship in range, friend or foe; escorts take the Fire
criticals too (they burn as any ship). Pure logic; the engine and the AI call
these."""
from __future__ import annotations

import math

from . import recorder as _rec

RULE = "fire_ship"
DETONATED = "fire_ship_detonated"


def is_fire_ship(ship) -> bool:
    return RULE in (getattr(ship, "special_rules", None) or [])


def can_detonate(ship) -> bool:
    """Not braced, still in play."""
    return (is_fire_ship(ship) and ship.status == "active" and not ship.is_disengaged
            and ship.special_order != "brace_for_impact"
            and DETONATED not in (ship.special_rules or []))


@_rec.logged("fire_ship_detonate", lambda r, A: (A["gs"], dict(ship=A["ship_id"])))
def detonate(gs, dice, ship_id: str, log=None) -> dict:
    """The detonation: 3D6cm, D3 Fire criticals on every ship in range,
    ordnance in range removed, the fire ship destroyed (a blast marker)."""
    from .combat import add_fire_crits, replace_with_blast_marker
    fs = gs.get_ship_by_id(ship_id)
    if fs is None or DETONATED in (fs.special_rules or []):
        return {}
    fs.special_rules = list(fs.special_rules) + [DETONATED]
    gs.update_ship(fs)
    rng = sum(dice.roll_d6(3, f"{fs.name} detonates: range (3D6cm)"))
    n = (dice.roll_d6(1, f"{fs.name} detonates: Fire criticals (D3)")[0] + 1) // 2
    hit = []
    for s in gs.get_ships():
        if s.id == fs.id or s.is_destroyed or s.is_disengaged or s.status == "reserve":
            continue
        if math.hypot(s.x - fs.x, s.y - fs.y) - s.base_radius - fs.base_radius <= rng + 1e-9:
            add_fire_crits(gs.get_ship_by_id(s.id), n, gs)
            hit.append(s.name)
    gone = [o["id"] for o in gs.ordnance
            if math.hypot(o["x"] - fs.x, o["y"] - fs.y) - fs.base_radius <= rng + 1e-9]
    if gone:
        gs.ordnance = [o for o in gs.ordnance if o["id"] not in set(gone)]
    gs.report(f"{fs.name} DETONATES ({rng}cm): {n} Fire critical(s) on "
              + (", ".join(hit) if hit else "no ship") + (f"; {len(gone)} ordnance marker(s) "
                                                          f"removed" if gone else ""))
    replace_with_blast_marker(gs.get_ship_by_id(ship_id), gs)
    return {"range": rng, "fires": n, "ships": hit, "ordnance": len(gone)}


def destroyed_by_damage(gs, dice, ship) -> bool:
    """A fire ship destroyed by damage detonates instead on a D6 of 6.
    True if it did (it is then gone)."""
    if not is_fire_ship(ship) or DETONATED in (ship.special_rules or []):
        return False
    r = dice.roll_d6(1, f"{ship.name} destroyed: detonates on a 6")[0]
    if r < 6:
        return False
    gs.update_ship(ship)
    detonate(gs, dice, ship.id)
    return True


def after_move(gs, dice, ship_id: str) -> None:
    """After a stage of a fire ship's move: its player may detonate it (a
    human through `gs.fire_ship_hook`, else `ai_detonate`)."""
    s = gs.get_ship_by_id(ship_id)
    if s is None or not can_detonate(s):
        return
    hook = getattr(gs, "fire_ship_hook", None)
    want = hook(s) if hook is not None else ai_detonate(gs, s)
    if want:
        detonate(gs, dice, ship_id)


# ── The AI (expected VP) ─────────────────────────────────────────────────────

def detonation_vp(gs, fs, x: float = None, y: float = None) -> float:
    """Expected VP for the fire ship's side of a detonation at (x, y) (default
    where it stands): over 3D6cm (exact) and D3 Fire criticals, each ship's
    fires valued by `fire_value`, enemies for us and friends against, less
    the fire ship itself (`ship_value`)."""
    from .ai_hazards import fire_value, p_sum_at_least, ship_value
    x = fs.x if x is None else x
    y = fs.y if y is None else y
    v = 0.0
    for s in gs.get_ships():
        if s.id == fs.id or s.is_destroyed or s.is_disengaged or s.status == "reserve":
            continue
        d = math.hypot(s.x - x, s.y - y) - s.base_radius - fs.base_radius
        p = 1.0 if d <= 3 else (p_sum_at_least(3, math.ceil(d - 1e-9)) if d <= 18 else 0.0)
        if p <= 0:
            continue
        fires = sum(fire_value(s, gs, n) for n in (1, 2, 3)) / 3.0
        v += p * fires * (1 if s.player != fs.player else -1)
    return v - ship_value(fs, gs)


def ai_detonate(gs, fs) -> bool:
    """Detonate when it is worth more expected VP than keeping the ship
    (judgement, To do 33: a later, better detonation isn't weighed)."""
    return detonation_vp(gs, fs) > 0
