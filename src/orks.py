"""Ork rules built for the owner's Ork fleet (11_orks.md, Xenos p.53-57):
kustom force fields, looted vessels and their own-goal on a failed
Leadership test. Pure logic."""
from typing import Dict, List

KILLKANNON = {"name": "Prow Killkannon", "weapon_type": "battery", "range_cm": 30,
              "strength": 6, "arcs": ["front"], "hits_on": 4, "crit_on": 4}
ORK_RULES = ["ere_we_go", "ork_crew", "ork_turrets"]


# ── Kustom force fields ────────────────────────────────────────────────────────
# "replaces one of the ship's shields (losing a point of shield strength) with
# +D3 shields, rolled randomly each game turn when the ship first comes under
# attack or would otherwise need its shields". Reading: rolled at the start of
# each game turn for every ship that has one (the same chance, rolled up front).

def force_field_bonus(ship) -> int:
    for r in getattr(ship, "special_rules", None) or []:
        if r.startswith("kff:"):
            return int(r.split(":")[1])
    return 0


def roll_force_fields(gs, dice) -> List[str]:
    """A fresh D3 for every ship with a kustom force field."""
    out = []
    for s in gs.get_ships():
        if "kustom_force_field" not in s.special_rules or s.status != "active":
            continue
        n = dice.roll_d3(f"{s.name} kustom force field (+D3 shields)")
        s.special_rules = [r for r in s.special_rules if not r.startswith("kff:")] + [f"kff:{n}"]
        gs.update_ship(s)
        out.append(f"{s.name}: kustom force field +{n} shields this game turn")
    for line in out:
        gs.add_log(line)
    return out


# ── Looted vessels ─────────────────────────────────────────────────────────────

def loot(ship: Dict) -> Dict:
    """Turn a stored ship dict taken as an Ork fleet's reserve into a looted
    vessel: an Ork vessel for Leadership (Orks table), orders, boarding and
    turrets; lances become zzapp gunz (same profile), attack craft fighta-
    bommerz / assault boats, a nova cannon a killkannon (30cm FP6 front)."""
    ship = dict(ship)
    weapons = []
    for w in ship.get("weapons", []):
        w = dict(w)
        if w.get("weapon_type") == "lance":
            w.update(hits_on=5, zzapp=True)
            w["name"] = w["name"].replace("Lances", "Zzapp Gunz").replace("Lance", "Zzapp Gunz")
        elif w.get("weapon_type") == "nova_cannon":
            w = dict(KILLKANNON)
        elif w.get("weapon_type") == "launch_bay":
            w["craft_types"] = ["fighta_bommer", "assault_boat"]
            w["craft_speeds"] = {"fighta_bommer": 25, "assault_boat": 30}
            w["craft_speed"] = 30
        weapons.append(w)
    ship["weapons"] = weapons
    rules = [r for r in ship.get("special_rules", []) if r not in ORK_RULES]
    ship["special_rules"] = rules + ORK_RULES + ["looted"]
    ship["leadership_table"] = "Orks"
    ship["faction"] = "orks"
    return ship


def looted_errors(rows: List[Dict]) -> List[str]:
    """Looted vessels: cruisers only (from the Navy, Chaos or Tau lists), and
    "any normal upgrades shown in their profile (except nova cannons)"."""
    errs = []
    for r in rows:
        if not (r.get("list") or "").startswith("reserve:"):
            continue
        e = r["entry"]
        if e.ship_type != "cruiser":
            errs.append(f"{e.ship_class}: Ork fleets take only cruisers as looted vessels.")
        d = e.to_ship_dict(name="", player=0, upgrades=r.get("upgrades", []))
        base = {w.get("weapon_type") for w in e.weapons}
        if any(w.get("weapon_type") == "nova_cannon" for w in d["weapons"]) \
                and "nova_cannon" not in base:
            errs.append(f"{e.ship_class}: a looted vessel can't take a nova cannon upgrade.")
    return errs


def own_goal(ship, dice, gs) -> bool:
    """A looted vessel that fails a Leadership test: a D6, on 1-3 the Orks
    damage their own ship (1 hit, no saves). True if it took the hit."""
    if "looted" not in (getattr(ship, "special_rules", None) or []) or gs is None:
        return False
    r = dice.roll_d6(1, f"{ship.name} (looted) failed a Leadership test: 1-3 the Orks damage it")[0]
    if r > 3:
        return False
    fresh = gs.get_ship_by_id(ship.id) or ship
    gs.add_log(f"{ship.name}: the Orks damage their own looted ship (1 hit)")
    # "no saves of any kind", but a hit like any other: its critical check (owner)
    from .combat import apply_damage
    apply_damage(fresh, 1, dice, gs, ignores_shields=True, rolled_to_hit=False)
    fresh = gs.get_ship_by_id(ship.id) or fresh
    ship.hits_remaining = fresh.hits_remaining
    if fresh.hits_remaining <= 0:
        from .actions import resolve_kill
        resolve_kill(gs, dice, fresh.id)
    return True



def grabbin_klaws_hold(gs, dice, attackers, target) -> bool:
    """Grabbin' Klaws (Xenos p.55): after a boarding roll as the attacker that
    failed to destroy the defender (the Ork ship not destroyed itself), 2D6:
    both 4+ and the ships are locked together as a drawn combat until the end
    of the next turn (the next boarding in the attacker's end phase rolls
    again or lets go). Several attackers with klaws roll 1D6 per set; two 4+
    lock them all. Crippled ships can't use them. Returns whether they hold."""
    t = gs.get_ship_by_id(target.id)
    if t is None or t.is_destroyed or t.status in ("drifting_hulk", "burning_hulk"):
        return False
    klaws = [gs.get_ship_by_id(a.id) for a in attackers]
    klaws = [a for a in klaws if a is not None and "grabbin_klaws" in a.special_rules
             and not a.is_destroyed and not a.is_crippled]
    if not klaws:
        return False
    n = 2 if len(klaws) == 1 else len(klaws)
    rolls = dice.roll_d6(n, f"Grabbin' klaws: {', '.join(a.name for a in klaws)} "
                            f"(two 4+ to hold on)")
    held = sum(1 for r in rolls if r >= 4) >= 2
    gs.add_log(f"  Grabbin' klaws {rolls}: " + (f"{t.name} is held fast until the end of the "
                                                f"next turn" if held else "no grip"))
    return held


def magno_stop(gs, ship, result, choose=None):
    """Magno-Tracktor Beams (Xenos p.55): when the ship moves into base
    contact with an enemy vessel it may stop all movement there (ignoring
    minimum speed); if it does it must declare a boarding action against that
    ship. Crippled vessels can't use them. Cuts the validated move `result`
    (path, final position and heading, distance) at the first enemy base the
    path touches, when `choose(ship, target)` agrees (default: the boarding's expected VP,
    less the fire given up, above 0: `ai_hazards.boarding_gain`), and returns the
    target, else None. The caller declares the boarding after the move."""
    import math
    from .geometry import BASE_CONTACT_MARGIN_CM
    if hasattr(result, "magno_target"):          # a recorded move: the decision stands
        return gs.get_ship_by_id(result.magno_target) if result.magno_target else None
    if ("magno_tracktor" not in ship.special_rules or ship.is_crippled
            or not getattr(gs, "rule_boarding", False) or ship.has_boarded
            or len(result.path or []) < 2):
        return None
    enemies = [s for s in gs.get_ships() if s.player != ship.player
               and not s.is_destroyed and not s.is_disengaged
               and s.status not in ("drifting_hulk", "burning_hulk", "destroyed")]
    pts = [tuple(p[:2]) for p in result.path]
    walked = 0.0
    best = None                                  # (distance walked, enemy, point, heading)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg < 1e-9:
            continue
        for e in enemies:
            reach = ship.base_radius + e.base_radius + BASE_CONTACT_MARGIN_CM
            if math.hypot(x0 - e.x, y0 - e.y) <= reach:
                continue                         # already touching: not moved "into" it
            dx, dy = (x1 - x0) / seg, (y1 - y0) / seg
            fx, fy = x0 - e.x, y0 - e.y
            b = fx * dx + fy * dy
            disc = b * b - (fx * fx + fy * fy - reach * reach)
            if disc < 0:
                continue
            t = -b - math.sqrt(disc)
            if 0 <= t <= seg and (best is None or walked + t < best[0]):
                best = (walked + t, e, (x0 + dx * t, y0 + dy * t),
                        math.degrees(math.atan2(dy, dx)) % 360.0, (x0, y0, t))
        if best is not None:
            break                                # the first contact along the path
        walked += seg
    if best is None:
        return None
    dist, target, point, heading, _seg = best
    if choose is None:
        from .ai_hazards import boarding_gain
        choose = lambda s, t: boarding_gain(s, t, gs) > 0
    if not choose(ship, target):
        result.magno_target = None               # kept in the record (replays)
        return None
    result.magno_target = target.id
    # cut the path at the contact point
    keep, acc = [pts[0]], 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if acc + seg >= dist - 1e-9:
            break
        keep.append((x1, y1))
        acc += seg
    keep.append(point)
    result.path = keep
    result.final_x, result.final_y = point
    result.final_heading = heading
    result.total_distance = dist
    result.turns_used = min(result.turns_used, max(0, len(keep) - 2))
    gs.add_log(f"{ship.name}'s magno-tracktor beam locks on {target.name}: it stops "
               f"and must board")
    return target
