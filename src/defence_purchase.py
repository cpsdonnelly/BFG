"""Planetary defences bought at deployment with rolled points (owner ruling
2026-12-02, C3 (c)): in Surprise Attack, Planetary Assault and Exterminatus
the defender "may spend an extra D6×10 points on planetary defences for every
500 points (or portion thereof) in their fleet". The roll is made at the
scenario's start, once the fleets are on the table, and the defender then buys
its defences (fleet files hold none of these points).

- `roll_points(gs, dice)`: one D6 per 500pts (or part) of the defender's fleet, x10.
- `choices(gs, left)`: the planetary defences it may buy (scenario_fleets:
  the Support Assets its faction may use and its own faction defences, kinds
  "defence" / "minefield", playable, immobile) that cost no more than `left`.
- `buy(gs, ship_class)`: adds one, paid from the rolled points.
- `run(gs, dice, choose)`: the whole step; choose(options, best, left) picks
  a class or None (done); best is `auto_pick`.
- `placements(gs)`: where the bought defences go (deployment.fixed placements):
  evenly round the planet, inside its gravity well (Support Assets: high orbit
  defences deploy "within the gravity well of a planet"; the spots: judgement).

`auto_pick` (the AI and the prompts' "Auto"; owner ruling 2026-12-02: which
defences to buy is a strategic choice beyond the tactical expected-VP values):
a random valid defence among those that still let the rest of the points be
spent as fully as possible, so the purchase ends on the largest total the
costs can reach, in a random mix (the game's seeded generator: replays stay
exact)."""
import math
from typing import Callable, List, Optional

SCENARIOS = ("surprise_attack", "planetary_assault", "exterminatus")
KEY = "bought_defences"


def applies(gs) -> bool:
    return getattr(gs, "scenario_mode", "") in SCENARIOS


def _defender(gs) -> int:
    from .scenarios import defender
    return defender(gs)


def roll_points(gs, dice) -> int:
    """D6 x 10 per 500pts (or portion thereof) of the defender's fleet."""
    pts = sum(int(s.points_value or 0) for s in gs.get_ships() if s.player == _defender(gs))
    n = max(1, -(-pts // 500)) if pts else 0
    if not n:
        return 0
    rolls = dice.roll_d6(n, f"Planetary defence points: {n}D6 x 10 ({pts}pts of fleet)")
    return 10 * sum(rolls)


def _faction(gs) -> str:
    from .scenarios import _main_faction
    return _main_faction(gs, _defender(gs)) or ""


def choices(gs, left: int) -> List:
    """Catalog entries the defender may buy with `left` points."""
    from .scenario_fleets import catalog_units, kind_of_class
    out = []
    for e in catalog_units(_faction(gs)):
        if not e.playable or "immobile" not in e.special_rules:
            continue
        if kind_of_class(e.ship_class, e.special_rules) not in ("defence", "minefield"):
            continue
        if 0 < e.points_cost <= left:
            out.append(e)
    return sorted(out, key=lambda e: (-e.points_cost, e.ship_class))


def _best_spend(costs, left: int) -> List[int]:
    """best[p]: the most points spendable out of p with these costs (each as
    often as wanted), for p = 0..left."""
    best = [0] * (left + 1)
    for p in range(1, left + 1):
        best[p] = max([best[p - c] + c for c in costs if c <= p] + [best[p - 1]])
    return best


def auto_pick(gs, left: int) -> Optional[str]:
    """A random defence among those that keep the most points spendable (see
    the module notes); None when nothing fits."""
    c = choices(gs, left)
    if not c:
        return None
    best = _best_spend(sorted({e.points_cost for e in c}), left)
    good = sorted(e.ship_class for e in c
                  if e.points_cost + best[left - e.points_cost] == best[left])
    from .rng import game_random
    return game_random(gs, "defences").choice(good)


def buy(gs, ship_class: str) -> Optional[str]:
    """Add one defence for the defender, paid from the rolled points; returns
    its id, or None if it can't be bought."""
    from .ship_catalog import find_ship_class
    from .models import Ship
    st = dict(gs.scenario_state or {})
    info = dict(st.get(KEY) or {"points": 0, "spent": 0, "ids": []})
    left = info["points"] - info["spent"]
    entry = find_ship_class(ship_class)
    if entry is None or entry.points_cost > left or \
            ship_class not in [e.ship_class for e in choices(gs, left)]:
        return None
    sid = f"defence_{len(info['ids'])}"
    d = entry.to_ship_dict(ship_class, _defender(gs), ship_id=sid)
    d.update(x=0.0, y=0.0, heading=90.0, squadron_id="")
    gs.add_ship(Ship.from_dict(d))
    info["spent"] += entry.points_cost
    info["ids"] = list(info["ids"]) + [sid]
    st[KEY] = info
    gs.scenario_state = st
    gs.add_log(f"[Defences] {ship_class} bought ({entry.points_cost}pts, "
               f"{info['points'] - info['spent']}pts left)")
    return sid


def run(gs, dice, choose: Callable) -> None:
    """Roll the points, then buy until the defender stops or nothing fits.
    choose(options [(label, class)], best class or None, left) -> class or None."""
    if not applies(gs):
        return
    pts = roll_points(gs, dice)
    st = dict(gs.scenario_state or {})
    st[KEY] = {"points": pts, "spent": 0, "ids": []}
    gs.scenario_state = st
    gs.add_log(f"[Defences] the defender rolls {pts}pts of planetary defences")
    while True:
        info = gs.scenario_state[KEY]
        left = info["points"] - info["spent"]
        opts = choices(gs, left)
        if not opts:
            return
        pick = choose([(f"{e.ship_class} ({e.points_cost}pts)", e.ship_class) for e in opts],
                      auto_pick(gs, left), left)
        if not pick or buy(gs, pick) is None:
            return


def _planet(gs):
    planets = [p for p in gs.get_phenomena() if str(p.phenomenon_type).startswith("planet")]
    return max(planets, key=lambda p: p.radius or 0) if planets else None


def placements(gs) -> dict:
    """{ship id: (x, y, heading)} for the bought defences: evenly round the
    planet, halfway out in its gravity well (judgement)."""
    ids = ((gs.scenario_state or {}).get(KEY) or {}).get("ids") or []
    pl = _planet(gs)
    if not ids or pl is None:
        return {}
    r = (pl.radius or 0) + 0.5 * max(0.0, pl.gravity_well_radius - (pl.radius or 0))
    out = {}
    for i, sid in enumerate(ids):
        a = 2 * math.pi * i / len(ids) + math.pi / 2
        x = min(max(2.0, pl.x + r * math.cos(a)), gs.table_width - 2.0)
        y = min(max(2.0, pl.y + r * math.sin(a)), gs.table_height - 2.0)
        out[sid] = (x, y, 90.0)
    return out
