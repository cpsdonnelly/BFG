"""God-fleet boons not covered elsewhere (07_chaos.md):

- Infinite Fleet of Tzeentch, *Warp Beasts* (+25, up to two Mark-of-Tzeentch
  ships, daemonships too): "once per game, inflict an automatic D6 damage on
  one enemy within 15cm, ignoring shields and defences (braceable)".
- *Strands of Fortune* (+25 on a commander): "spend once to turn one failed
  re-roll for its own ship or squadron into an automatic success".
- Berzerker Fleet of Khorne, *The Berzerker Tide*: "any Mark-of-Khorne ship
  boarding may inflict D3 extra critical hits (then no special orders until
  end of its next turn); any Mark-of-Khorne ship with a launch bay within 20cm
  of an enemy ship or ordnance may launch up to D3 extra attack-craft markers
  (then cannot launch next turn)". Not built: the extra attack craft.

Readings (docs/RULINGS.md): Warp Beasts are let loose at the start of its
shooting phase (they don't stop its guns); Strands of Fortune are spent on
the first failed re-roll they can save; the Berzerker Tide applies to every
Mark-of-Khorne ship of a Berzerker Fleet (the fleet file's list) and its extra
crits are taken when the boarding action is won. Pure logic."""
from __future__ import annotations

import math
from typing import Optional

from . import recorder as _rec

WARP_BEASTS, BEASTS_USED = "warp_beasts", "warp_beasts_used"
STRANDS, STRANDS_USED = "strands_of_fortune", "strands_used"
BERZERKER = "berzerker_tide"
TIDE_NO_ORDERS = "tide_no_orders:"


# ── Warp Beasts ─────────────────────────────────────────────────────────────

def beast_targets(gs, ship):
    from .star_forts import hidden_from
    return [e for e in gs.get_ships() if e.player != ship.player and e.status == "active"
            and not e.is_disengaged and math.hypot(e.x - ship.x, e.y - ship.y)
            - e.base_radius - ship.base_radius <= 15.0 and not hidden_from(e, ship.x, ship.y)]


def beasts_ready(ship) -> bool:
    rules = getattr(ship, "special_rules", None) or []
    return WARP_BEASTS in rules and BEASTS_USED not in rules and ship.status == "active" \
        and "ds_spectral" not in rules


def shooting_start(gs, player: int, dice) -> None:
    """At the start of its shooting phase a ship with Warp Beasts may loose
    them (`gs.warp_beasts_hook(ship, targets, best)` for a human, else
    `ai_beast_target`)."""
    with _rec.flow():
        for s in gs.get_ships():
            if s.player != player or not beasts_ready(s):
                continue
            targets = beast_targets(gs, s)
            if not targets:
                continue
            best = ai_beast_target(gs, s, targets)
            hook = getattr(gs, "warp_beasts_hook", None)
            pick = hook(s, targets, best) if hook is not None else best
            if pick:
                loose_beasts(gs, dice, s.id, pick)


@_rec.logged("warp_beasts", lambda r, A: (A["gs"], dict(ship=A["ship_id"],
                                                        target=A["target_id"])))
def loose_beasts(gs, dice, ship_id: str, target_id: str) -> int:
    """D6 automatic damage past shields and every defence; a Brace saves."""
    from .combat import apply_damage, resolve_catastrophic
    s = gs.get_ship_by_id(ship_id)
    s.special_rules = list(s.special_rules) + [BEASTS_USED]
    gs.update_ship(s)
    t = gs.get_ship_by_id(target_id)
    n = dice.roll_d6(1, f"{s.name}'s Warp Beasts on {t.name} (D6 damage)")[0]
    gs.report(f"{s.name} looses its Warp Beasts on {t.name}: {n} hit(s)")
    gs.__dict__["_ignore_defences"] = True
    try:
        apply_damage(t, n, dice, gs, ignores_shields=True, rolled_to_hit=False,
                     target_braced=t.special_order == "brace_for_impact", attacker_key=s.id)
    finally:
        gs.__dict__.pop("_ignore_defences", None)
    t = gs.get_ship_by_id(target_id)
    if t.hits_remaining <= 0 and t.status == "active":
        resolve_catastrophic(t, dice, gs)
    return n


def ai_beast_target(gs, ship, targets) -> Optional[str]:
    """The enemy where D6 hull hits are worth most expected VP (exact over the
    D6, `hits_vp`). Judgement (To do 33): used at the first chance, no waiting
    for a better one."""
    from .ai_hazards import hits_vp
    best, best_v = None, 0.0
    for t in targets:
        v = sum(hits_vp(t, gs, k) for k in range(1, 7)) / 6.0
        if v > best_v + 1e-9:
            best, best_v = t.id, v
    return best


# ── Strands of Fortune ──────────────────────────────────────────────────────

def strands_rescue(gs, ship, check: dict) -> dict:
    """After a failed re-roll: the ship's (or its squadron's) Strands of
    Fortune, if unspent, turn it into a pass."""
    if gs is None or check.get("passed"):
        return check
    holder = None
    for s in gs.get_ships():
        rules = s.special_rules or []
        if STRANDS in rules and STRANDS_USED not in rules and s.player == ship.player and (
                s.id == ship.id or (ship.squadron_id and s.squadron_id == ship.squadron_id)):
            holder = s
            break
    if holder is None:
        return check
    holder.special_rules = list(holder.special_rules) + [STRANDS_USED]
    gs.update_ship(holder)
    gs.report(f"{holder.name}'s Strands of Fortune turn the failed re-roll into a success")
    return dict(check, passed=True, success=True, strands=True)


# ── The Berzerker Tide ──────────────────────────────────────────────────────

def tide_crits(gs, dice, attackers, target, won: bool) -> None:
    """After a boarding action a Mark-of-Khorne boarder of a Berzerker Fleet
    may inflict D3 extra critical hits on the ship boarded, and then takes no
    special orders until the end of its next turn (`gs.tide_hook(ship, target,
    best)` for a human; the AI: `ai_tide`). Reading: when the action is won."""
    from .combat import roll_critical_hit, resolve_catastrophic
    if not won or target.status != "active":
        return
    for a in attackers:
        if BERZERKER not in (a.special_rules or []):
            continue
        best = ai_tide(gs, a, target)
        hook = getattr(gs, "tide_hook", None)
        if not (hook(a, target, best) if hook is not None else best):
            continue
        n = (dice.roll_d6(1, f"{a.name} Berzerker Tide: extra criticals (D3)")[0] + 1) // 2
        gs.report(f"{a.name}'s Berzerker Tide: {n} extra critical hit(s) on {target.name}")
        t = gs.get_ship_by_id(target.id)
        for _ in range(n):
            if roll_critical_hit(t, dice, gs):
                gs.update_ship(t)
                resolve_catastrophic(gs.get_ship_by_id(t.id), dice, gs)
                break
        gs.update_ship(t)
        step = 1 if getattr(gs, "turn_system", "igougo") == "aa" else 2
        b = gs.get_ship_by_id(a.id)
        b.special_rules = [r for r in b.special_rules if not r.startswith(TIDE_NO_ORDERS)] \
            + [f"{TIDE_NO_ORDERS}{gs.turn_number + step}"]
        gs.update_ship(b)
        break                                   # one boarder's tide per action


def orders_blocked(gs, ship) -> Optional[str]:
    for r in getattr(ship, "special_rules", None) or []:
        if r.startswith(TIDE_NO_ORDERS) and gs.turn_number <= int(r[len(TIDE_NO_ORDERS):]):
            return "the Berzerker Tide: no special orders until the end of its next turn"
    return None


def ai_tide(gs, ship, target) -> bool:
    """Take the extra criticals when they are worth more than a turn of the
    ship's special orders (judgement: always, To do 33: the orders' value
    isn't computed)."""
    return True
