"""Warmaster Abaddon's "You Have Failed Me for the Last Time..." (07_chaos.md):

"if his re-roll is used on a command check or Leadership test and the roll
fails a second time: aboard his own ship, it takes 1 point of damage;
otherwise, in his next shooting phase his ship must direct at least half its
gunnery and lance firepower at the offending ship or squadron (resolved as if
it were enemy). Survivors of his wrath gain +1Ld for the rest of the game,
once per ship or squadron. If the object of his wrath is not in range or fire
arc of any of his weapons, Abaddon will simply leave them to their fate: they
do not gain any bonus leadership and may no longer benefit from Abaddon's
re-rolls for the rest of the game."

Readings (docs/RULINGS.md, docs/OPEN_QUESTIONS.md): the failure is noticed
where the re-roll's result is known (`after_reroll`, with Strands of Fortune
first); his own ship's point of damage is applied like an automatic hit (past
shields, a Brace saves, criticals as usual); his wrath is resolved at the
start of his next shooting phase, each of his gunnery and lance weapons that
can bear on the offender (in arc and range of any of its ships) firing half
its firepower, rounded up, at it, the rest left for the phase; "not in range
or fire arc of any of his weapons" is checked then. Pure logic."""
from __future__ import annotations

from typing import List, Optional

from . import recorder as _rec

ABADDON = "abaddon"
PENDING = "_abaddon_reroll"              # transient: the ship his re-roll was used for
WRATH = "abaddon_wrath:"                 # on his ship: the offender's id
SURVIVOR = "abaddon_survivor"            # has had its +1 Ld
ABANDONED = "abaddon_abandoned"          # no more of his re-rolls


def abaddon_ship(gs, player: int):
    return next((s for s in gs.get_ships() if s.player == player
                 and ABADDON in (s.special_rules or []) and not s.is_destroyed), None)


def _group(gs, ship) -> List:
    """The offending ship, or its escort squadron."""
    if ship.ship_type == "escort" and ship.squadron_id:
        return [s for s in gs.get_ships() if s.squadron_id == ship.squadron_id
                and s.player == ship.player and not s.is_destroyed]
    return [ship]


# ── The re-roll ─────────────────────────────────────────────────────────────

def note_reroll(gs, flagship, ship) -> None:
    """A fleet commander re-roll was just spent (`TurnController.use_fleet_reroll`)."""
    gs.__dict__.pop(PENDING, None)
    if flagship is not None and ABADDON in (flagship.special_rules or []):
        gs.__dict__[PENDING] = (ship or flagship).id


def reroll_refused(gs, flagship, ship) -> bool:
    """The ship (or its squadron) was left to its fate: no more of his re-rolls."""
    if flagship is None or ship is None or ABADDON not in (flagship.special_rules or []):
        return False
    return ABANDONED in (ship.special_rules or [])


def after_reroll(gs, dice, ship, check: dict) -> dict:
    """After a re-rolled command check or Leadership test: Strands of Fortune,
    then, if it was Abaddon's re-roll and it failed again, his displeasure."""
    from .chaos_boons import strands_rescue
    check = strands_rescue(gs, ship, check)
    pending = gs.__dict__.pop(PENDING, None) if gs is not None else None
    if pending and not (check.get("passed") or check.get("success")):
        failed_me(gs, dice, pending)
    return check


def failed_me(gs, dice, ship_id: str) -> None:
    ship = gs.get_ship_by_id(ship_id)
    if ship is None:
        return
    lord = abaddon_ship(gs, ship.player)
    if lord is None:
        return
    if lord.id == ship.id:
        from .combat import apply_damage, resolve_catastrophic
        gs.report(f"You have failed me! Abaddon's wrath falls on his own crew: "
                  f"{ship.name} takes 1 damage")
        apply_damage(ship, 1, dice, gs, ignores_shields=True, rolled_to_hit=False,
                     target_braced=ship.special_order == "brace_for_impact",
                     attacker_key=lord.id)
        t = gs.get_ship_by_id(ship.id)
        if t.hits_remaining <= 0 and t.status == "active":
            resolve_catastrophic(t, dice, gs)
        return
    lord.special_rules = [r for r in lord.special_rules if r != f"{WRATH}{ship.id}"] \
        + [f"{WRATH}{ship.id}"]
    gs.update_ship(lord)
    gs.report(f"\"You have failed me for the last time...\": {lord.name} will turn its guns "
              f"on {ship.name} in its next shooting phase")


# ── His wrath ───────────────────────────────────────────────────────────────

def bearing(lord, w, group) -> bool:
    from .combat import check_weapon_in_arc, check_weapon_in_range
    return any(check_weapon_in_arc(lord, w, s.x, s.y)
               and check_weapon_in_range(lord, w, s.x, s.y, s) for s in group)


def shooting_start(gs, player: int, dice) -> None:
    """At the start of his shooting phase: the offenders he marked."""
    lord = abaddon_ship(gs, player)
    if lord is None:
        return
    pending = [r[len(WRATH):] for r in lord.special_rules if r.startswith(WRATH)]
    if not pending:
        return
    with _rec.flow():
        for oid in pending:
            wrath(gs, dice, lord.id, oid)


@_rec.logged("abaddon_wrath", lambda r, A: (A["gs"], dict(lord=A["lord_id"],
                                                          offender=A["offender_id"])))
def wrath(gs, dice, lord_id: str, offender_id: str) -> Optional[str]:
    """Resolve one offender: "fired", "abandoned" or None (gone)."""
    lord = gs.get_ship_by_id(lord_id)
    lord.special_rules = [r for r in lord.special_rules if r != f"{WRATH}{offender_id}"]
    gs.update_ship(lord)
    off = gs.get_ship_by_id(offender_id)
    if off is None or off.is_destroyed or off.is_disengaged or lord.status != "active":
        return None
    group = [s for s in _group(gs, off) if not s.is_disengaged]
    idxs = [i for i, w in enumerate(lord.weapons)
            if w.get("weapon_type") in ("battery", "lance")
            and i not in (lord.weapons_fired_indices or []) and bearing(lord, w, group)]
    if not idxs:
        for s in group:
            s = gs.get_ship_by_id(s.id)
            if ABANDONED not in s.special_rules:
                s.special_rules = list(s.special_rules) + [ABANDONED]
                gs.update_ship(s)
        gs.report(f"Abaddon leaves {off.name} to its fate: out of his guns' reach, it gets "
                  f"no more of his re-rolls")
        return "abandoned"
    gs.report(f"Abaddon's wrath: {lord.name} fires on {off.name}")
    from .actions import fire_weapons, _shoot_dist
    from .combat import weapon_fire_pool
    batteries, lances = {}, []
    for i in idxs:
        w = lord.weapons[i]
        lord = gs.get_ship_by_id(lord_id)
        pool, mode, _err = weapon_fire_pool(lord, w, i, _shoot_dist(lord, off), dice, gs)
        share = (pool + 1) // 2
        wr = dict(lord.weapons_remaining or {})
        wr[str(i)] = pool - share
        lord.weapons_remaining = wr
        if mode:
            lord.weapon_pool_mode = dict(lord.weapon_pool_mode or {}, **{str(i): mode})
        if pool - share <= 0 and i not in (lord.weapons_fired_indices or []):
            lord.weapons_fired_indices = list(lord.weapons_fired_indices or []) + [i]
        gs.update_ship(lord)
        if share <= 0:
            continue
        if w.get("weapon_type") == "battery":
            batteries.setdefault(w.get("crit_on", 6), []).append((i, share))
        else:
            lances.append((i, share))
    for _crit, shots in sorted(batteries.items()):
        if gs.get_ship_by_id(offender_id).is_destroyed:
            break
        fire_weapons(gs, dice, lord_id, offender_id, [i for i, _ in shots], False,
                     pools=[n for _, n in shots], tag="  ")
    for i, n in lances:
        if gs.get_ship_by_id(offender_id).is_destroyed:
            break
        fire_weapons(gs, dice, lord_id, offender_id, [i], False, pools=[n], tag="  ")
    for s in group:
        s = gs.get_ship_by_id(s.id)
        if s is None or s.is_destroyed or SURVIVOR in s.special_rules:
            continue
        s.special_rules = list(s.special_rules) + [SURVIVOR]
        s.leadership = min(10, s.leadership + 1)
        gs.update_ship(s)
        gs.report(f"  {s.name} survives Abaddon's wrath: +1 Ld for the rest of the game")
    return "fired"


# ── The AI ──────────────────────────────────────────────────────────────────

def wrath_cost(gs, ship) -> float:
    """Expected VP the fleet loses if Abaddon's re-roll for `ship` fails again:
    on his own ship 1 damage (`hits_vp`); otherwise half of each of his gunnery
    and lance weapons that bear on it now (`combat.expected_hits`, less its
    shields), valued as hits on it (interpolated between whole hits). Judgement
    (To do 33): the +1 Ld a survivor gains and the re-rolls an abandoned ship
    loses aren't counted. 0 when the re-roll isn't Abaddon's."""
    from .ai_hazards import hits_vp
    from .geometry import current_shields
    if gs is None or ship is None:
        return 0.0
    lord = abaddon_ship(gs, ship.player)
    if lord is None or not lord.rerolls_remaining:
        return 0.0
    if lord.id == ship.id:
        return hits_vp(lord, gs, 1)
    from .combat import expected_hits
    group = [s for s in _group(gs, ship) if not s.is_disengaged]
    hits = 0.0
    for w in lord.weapons:
        if w.get("weapon_type") not in ("battery", "lance") or not bearing(lord, w, group):
            continue
        half = dict(w, strength=((w.get("strength") or 0) + 1) // 2)
        half.pop("strength_dice", None)
        hits += expected_hits(lord, half, ship, gs)
    hull = max(0.0, hits - current_shields(ship, gs.get_blast_markers()))
    lo = int(hull)
    return (1 - (hull - lo)) * hits_vp(ship, gs, lo) + (hull - lo) * hits_vp(ship, gs, lo + 1)

