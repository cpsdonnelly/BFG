"""Ork clan bonuses and More Dakka (11_orks.md, "Clanz and Commanders"):

- More Dakka! (kustom upgrade): "Once per turn, the commander's vessel may
  re-roll the random firepower/strength of one of its weapons, taking the
  second result, even if it is worse."
- Bad Moons: "may reroll one equipped weapon's random firepower/strength each
  turn, taking the higher result. This bonus may be combined with More Dakka,
  but the same weapon may not be re-rolled more than once."
- Deathskulls: "may add +1 or -1 to any critical hit or hit-and-run raid
  result they suffer".
- Blood Axes: "+2 Ld while re-rolling command checks and while using Mob Rule"
  (Mob Rule isn't built).
- Snakebites: "+1 Assault point when scoring".

Readings (docs/RULINGS.md): the choices are made automatically, by expected
value: Bad Moons re-roll a roll below the dice's average (keeping the higher
roll can't hurt; the once a turn is kept for a low roll), More Dakka a roll
below the average when Bad Moons is spent or absent; Deathskulls take
whichever of -1 / 0 / +1 does least harm (the enemy's expected VP of the
result). The bonuses apply to the ships under the clan Boss's authority (his
own, and those given the "under a Boss's authority" clan option, within his
title's slots: `authority_errors`). Pure logic."""
from __future__ import annotations

from typing import List, Optional

USED_BM, USED_MD = "bad_moons_used:", "more_dakka_used:"


def _used(ship, prefix: str, turn: int) -> bool:
    return f"{prefix}{turn}" in (ship.special_rules or [])


def _mark(gs, ship, prefix: str) -> None:
    s = gs.get_ship_by_id(ship.id) if gs is not None else None
    for target in [t for t in (ship, s) if t is not None]:
        target.special_rules = [r for r in target.special_rules if not r.startswith(prefix)] \
            + [f"{prefix}{gs.turn_number}"]
    if s is not None:
        gs.update_ship(s)


def _average(text: str) -> float:
    """The exact mean of a dice value such as "D6+2" or "2D3"."""
    from .combat import _DICE_EXPR
    n, sides, add = _DICE_EXPR.match(text.replace(" ", "").upper()).groups()
    return int(n or 1) * (3.5 if sides == "6" else 2.0) + int(add or 0)


def reroll_random(attacker, weapon, rolled: int, dice, gs, label: str) -> int:
    """A random firepower / strength just rolled: Bad Moons, then More Dakka,
    may re-roll it (each once a turn, never the same weapon twice)."""
    if gs is None or not weapon.get("strength_dice"):
        return rolled
    from .combat import roll_dice_value
    rules = attacker.special_rules or []
    text = weapon["strength_dice"]
    avg = _average(text)
    if rolled >= avg:
        return rolled
    if "bad_moons" in rules and not _used(attacker, USED_BM, gs.turn_number):
        _mark(gs, attacker, USED_BM)
        again = roll_dice_value(text, dice, f"{label} (Bad Moons re-roll)")
        gs.add_log(f"  {attacker.name}: Bad Moons re-roll {rolled} -> {again}, "
                   f"keeps {max(rolled, again)}")
        return max(rolled, again)
    if "more_dakka" in rules and not _used(attacker, USED_MD, gs.turn_number):
        _mark(gs, attacker, USED_MD)
        again = roll_dice_value(text, dice, f"{label} (More Dakka! re-roll)")
        gs.add_log(f"  {attacker.name}: More Dakka! re-roll {rolled} -> {again}")
        return again
    return rolled


def deathskulls_crit(target, roll: int, gs) -> int:
    """The 2D6 critical result a Deathskulls ship suffers: -1 / 0 / +1,
    whichever is worth least to the enemy."""
    if "deathskulls" not in (target.special_rules or []) or gs is None:
        return roll
    from .hit_and_run import crit_roll_value
    from . import recorder
    owner = 3 - target.player
    best = recorder.decide(gs, target.player, "deathskulls_crit", lambda: min(
        (r for r in (roll - 1, roll, roll + 1) if 2 <= r <= 12),
        key=lambda r: (crit_roll_value(r, target, gs, owner), abs(r - roll))),
        _always=True, ship=target.id)
    if best != roll:
        gs.add_log(f"  {target.name} (Deathskulls): critical result {roll} -> {best}")
    return best


def deathskulls_raid(target, effective: int, gs) -> int:
    """A raid result a Deathskulls ship suffers: -1 / 0 / +1, the least harm."""
    if "deathskulls" not in (target.special_rules or []) or gs is None:
        return effective
    from .hit_and_run import raid_result_value
    owner = 3 - target.player

    def harm(e):
        return 0.0 if e <= 1 else raid_result_value(e, target, gs, owner)
    from . import recorder
    best = recorder.decide(gs, target.player, "deathskulls_raid", lambda: min(
        (effective - 1, effective, effective + 1),
        key=lambda e: (harm(e), e)), _always=True, ship=target.id)   # a tie: the lower
    if best != effective:
        gs.add_log(f"  {target.name} (Deathskulls): raid result {effective} -> {best}")
    return best


# ── Mob Rule ────────────────────────────────────────────────────────────────

MOB_FAILED = "mob_failed:"


def mob_ld(gs, ships) -> "int | None":
    """Mob Rule (11_orks.md): an Ork escort squadron with at least two ships
    left "may attempt a command check using its current number of members as
    its Ld value (max Ld8)" (Blood Axes +2 while using it; the usual modifiers
    still apply). None if it can't: not an Ork escort squadron of two or more,
    or it already failed a command check this turn."""
    ships = [s for s in ships if s.status == "active" and not s.is_disengaged]
    if len(ships) < 2 or any(s.ship_type != "escort" or s.faction != "orks" for s in ships):
        return None
    if gs is not None and any(f"{MOB_FAILED}{gs.turn_number}" in (s.special_rules or [])
                              for s in ships):
        return None
    ld = min(8, len(ships))
    if any("blood_axes" in (s.special_rules or []) for s in ships):
        ld += 2
    return ld


def mark_mob_failed(gs, ships) -> None:
    for s in ships:
        f = gs.get_ship_by_id(s.id)
        if f is not None:
            f.special_rules = [r for r in f.special_rules if not r.startswith(MOB_FAILED)] \
                + [f"{MOB_FAILED}{gs.turn_number}"]
            gs.update_ship(f)


# ── Clan authority (11_orks.md, Da Ork Clanz) ───────────────────────────────
# "A commander has direct authority over his own capital ship or escort
# squadron, plus up to one additional capital ship or escort squadron if he is
# a Big Boss, or up to two ... if he is a Mega Boss. ... no squadron can
# contain ships with different clan affiliations. A commander's re-rolls may
# not be used for any ships or squadrons with a different clan affiliation
# (commanders and ships without a clan are exempt from this restriction)."

def clan_of_upgrades(upgrades) -> Optional[str]:
    for u in upgrades or []:
        if u.startswith("Clan: "):
            return u[len("Clan: "):].split(" (")[0]
    return None


def authority_errors(rows: List[dict]) -> List[str]:
    """Fleet-builder checks: each clan's ships under authority within its
    Bosses' further slots; no squadron mixing clans."""
    from .booklet_options import AUTHORITY
    errors: List[str] = []

    def unit(i, r):
        return r.get("squadron_id") if r["entry"].ship_type == "escort" and \
            r.get("squadron_id") else f"#{i}"
    slots: dict = {}
    own_units: dict = {}
    for i, r in enumerate(rows):
        ups = r.get("upgrades", [])
        clan = clan_of_upgrades(ups)
        if clan and any(u.startswith("Clan: ") and AUTHORITY not in u and "Snakebites" not in u
                        for u in ups):
            slots[clan] = slots.get(clan, 0) + (1 if "Boss title: Big Boss" in ups else 0) \
                + (2 if "Boss title: Mega Boss" in ups else 0)
            own_units.setdefault(clan, set()).add(unit(i, r))
    under: dict = {}
    for i, r in enumerate(rows):
        for u in r.get("upgrades", []):
            if u.startswith("Clan: ") and AUTHORITY in u:
                clan = clan_of_upgrades([u])
                if unit(i, r) not in own_units.get(clan, set()):
                    under.setdefault(clan, set()).add(unit(i, r))
    for clan, units in sorted(under.items()):
        if len(units) > slots.get(clan, 0):
            errors.append(f"{clan}: {len(units)} ship(s) or squadron(s) under a Boss's further "
                          f"authority; its Bosses allow {slots.get(clan, 0)} (Big Boss 1, "
                          f"Mega Boss 2).")
    squads: dict = {}
    for r in rows:
        if r.get("squadron_id"):
            squads.setdefault(r["squadron_id"], set()).add(clan_of_upgrades(r.get("upgrades")))
    for sid, clans in sorted(squads.items()):
        if len(clans - {None}) > 1:
            errors.append(f"Squadron {sid} mixes clans ({', '.join(sorted(clans - {None}))}).")
    return errors


def clan_rule(ship) -> Optional[str]:
    for r in getattr(ship, "special_rules", None) or []:
        if r.startswith("clan:"):
            return r
    return None


def reroll_clan_blocked(flagship, ship) -> bool:
    """The commander's re-rolls don't reach a ship of another clan."""
    a, b = clan_rule(flagship), clan_rule(ship)
    return bool(a and b and a != b)

