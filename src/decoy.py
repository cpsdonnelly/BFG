"""The Decoy (Secret Ploys 5) and the Adeptus Mechanicus Mimic Drive (Quest for
Knowledge 3): an extra ship the opponent is told is a capital ship, which really
has a conventional transport's characteristics and is worth 0 VP; it stays
hidden until it is fired upon or fires itself (bfgxr/rules/14_scenarios.md,
02_adeptus-mechanicus.md). Objective: the enemy fires at it with a capital ship.

Per-player visibility (owner, docs/TODO_DONE.md 15: "the AI knows only what its
player could see, never which ship is the decoy"): the rules engine always
works on the real ship (a transport); a *viewer* set per thread while a player's
AI deliberates (`view`) makes `GameState.get_ships()` / `get_ship_by_id()` show
that player an unrevealed enemy decoy as its disguise, a copy of the disguise
class's profile. Everything that changes the game (`actions.py`, the
catastrophic damage roll) runs with the viewer suspended (`true_view`), and a
disguised copy written back raises (`GameState.update_ship`), so a leak shows
at once instead of corrupting the game. The human-vs-human hidden mode waits
for online play."""
from __future__ import annotations

import contextlib
import functools
import threading
from typing import Dict, Optional

DECOY = "decoy"
AS = "decoy_as:"
REVEALED = "decoy_revealed"
PERCEIVED = "perceived_decoy"        # marks a disguised copy (never written back)

_local = threading.local()


def viewer() -> Optional[int]:
    return getattr(_local, "viewer", None)


@contextlib.contextmanager
def view(player: Optional[int]):
    """Inside it this thread sees the game as `player` does."""
    prev = viewer()
    _local.viewer = player
    try:
        yield
    finally:
        _local.viewer = prev


def true_view():
    return view(None)


def true_viewed(fn):
    """Run `fn` on the real ships (the rules engine's entry points)."""
    @functools.wraps(fn)
    def wrapper(*a, **kw):
        if viewer() is None:
            return fn(*a, **kw)
        with true_view():
            return fn(*a, **kw)
    return wrapper


def is_decoy(ship) -> bool:
    rules = ship.get("special_rules") if isinstance(ship, dict) else ship.special_rules
    return DECOY in (rules or [])


def hidden(ship) -> bool:
    rules = (ship.get("special_rules") if isinstance(ship, dict) else ship.special_rules) or []
    return DECOY in rules and REVEALED not in rules


def disguise_class(ship) -> str:
    rules = (ship.get("special_rules") if isinstance(ship, dict) else ship.special_rules) or []
    return next((r[len(AS):] for r in rules if r.startswith(AS)), "")


_PROFILE = ("ship_class", "faction", "ship_type", "base_size", "speed", "turn_angle",
            "shields_max", "armor_prow", "armor_side", "armor_rear", "turrets", "hits_max",
            "weapons", "special_rules", "points_value", "leadership_table", "upgrades")
_cache: Dict[str, dict] = {}


def _profile(cls: str) -> Optional[dict]:
    if cls not in _cache:
        from .ship_catalog import find_ship_class
        e = find_ship_class(cls)
        _cache[cls] = e.to_ship_dict(cls, 1) if e is not None else None
    return _cache[cls]


def disguised(d: dict) -> dict:
    """The decoy's dict as the enemy sees it: the disguise class's profile on
    the real ship's position, state and damage taken."""
    prof = _profile(disguise_class(d))
    if prof is None:
        return d
    out = dict(d)
    for k in _PROFILE:
        if k in prof:
            v = prof[k]
            out[k] = list(v) if isinstance(v, list) else v
    lost = max(0, (d.get("hits_max") or 0) - (d.get("hits_remaining") or 0))
    out["hits_remaining"] = max(0, out["hits_max"] - lost) if d.get("hits_remaining", 1) > 0 else 0
    out["special_rules"] = list(out.get("special_rules") or []) + [PERCEIVED]
    out["critical_damage"] = list(d.get("critical_damage") or [])
    return out


def perceive_dicts(ship_dicts):
    """`ship_dicts` as the current viewer sees them (the same list when no
    viewer or no hidden enemy decoy)."""
    v = viewer()
    if v is None:
        return None
    if not any(hidden(d) and d.get("player") != v for d in ship_dicts):
        return None
    return [disguised(d) if hidden(d) and d.get("player") != v else d for d in ship_dicts]


# --- the sub-plot ----------------------------------------------------------------------

TRANSPORT = "Conventional Transport"


def pick_disguise(faction: str) -> Optional[str]:
    """The capital ship it claims to be (judgement, also for a human until a
    dialog exists: the faction's cheapest cruiser, else its cheapest capital
    ship)."""
    from .ship_catalog import get_faction_ships
    from .convoy_narrative import _warship
    caps = [e for e in get_faction_ships(faction)
            if e.ship_type not in ("escort", "defense") and e.points_cost and e.speed > 0
            and _warship(e)]
    cruisers = [e for e in caps if e.ship_type == "cruiser"] or caps
    best = min(cruisers, key=lambda e: (e.points_cost, e.ship_class), default=None)
    return best.ship_class if best else None


def add_decoy(gs, player: int, sp: dict, logs) -> None:
    """Add the decoy: a conventional transport's characteristics (reading: not
    its transport capacity), 0 points, shown as the disguise class."""
    from .models import Ship
    from .ship_catalog import find_ship_class
    from .scenarios import _main_faction
    faction = _main_faction(gs, player) or "imperial_navy_gothic"
    cls = pick_disguise(faction)
    e = find_ship_class(TRANSPORT)
    if cls is None or e is None:
        logs.append(f"  no {faction} capital ship to disguise the decoy as")
        return
    sid = f"decoy_{player}"
    d = e.to_ship_dict(cls, player, ship_id=sid)
    d.update(x=0.0, y=0.0, heading=0.0, squadron_id="", points_value=0)
    d["special_rules"] = [r for r in d.get("special_rules") or []
                          if not r.startswith("transport")] + [DECOY, AS + cls]
    gs.add_ship(Ship.from_dict(d))
    sp["ship"] = sid
    sp["disguise"] = cls
    logs.append("  an extra ship joins the fleet (its identity is secret)")


def reveal(gs, ship_id: str, why: str) -> None:
    with true_view():
        s = gs.get_ship_by_id(ship_id)
        if s is None or not hidden(s):
            return
        s.special_rules = list(s.special_rules) + [REVEALED]
        gs.update_ship(s)
        gs.add_log(f"[Decoy] {s.name} is revealed as a decoy ({why}): a conventional transport")


def fired_upon(gs, attacker_id: str, target_id: str) -> None:
    """A shot at the decoy (or by it) reveals it; a capital ship firing at it
    meets the decoy's owner's objective."""
    with true_view():
        t = gs.get_ship_by_id(target_id) if target_id else None
        a = gs.get_ship_by_id(attacker_id) if attacker_id else None
        if t is not None and is_decoy(t) and a is not None and a.player != t.player:
            if a.ship_type not in ("escort", "defense") and "immobile" not in a.special_rules:
                from .subplots import all_for, _set
                for sp in all_for(gs, t.player):
                    if sp["key"] == "decoy" and sp.get("ship") == t.id and not sp.get("done"):
                        sp["done"] = True
                        _set(gs, t.player, sp)
            if hidden(t):
                reveal(gs, t.id, f"fired upon by {a.name}")
        if a is not None and hidden(a):
            reveal(gs, a.id, "it fired")


def ai_views(cls, extra=()):
    """Run each public method of an AI class (and `extra` ones the game flow
    calls) inside its player's view: the AI deliberates on what its player
    can see. Applied to AIPlayer and its subclasses."""
    def wrap(fn):
        @functools.wraps(fn)
        def wrapper(self, *a, **kw):
            p = getattr(self, "player", None)
            if viewer() == p:
                return fn(self, *a, **kw)
            with view(p):
                return fn(self, *a, **kw)
        return wrapper
    for name, fn in list(vars(cls).items()):
        if callable(fn) and not isinstance(fn, (staticmethod, classmethod, type)) \
                and (not name.startswith("_") or name in extra):
            setattr(cls, name, wrap(fn))
    return cls
