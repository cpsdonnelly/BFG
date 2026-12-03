"""Terminus Est's Hives of Nurgle (Imperium p.51, 07_chaos.md): "the side
batteries (30cm FP14) work as macrobatteries; after the ship moves, you may
place one blast marker anywhere along its path per functioning hive (up to
2)."

Readings (docs/RULINGS.md): after any stage of its move, along that stage's
path, at most one marker per hive not silenced by a critical hit over its
whole move that turn; a human picks the spots ("Auto" is the AI's), the AI
places a marker where it is worth most expected VP: the enemy ships whose
bases it touches lose a shield against our fire next turn, our own ships the
same against the enemy's (`ai_hazards` fire-on estimates), only if positive.
Pure logic; the engine and the AI call these."""
from __future__ import annotations

import math
from typing import List, Optional, Tuple

from . import recorder as _rec

TAG = "hives_placed:"


def hives(ship) -> int:
    """Functioning hives: hive batteries not silenced by a critical hit."""
    from .combat import weapon_disabled_by_crit
    return sum(1 for w in (getattr(ship, "weapons", None) or [])
               if w.get("hive_of_nurgle") and not weapon_disabled_by_crit(ship, w))


def placed_this_turn(gs, ship) -> int:
    tag = f"{TAG}{gs.turn_number}:"
    return next((int(r[len(tag):]) for r in (ship.special_rules or []) if r.startswith(tag)), 0)


def candidates(path) -> List[Tuple[float, float]]:
    """Spots along a move's path, every 2cm (its ends included)."""
    pts = list(path or [])
    out = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / 2.0))
        out += [(x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n) for k in range(n)]
    if pts:
        out.append(pts[-1])
    return out


@_rec.logged("hive_markers", lambda r, A: (A["gs"], dict(ship=A["ship_id"],
                                                         spots=[list(p) for p in A["spots"]])))
def place(gs, ship_id: str, spots) -> int:
    """Blast markers at `spots` (at most the hives left this turn)."""
    from .models import BlastMarker
    s = gs.get_ship_by_id(ship_id)
    left = max(0, hives(s) - placed_this_turn(gs, s))
    spots = list(spots)[:left]
    for x, y in spots:
        gs.add_blast_marker(BlastMarker(id=f"hive_{gs.next_serial()}", x=x, y=y,
                                        source="hives_of_nurgle"))
    if spots:
        n = placed_this_turn(gs, s) + len(spots)
        tag = f"{TAG}{gs.turn_number}:"
        s.special_rules = [r for r in s.special_rules if not r.startswith(TAG)] + [f"{tag}{n}"]
        gs.update_ship(s)
        gs.report(f"{s.name}'s Hives of Nurgle spew {len(spots)} blast marker(s) along its path")
    return len(spots)


def after_move(gs, ship_id: str, path) -> None:
    """After a stage of the Terminus Est's move: its hives may place markers
    along that stage's path (`gs.hive_hook(ship, spots, left, best)` for a
    human, else `ai_spots`)."""
    s = gs.get_ship_by_id(ship_id)
    if s is None or not hives(s):
        return
    left = hives(s) - placed_this_turn(gs, s)
    if left <= 0:
        return
    spots = candidates(path)
    if not spots:
        return
    best = ai_spots(gs, s, spots, left)
    hook = getattr(gs, "hive_hook", None)
    chosen = hook(s, spots, left, best) if hook is not None else best
    if chosen:
        place(gs, ship_id, chosen)


# ── The AI (expected VP) ─────────────────────────────────────────────────────

def spot_vp(gs, ship, x: float, y: float) -> float:
    """Expected VP of a blast marker at (x, y) for the ship's side: each ship
    whose base it touches loses a shield against the other side's fire next
    turn (`_raw_fire_on`, `past_shields`, `hull_hits_vp`), enemies for us and
    our own ships against."""
    from .geometry import BLAST_MARKER_RADIUS_CM, current_shields
    from .ai_hazards import _raw_fire_on, past_shields, hull_hits_vp
    v = 0.0
    for t in gs.get_ships():
        if t.is_destroyed or t.is_disengaged or t.status != "active":
            continue
        if math.hypot(t.x - x, t.y - y) > BLAST_MARKER_RADIUS_CM + t.base_radius:
            continue
        sh = current_shields(t, gs.get_blast_markers())
        if sh <= 0:
            continue
        raw = _raw_fire_on(t, gs)
        extra = past_shields(raw, sh - 1) - past_shields(raw, sh)
        if extra <= 0:
            continue
        val = hull_hits_vp(t, gs, 0.0, extra)
        v += val if t.player != ship.player else -val
    return v


def ai_spots(gs, ship, spots, left: int) -> List[Tuple[float, float]]:
    """Up to `left` spots, best first, each worth more than nothing and at
    least a marker's width from the others chosen (judgement: two markers on
    one ship count once each, a second spot near the first isn't valued
    again)."""
    from .geometry import BLAST_MARKER_RADIUS_CM
    scored = sorted(((spot_vp(gs, ship, x, y), (x, y)) for x, y in spots),
                    key=lambda t: -t[0])
    out: List[Tuple[float, float]] = []
    for v, p in scored:
        if v <= 0 or len(out) >= left:
            break
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) >= 2 * BLAST_MARKER_RADIUS_CM for q in out):
            out.append(p)
    return out


def best_spot(gs, ship, spots) -> Optional[Tuple[float, float]]:
    got = ai_spots(gs, ship, spots, 1)
    return got[0] if got else None
