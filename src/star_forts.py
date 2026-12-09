"""The Ramilies Star Fort (Imperium p.87, 01_imperial-navy.md) and the Space
Marine Fortress-Monastery (Imperium p.145-147, 03_space-marines.md): stations
whose "weapons, hits, and defences are split into four quadrants (front / back
/ left / right of the station)".

Model: the station is deployed as one immobile record (the catalog entry,
rule `star_fort`); at the start of the game (`expand`) it becomes four
quadrant ships on the same base, each with the profile's hits, shields,
turrets and quadrant weapons, facing its own side (front, left, rear, right
of the station), and the original record becomes the basilica (rule
`sf_basilica`), which keeps the basilica weapons, can't be targeted and is
destroyed with the last quadrant. So each quadrant's damage, crippling (at 6
damage points of 12), criticals, damage control, special orders (the split
orders) and raids are its own as any ship's.

Readings (docs/RULINGS.md): a quadrant's weapons fire into its own quarter
(the front arc of the side it faces); an attack (and a raid or teleport) hits
the quadrant whose quarter holds the attacker's stem, ordnance the one whose
quarter holds the marker when it touches (`hidden_from`); a blast marker
touching the base counts against the quadrant on its side and the two
neighbours, never the opposite one; a quadrant at 0 hits is out of play (it
takes no more damage); the last one triggers the station's Catastrophic
Damage table. Pure logic; the engine calls these."""
from __future__ import annotations

import math
from typing import List, Optional

UNITS = ("Ramilies Star Fort", "Fortress-Monastery")
RULE = "star_fort"
QUAD = "sf_quadrant:"            # sf_quadrant:<station id>:<0-3>
BASILICA = "sf_basilica"
SIDES = ("front", "left", "rear", "right")
OFFSETS = (0.0, 90.0, 180.0, 270.0)     # left is +90 degrees (anticlockwise)
ROTATE_CW, ROTATE_ACW = "Rotates clockwise", "Rotates anticlockwise"


def quadrant_of(ship):
    """(station id, side index) of a quadrant ship, else None."""
    for r in getattr(ship, "special_rules", None) or []:
        if r.startswith(QUAD):
            _, sid, i = r.split(":")
            return sid, int(i)
    return None


def is_basilica(ship) -> bool:
    return BASILICA in (getattr(ship, "special_rules", None) or [])


def is_part(ship) -> bool:
    return is_basilica(ship) or quadrant_of(ship) is not None


def station_id(ship) -> Optional[str]:
    q = quadrant_of(ship)
    if q:
        return q[0]
    return ship.id if is_basilica(ship) else None


def _rel(heading: float, cx: float, cy: float, x: float, y: float) -> float:
    """The bearing of (x, y) from (cx, cy) relative to `heading`, -180..180."""
    a = math.degrees(math.atan2(y - cy, x - cx))
    return (a - heading + 180.0) % 360.0 - 180.0


def faces(quadrant, x: float, y: float) -> bool:
    """The point lies in the quadrant's own quarter (half-open: a bearing of
    exactly 45 degrees belongs to the next quadrant anticlockwise)."""
    if x == quadrant.x and y == quadrant.y:
        return quadrant_of(quadrant)[1] == 0
    r = _rel(quadrant.heading, quadrant.x, quadrant.y, x, y)
    return -45.0 <= r < 45.0


def hidden_from(target, x: float, y: float) -> bool:
    """A station part that an attack from (x, y) can't target: the basilica
    always; a quadrant whose quarter doesn't hold the attacker."""
    if is_basilica(target) or "ds_spectral" in (getattr(target, "special_rules", None) or []):
        return True                     # (a spectral daemonship: src/daemonships.py)
    return quadrant_of(target) is not None and not faces(target, x, y)


def marker_counts(quadrant, bm) -> bool:
    """A blast marker on the base counts against the quadrant on its side and
    the two neighbours, not the opposite quadrant."""
    return abs(_rel(quadrant.heading, quadrant.x, quadrant.y, bm.x, bm.y)) <= 135.0


def boarding_forbidden(attacker, target) -> bool:
    """"Cannot be boarded by ships, only by a space hulk": a station part may
    be boarded only by a space hulk, and only the quadrant on its side (never
    the basilica)."""
    if "ds_spectral" in (getattr(target, "special_rules", None) or []) or \
            "ds_spectral" in (getattr(attacker, "special_rules", None) or []):
        return True                     # a spectral daemonship can't be touched or touch
    if not is_part(target):
        return False
    if "space_hulk" not in (getattr(attacker, "special_rules", None) or []):
        return True
    return hidden_from(target, attacker.x, attacker.y)


# ── The split at the start of the game ──────────────────────────────────────

def expand(gs) -> None:
    """Each station record becomes four quadrants and its basilica."""
    new = []
    for sd in list(gs.ships):
        rules = sd.get("special_rules") or []
        if RULE not in rules or BASILICA in rules or sd.get("status") == "reserve" \
                or any(r.startswith(QUAD) for r in rules):
            continue
        quad_w = [dict(w) for w in sd.get("weapons", []) if w.get("sf_group") == "Quadrant"]
        bas_w = [dict(w) for w in sd.get("weapons", []) if w.get("sf_group") != "Quadrant"]
        pts = int(sd.get("points_value") or 0)
        share = [pts // 4 + (1 if i < pts % 4 else 0) for i in range(4)]
        for i, side in enumerate(SIDES):
            q = dict(sd)
            q.update(id=f"{sd['id']}~{side}", name=f"{sd['name']} ({side} quadrant)",
                     heading=((sd.get("heading") or 0.0) + OFFSETS[i]) % 360.0,
                     weapons=[dict(w) for w in quad_w], points_value=share[i],
                     special_rules=[r for r in rules if r not in (ROTATE_CW, ROTATE_ACW)]
                     + [f"{QUAD}{sd['id']}:{i}", "station_quadrant_crits"],
                     critical_damage=[], is_flagship=False, squadron_id="",
                     rerolls_remaining=0, own_rerolls=0)
            new.append(q)
        sd["weapons"] = bas_w
        sd["turrets"] = 0               # its turrets are the quadrants'
        # Re-rolls (Ramilies: "one free command re-roll"; both may buy three more,
        # "usable only by the fort itself unless a fleet commander is aboard"):
        # the basilica holds them for every part of the station; with the fleet
        # commander aboard they join his, for the whole fleet
        own = int(sd.get("own_rerolls") or 0)
        if "Ramilies" in (sd.get("ship_class") or "") and own == 0:
            own = 1
        if "fleet_commander" in rules or sd.get("is_flagship"):
            sd["rerolls_remaining"] = int(sd.get("rerolls_remaining") or 0) + own
            own = 0
        sd["own_rerolls"] = own
        sd["special_rules"] = list(rules) + [BASILICA]
        sd["points_value"] = 0
        sd["name"] = f"{sd['name']} (basilica)"
    for q in new:
        gs.ships.append(q)
    if new:
        gs.__dict__.pop("_stamp_memo", None)
        gs.add_log(f"Star fort(s) split into quadrants: {len(new)} quadrant(s)")


def parts(gs, sid: str):
    """(quadrants, basilica) of a station as ships."""
    quads, bas = [], None
    for s in gs.get_ships():
        if s.id == sid:
            bas = s
        q = quadrant_of(s)
        if q and q[0] == sid:
            quads.append(s)
    return quads, bas


# ── Movement: rotation ──────────────────────────────────────────────────────

def rotate(gs, player: int) -> None:
    """A rotating station "pivots exactly 45° at the start of each movement
    phase, always in the same direction" (chosen before the game, a ship
    option), even once destroyed."""
    for b in gs.get_ships():
        if b.player != player or not is_basilica(b):
            continue
        rules = b.special_rules or []
        step = 45.0 if ROTATE_ACW in rules else (-45.0 if ROTATE_CW in rules else 0.0)
        if not step:
            continue
        quads, _ = parts(gs, b.id)
        for s in [b] + quads:
            s.heading = (s.heading + step) % 360.0
            gs.update_ship(s)
        gs.add_log(f"{b.name.replace(' (basilica)', '')} rotates 45 degrees")


# ── Damage ──────────────────────────────────────────────────────────────────

def quadrant_lost(gs, dice, ship) -> str:
    """A quadrant reduced to 0 hits: out of play; the last one triggers the
    station's Catastrophic Damage table (`catastrophe`)."""
    ship.status, ship.hits_remaining = "destroyed", 0
    gs.update_ship(ship)
    gs.report(f"  {ship.name} is wrecked")
    sid = station_id(ship)
    quads, bas = parts(gs, sid)
    if bas is not None and all(q.hits_remaining <= 0 or q.status == "destroyed" for q in quads):
        bas.status, bas.hits_remaining = "destroyed", 0
        gs.update_ship(bas)
        catastrophe(gs, dice, bas)
    return "quadrant_destroyed"


def spread_damage(gs, dice, sid: str, n: int, skip: str = "") -> None:
    """Extra damage to every other quadrant of the station (Basilica Breached,
    Reactor Struck)."""
    quads, _ = parts(gs, sid)
    for q in quads:
        if q.id == skip or q.status != "active" or n <= 0:
            continue
        q.hits_remaining = max(0, q.hits_remaining - n)
        gs.update_ship(q)
        gs.report(f"    {q.name}: {n} extra damage")
        if q.hits_remaining <= 0:
            quadrant_lost(gs, dice, gs.get_ship_by_id(q.id))


def crit_extras(gs, dice, target, crit_type: str, extra: int) -> None:
    """The station-wide results of the quadrant critical hits table: 11
    Basilica Breached (every quadrant the same +D3; the basilica's weapons
    lost) and 12 Reactor Struck (every quadrant the same +D6, then roll again
    for the quadrant hit)."""
    sid = station_id(target)
    if sid is None:
        return
    if crit_type == "basilica_breached":
        spread_damage(gs, dice, sid, extra, skip=target.id)
        b = gs.get_ship_by_id(sid)
        if b is not None and b.weapons:
            b.weapons = []
            gs.update_ship(b)
            gs.report(f"    {b.name}: its weapons are lost")
    elif crit_type == "reactor_struck":
        spread_damage(gs, dice, sid, extra, skip=target.id)


def catastrophe(gs, dice, basilica) -> str:
    """The Star Fort / Fortress-Monastery Catastrophic Damage table (D6):
    1-2 Wrecked (an asteroid field over its base), 3 Structural Collapse (a
    15cm asteroid field), 4-5 Hyper-Plasma Meltdown (8 lance shots at every
    ship within 4D6cm, ordnance there removed, a solar flare from it; 2D6
    blast markers), 6 Warp Field Implosion (4 lance shots at every ship and
    ordnance marker within 4D6cm, a warp rift, everything else pulled 15cm
    towards it)."""
    from .models import Phenomenon, BlastMarker
    from .combat import apply_damage
    r = dice.roll_d6(1, f"{basilica.name}: Catastrophic Damage (D6)")[0]
    x, y = basilica.x, basilica.y
    name = basilica.name.replace(" (basilica)", "")

    def lances(n_shots, rng, ordnance_too):
        for s in gs.get_ships():
            if s.is_destroyed or s.is_disengaged or s.status == "reserve" or is_part(s):
                continue
            if math.hypot(s.x - x, s.y - y) - s.base_radius > rng:
                continue
            rolls = dice.roll_d6(n_shots, f"{name} catastrophe: {n_shots} lances vs {s.name}")
            hits = sum(1 for v in rolls if v >= 4)
            if hits:
                t = gs.get_ship_by_id(s.id)
                apply_damage(t, hits, dice, gs, attacker_key="", origin=(x, y))
                t = gs.get_ship_by_id(s.id)
                if t.hits_remaining <= 0 and t.status == "active":
                    from .combat import resolve_catastrophic
                    resolve_catastrophic(t, dice, gs)
        if ordnance_too is not None:
            gone = [o["id"] for o in gs.ordnance if math.hypot(o["x"] - x, o["y"] - y) <= rng]
            if ordnance_too == "remove":
                gs.ordnance = [o for o in gs.ordnance if o["id"] not in set(gone)]
            else:                                  # 4 lance shots: one hit (4+) removes it
                keep = []
                for o in gs.ordnance:
                    if o["id"] in gone and any(v >= 4 for v in dice.roll_d6(
                            4, f"{name} catastrophe: 4 lances vs ordnance")):
                        continue
                    keep.append(o)
                gs.ordnance = keep

    if r <= 2:
        gs.add_phenomenon(Phenomenon(id=f"{basilica.id}_wreck", phenomenon_type="asteroid_field",
                                     x=x, y=y, width=2 * basilica.base_radius,
                                     height=2 * basilica.base_radius))
        what = "wrecked (an asteroid field)"
    elif r == 3:
        gs.add_phenomenon(Phenomenon(id=f"{basilica.id}_collapse",
                                     phenomenon_type="asteroid_field", x=x, y=y,
                                     width=15.0, height=15.0))
        what = "structural collapse (a 15cm asteroid field)"
    elif r <= 5:
        rng = sum(dice.roll_d6(4, f"{name} meltdown range (4D6cm)"))
        lances(8, rng, "remove")
        from .celestial import solar_flare_at
        near = [s.id for s in gs.get_ships()
                if math.hypot(s.x - x, s.y - y) - s.base_radius <= rng or is_part(s)]
        solar_flare_at(gs, dice, x, y, skip=near)       # "everything else on the table"
        n = sum(dice.roll_d6(2, f"{name} meltdown: blast markers (2D6)"))
        for i in range(n):
            a = 2 * math.pi * i / max(1, n)
            gs.add_blast_marker(BlastMarker(id=f"{basilica.id}_melt_{i}",
                                            x=x + 2.0 * math.cos(a), y=y + 2.0 * math.sin(a),
                                            source="star_fort_meltdown"))
        what = f"hyper-plasma meltdown ({rng}cm)"
    else:
        rng = sum(dice.roll_d6(4, f"{name} implosion range (4D6cm)"))
        lances(4, rng, "shoot")
        from .space_hulks import warp_rift_at
        warp_rift_at(gs, dice, x, y, basilica.heading or 0.0, f"{basilica.id}_rift", name,
                     exclude=basilica.id)
        for s in gs.get_ships():
            if s.is_destroyed or s.is_disengaged or s.status == "reserve" or is_part(s) \
                    or "immobile" in s.special_rules:
                continue
            d = math.hypot(s.x - x, s.y - y)
            if d > 0:
                k = min(15.0, d) / d
                s.x, s.y = s.x + (x - s.x) * k, s.y + (y - s.y) * k
                gs.update_ship(s)
        for o in gs.ordnance:
            d = math.hypot(o["x"] - x, o["y"] - y)
            if d > 0:
                k = min(15.0, d) / d
                o["x"], o["y"] = o["x"] + (x - o["x"]) * k, o["y"] + (y - o["y"]) * k
        what = f"warp field implosion ({rng}cm; a warp rift)"
    gs.report(f"{name} is DESTROYED: {what} (rolled {r})")
    return what


def basilica_damage(gs, dice, basilica, hits: int, *args, **kwargs) -> dict:
    """Hits on the basilica go to the remaining quadrants (reading: one at a
    time round the quadrants still in play, front first)."""
    from .combat import apply_damage
    quads = [q for q in parts(gs, basilica.id)[0] if q.status == "active"]
    total = {"hull_hits": 0, "shield_hits": 0, "destroyed": False, "crits": []}
    if not quads:
        return total
    share = {q.id: 0 for q in quads}
    for i in range(max(0, hits)):
        share[quads[i % len(quads)].id] += 1
    gs.__dict__["_sf_spread"] = True          # the opponent's choice: no facing check
    try:
        for qid, n in share.items():
            if n:
                gs.report(f"  {n} hit(s) meant for the basilica fall on "
                          f"{gs.get_ship_by_id(qid).name}")
                r = apply_damage(gs.get_ship_by_id(qid), n, dice, gs, *args, **kwargs)
                total["hull_hits"] += r.get("hull_hits", 0)
                total["shield_hits"] += r.get("shield_hits", 0)
    finally:
        gs.__dict__.pop("_sf_spread", None)
    return total


# ── Massed turrets, launch limit ────────────────────────────────────────────

def neighbours(gs, quadrant) -> List:
    """The two quadrants next to this one (not crippled or wrecked)."""
    q = quadrant_of(quadrant)
    quads, _ = parts(gs, q[0])
    out = []
    for o in quads:
        oq = quadrant_of(o)
        if oq and (oq[1] - q[1]) % 4 in (1, 3) and o.status == "active" and not o.is_crippled:
            out.append(o)
    return out


# ── Docking (Imperium p.87 / p.147) ─────────────────────────────────────────
# "Friendly ships in base contact may halt as if in a gravity well, and may use
# Burn Retros to turn without a command check. A ship docked at one of the four
# inter-quadrant piers gains +4 dice for damage control, and every two complete
# turns fully docked without bracing may auto-reload ordnance without a command
# check" ("Allied ships cannot dock with a rotating fort"). Readings: a pier is
# where a boundary between two quadrants meets the base: a ship whose base the
# boundary line crosses is at that pier; "two complete turns" are counted at
# its player's end phases (a turn docked at a pier and not braced).
PIER_TURNS = "sf_pier_turns:"
PIER_DICE = 4


def dock_station(ship, ships=None):
    """The friendly, non-rotating station (its basilica) `ship` is in base
    contact with, or None."""
    if ships is None:
        from . import optional_rules as _o
        if _o._ships_source is None:
            return None
        ships = _o._ships_source()
    if is_part(ship) or getattr(ship, "status", "active") != "active":
        return None
    for b in ships:
        if not is_basilica(b) or b.player != ship.player or b.is_destroyed \
                or ROTATE_CW in b.special_rules or ROTATE_ACW in b.special_rules:
            continue
        if math.hypot(ship.x - b.x, ship.y - b.y) <= b.base_radius + ship.base_radius + 0.5:
            return b
    return None


def at_pier(ship, bas) -> bool:
    for k in (45.0, 135.0, 225.0, 315.0):
        a = math.radians((bas.heading or 0.0) + k)
        dx, dy = ship.x - bas.x, ship.y - bas.y
        along = dx * math.cos(a) + dy * math.sin(a)
        if along > 0 and abs(-dx * math.sin(a) + dy * math.cos(a)) <= ship.base_radius:
            return True
    return False


def pier_dice(gs, ship) -> int:
    b = dock_station(ship, gs.get_ships())
    return PIER_DICE if b is not None and at_pier(ship, b) else 0


def pier_reloads(gs, player: int) -> None:
    """The player's end phase: a turn docked at a pier, not braced, counts; every
    second one reloads its ordnance with no command check."""
    from .ordnance import reload_ship_ordnance
    for s in gs.get_ships():
        if s.player != player or s.is_destroyed or s.is_disengaged or is_part(s):
            continue
        b = dock_station(s, gs.get_ships())
        n = next((int(r[len(PIER_TURNS):]) for r in s.special_rules
                  if r.startswith(PIER_TURNS)), 0)
        if b is not None and at_pier(s, b) and s.special_order != "brace_for_impact":
            n += 1
        else:
            n = 0
        s.special_rules = [r for r in s.special_rules if not r.startswith(PIER_TURNS)] \
            + ([f"{PIER_TURNS}{n}"] if n else [])
        if n and n % 2 == 0:
            for line in reload_ship_ordnance(s):
                gs.add_log(line + f" (docked at {b.name})")
        gs.update_ship(s)


# ── The basilica under every quadrant's orders ──────────────────────────────
# "Basilica weapons act under every quadrant's special orders simultaneously
# (so they can be Locked On, Reloading, and Braced all at once); Brace for
# Impact still halves their firepower and strength as normal." It takes none
# of its own (scenarios.orders_forbidden).

def quadrant_orders(bas, ships=None) -> set:
    if ships is None:
        from . import optional_rules as _o
        if _o._ships_source is None:
            return set()
        ships = _o._ships_source()
    return {q.special_order for q in ships
            if (quadrant_of(q) or (None,))[0] == bas.id and not q.is_destroyed
            and q.special_order not in (None, "", "none")}


def under_order(ship, order: str, ships=None) -> bool:
    """The ship is on `order`, or is a basilica one of whose quadrants is."""
    if getattr(ship, "special_order", None) == order:
        return True
    return is_basilica(ship) and order in quadrant_orders(ship, ships)


PLANETS = ("planet_small", "planet_medium", "planet_large")


def orbit_lost(gs, player: int, dice) -> None:
    """Space Station Critical Hits, 8-9 Orbit Lost (Appendix 3, Rulebook p.62):
    "The station falls D6cm towards the planet's marker in each of its movement
    phases until either the damage is repaired or it hits the marker and is
    destroyed." Run at the start of `player`'s movement phase. Reading: it falls
    towards the nearest planet's centre, facing unchanged, and "hits the marker"
    when its base touches the planet; with no planet on the table it doesn't
    fall (docs/UNCONFIRMED_READINGS.md)."""
    planets = [p for p in gs.get_phenomena() if p.phenomenon_type in PLANETS]
    if not planets:
        return
    for s in gs.get_ships():
        if (s.player != player or s.is_destroyed or s.is_disengaged
                or not any(c.get("crit_type") == "orbit_lost" for c in s.critical_damage)):
            continue
        pl = min(planets, key=lambda p: (math.hypot(p.x - s.x, p.y - s.y), p.id))
        d = dice.roll_d6(1, f"{s.name}: Orbit Lost fall (D6cm)")[0]
        dist = math.hypot(pl.x - s.x, pl.y - s.y)
        gap = dist - pl.radius - s.base_radius
        if d >= gap:
            if dist > 0:
                k = max(0.0, dist - pl.radius - s.base_radius) / dist
                s.x += (pl.x - s.x) * k
                s.y += (pl.y - s.y) * k
            s.status = "destroyed"
            s.hits_remaining = 0
            gs.add_log(f"{s.name}: Orbit Lost, falls {d}cm onto the planet and is destroyed")
        else:
            s.x += (pl.x - s.x) * d / dist
            s.y += (pl.y - s.y) * d / dist
            gs.add_log(f"{s.name}: Orbit Lost, falls {d}cm towards the planet")
        gs.update_ship(s)
