"""Minefields (Support Assets, Rulebook p.67; owner rulings 2026-12-02,
docs/RULINGS.md "minefields").

A minefield is a phenomenon of type "asteroid_field" tagged "minefield" (its
owner "mf_owner:<player>" and the mines it makes "mf_kind:mine|phage|deathseed"),
so every asteroid-field rule applies to it as it is: line of sight, torpedoes,
attack craft, firing inside it, the navigation test for ships moving through or
touching it (shields stop that damage), firing on it.

On top of that, in its owner's ordnance phase (`ordnance_phase`, before
ordnance moves: the owner's ruling 1, new mines move that same phase):
  - each enemy ship inside the field (its base touching it) is detected on a
    5+ and hit by a mine at once: a normal mine attack, turrets included
    (ruling 2), shields ignored;
  - each enemy ship outside it within 30cm of an edge is detected on a 5+, and
    the owner may place a mine touching the field's edge (the AI at the point
    nearest the ship, ruling 4);
  - +1 against ships on All Ahead Full, -1 against escorts and ships on Burn
    Retros, -1 while any blast marker touches the field (ruling 7);
  - a ship with a negative energy veil is never detected (Xenos p.45).
In each end phase D6 blast markers touching each field are removed, on top of
normal removal (`end_phase_markers`). A minefield scores no VP (ruling 6).
Readings: "within 30cm of an edge" from the ship's centre; the end-phase D6
is rolled with the end phase's dice."""
import math
from typing import List, Optional, Tuple

from .geometry import BLAST_MARKER_RADIUS_CM

MINEFIELD = "minefield"
DETECT_NEED = 5
DETECT_RANGE = 30.0
MINE_MARKER_HALF = 1.0          # a 20mm marker: its centre 1cm out from the edge


def is_minefield(p) -> bool:
    return MINEFIELD in (getattr(p, "special_rules", None) or [])


def _tag(p, key: str, default=None):
    for r in getattr(p, "special_rules", None) or []:
        if r.startswith(key + ":"):
            return r.split(":", 1)[1]
    return default


def owner_of(p) -> int:
    return int(_tag(p, "mf_owner", 0) or 0)


def kind_of(p) -> str:
    """The mines it makes: "mine", "phage" (Tyranid Spore Field) or
    "deathseed" (Necron Deathseed Minefield)."""
    return _tag(p, "mf_kind", "mine")


def minefields(gs, owner: Optional[int] = None) -> list:
    return [p for p in gs.get_phenomena() if is_minefield(p)
            and (owner is None or owner_of(p) == owner)]


def _half(p) -> Tuple[float, float]:
    return (p.width or 0) / 2.0, (p.height or 0) / 2.0


def touches(p, ship) -> bool:
    """The ship's base touches or overlaps the field (it is "inside" it)."""
    hw, hh = _half(p)
    r = ship.base_radius
    return abs(ship.x - p.x) <= hw + r and abs(ship.y - p.y) <= hh + r


def distance_to_edge(p, x: float, y: float) -> float:
    """From a point outside the field to its nearest edge (0 inside)."""
    hw, hh = _half(p)
    dx = max(0.0, abs(x - p.x) - hw)
    dy = max(0.0, abs(y - p.y) - hh)
    return math.hypot(dx, dy)


def edge_point(p, x: float, y: float) -> Tuple[float, float]:
    """The point on the field's edge nearest (x, y), moved out by half a mine
    marker so the marker touches the edge."""
    hw, hh = _half(p)
    cx = min(max(x, p.x - hw), p.x + hw)
    cy = min(max(y, p.y - hh), p.y + hh)
    if abs(cx - x) < 1e-9 and abs(cy - y) < 1e-9:       # (x, y) inside: nearest side
        gaps = [(hw - (x - p.x), (1, 0)), (hw + (x - p.x), (-1, 0)),
                (hh - (y - p.y), (0, 1)), (hh + (y - p.y), (0, -1))]
        _g, (ux, uy) = min(gaps)
        cx = p.x + ux * hw if ux else x
        cy = p.y + uy * hh if uy else y
        return cx + ux * MINE_MARKER_HALF, cy + uy * MINE_MARKER_HALF
    d = math.hypot(x - cx, y - cy)
    return cx + (x - cx) / d * MINE_MARKER_HALF, cy + (y - cy) / d * MINE_MARKER_HALF


def blast_touching(gs, p) -> bool:
    """Any blast marker touching the field."""
    hw, hh = _half(p)
    for bm in gs.get_blast_markers():
        r = BLAST_MARKER_RADIUS_CM
        if abs(bm.x - p.x) <= hw + r and abs(bm.y - p.y) <= hh + r:
            return True
    return False


def detect_modifier(gs, p, ship) -> int:
    mod = 0
    order = ship.special_order or ""
    if order == "all_ahead_full":
        mod += 1
    if ship.ship_type == "escort":
        mod -= 1
    if order == "burn_retros":
        mod -= 1
    if blast_touching(gs, p):
        mod -= 1
    return mod


def _mine_marker(gs, p, x: float, y: float, kind: str, tag: str):
    from .models import OrdnanceMarker, OrdnanceType
    rules = ["phage"] if kind == "phage" else (["deathseed"] if kind == "deathseed" else [])
    return OrdnanceMarker(id=tag, ordnance_type=OrdnanceType.MINE_FIELD.value,
                          owner_player=owner_of(p), launched_by=p.id, x=x, y=y, heading=0.0,
                          strength=1, speed=10, launched_turn=gs.turn_number,
                          special_rules=rules)


def ordnance_phase(gs, dice, owner: int, place_hook=None) -> List[str]:
    """The owner's ordnance phase, before ordnance moves: every minefield of
    `owner` tries to detect each enemy ship (see the module notes).
    place_hook(owner, ship, field) -> bool: whether to place a mine for a
    detected ship outside the field (None: always, the AI's choice).
    Returns log lines (also added to the game log)."""
    from .ordnance import resolve_mine_contact
    logs: List[str] = []
    fields = minefields(gs, owner)
    if not fields:
        return logs
    if dice is None:
        from .dice import DiceRoller
        dice = DiceRoller(mode="auto")
    n = sum(1 for o in gs.ordnance if str(o.get("id", "")).startswith("mf_mine_"))
    for p in fields:
        for s0 in gs.get_ships():
            ship = gs.get_ship_by_id(s0.id)
            if ship is None or ship.player == owner or ship.is_destroyed or ship.is_disengaged \
                    or "negative_energy_veil" in (ship.special_rules or []):
                continue
            inside = touches(p, ship)
            if not inside and distance_to_edge(p, ship.x, ship.y) > DETECT_RANGE:
                continue
            mod = detect_modifier(gs, p, ship)
            roll = dice.roll_d6(1, f"Minefield detection vs {ship.name} "
                                   f"({DETECT_NEED}+, {mod:+d})")[0]
            if roll + mod < DETECT_NEED:
                continue
            if inside:
                line = f"[Minefield] {ship.name} is detected inside the minefield: a mine hits it"
                logs.append(line)
                gs.add_log(line)
                marker = _mine_marker(gs, p, ship.x, ship.y, kind_of(p), f"mf_hit_{n}")
                resolve_mine_contact(marker, ship, dice, gs, gs.get_ships())
                from .actions import resolve_kill
                resolve_kill(gs, dice, ship.id)
                continue
            if place_hook is not None and not place_hook(owner, ship, p):
                continue
            x, y = edge_point(p, ship.x, ship.y)
            gs.add_ordnance(_mine_marker(gs, p, x, y, kind_of(p), f"mf_mine_{n}"))
            n += 1
            line = f"[Minefield] {ship.name} is detected: a mine is placed at the minefield's edge"
            logs.append(line)
            gs.add_log(line)
    return logs


def end_phase_markers(gs, dice) -> List[str]:
    """Each end phase: D6 blast markers touching each minefield are removed
    (in addition to the normal removal)."""
    logs: List[str] = []
    for p in minefields(gs):
        hw, hh = _half(p)
        r = BLAST_MARKER_RADIUS_CM
        on = [bm for bm in gs.get_blast_markers()
              if abs(bm.x - p.x) <= hw + r and abs(bm.y - p.y) <= hh + r]
        if not on:
            continue
        k = dice.roll_d6(1, "Minefield: blast markers cleared (D6)")[0]
        gone = {bm.id for bm in on[:k]}
        gs.blast_markers = [b for b in gs.blast_markers if b.get("id") not in gone]
        line = f"[Minefield] {len(gone)} blast marker(s) cleared from the minefield"
        logs.append(line)
        gs.add_log(line)
    return logs


# ── Deployment: minefields placed, orbital mines laid ─────────────────────────

FEATURE_RANGE = 15.0
SPOT_STEP = 5.0


def _rect_gap(ax, ay, ahw, ahh, bx, by, bhw, bhh) -> float:
    """Gap between two axis-aligned rectangles (0 when they touch or overlap)."""
    dx = max(0.0, abs(ax - bx) - ahw - bhw)
    dy = max(0.0, abs(ay - by) - ahh - bhh)
    return math.hypot(dx, dy)


def _rect_circle_gap(cx, cy, hw, hh, px, py, r) -> float:
    dx = max(0.0, abs(px - cx) - hw)
    dy = max(0.0, abs(py - cy) - hh)
    return math.hypot(dx, dy) - r


def _is_planet(p) -> bool:
    return str(p.phenomenon_type).startswith("planet") or p.phenomenon_type == "moon"


def spot_ok(gs, cx: float, cy: float, w: float, h: float) -> bool:
    """A minefield of w x h centred here: on the table, clear of every other
    phenomenon (reading: no overlap), with an edge within 15cm of a tabletop
    feature (any phenomenon, planets included). Owner ruling (2026-12-02): "at
    least one edge within 15cm of any tabletop feature (rather than in the
    gravity well of a planet)" contrasts it with orbital mines; a minefield
    may lie inside a gravity well."""
    hw, hh = w / 2.0, h / 2.0
    if cx - hw < 0 or cy - hh < 0 or cx + hw > gs.table_width or cy + hh > gs.table_height:
        return False
    near = False
    for p in gs.get_phenomena():
        if _is_planet(p) and (p.radius or 0) > 0:
            gap = _rect_circle_gap(cx, cy, hw, hh, p.x, p.y, p.radius)
            if gap < 0:
                return False                       # on the planet itself
        else:
            gap = _rect_gap(cx, cy, hw, hh, p.x, p.y, (p.width or 0) / 2.0, (p.height or 0) / 2.0)
            if gap <= 0:
                return False
        near = near or gap <= FEATURE_RANGE
    return near


def candidate_spots(gs, w: float, h: float) -> List[Tuple[float, float]]:
    out = []
    y = h / 2.0
    while y <= gs.table_height - h / 2.0 + 1e-9:
        x = w / 2.0
        while x <= gs.table_width - w / 2.0 + 1e-9:
            if spot_ok(gs, x, y, w, h):
                out.append((round(x, 2), round(y, 2)))
            x += SPOT_STEP
        y += SPOT_STEP
    return out


def objective_point(gs, player: int) -> Optional[Tuple[float, float]]:
    """What the minefield's owner defends (owner ruling 5): the scenario's
    planet (or craftworld), its space station, or the Domination objective
    nearest its own deployment zone; None when the game has no objective."""
    mode = getattr(gs, "scenario_mode", "")
    if mode == "domination":
        objs = (gs.scenario_state or {}).get("objectives") or []
        if objs:
            own = _zone_centre(gs, player)
            return tuple(min(objs, key=lambda o: math.hypot(o[0] - own[0], o[1] - own[1]))
                         if own else objs[0])
    if mode == "space_assault":
        st = next((s for s in gs.get_ships() if s.ship_class.startswith("Space Station")), None)
        if st is not None:
            return (st.x, st.y)
    from .scenarios import SCENARIOS
    if mode in SCENARIOS:
        planets = [p for p in gs.get_phenomena() if _is_planet(p)]
        if planets:
            p = max(planets, key=lambda q: q.radius or 0)
            return (p.x, p.y)
    return None


def _zone_centre(gs, player: int) -> Optional[Tuple[float, float]]:
    from .scenarios import deployment_zones
    from .deployment import get_default_zones
    zones = deployment_zones(gs) or get_default_zones(gs.table_width, gs.table_height)
    z = next((z for z in zones if z.player == player), None)
    if z is None:
        return None
    return ((z.x_min + z.x_max) / 2.0, (z.y_min + z.y_max) / 2.0)


def ranked_spots(gs, player: int, w: float, h: float) -> List[Tuple[float, float]]:
    """The candidate spots, best first for the AI (owner ruling 5): between the
    objective and the enemy's deployment zone, nearest the middle of that line
    (no objective: its own zone stands in, reading, for a fleet given one)."""
    spots = candidate_spots(gs, w, h)
    a = objective_point(gs, player) or _zone_centre(gs, player)
    b = _zone_centre(gs, 3 - player)
    if not spots or a is None or b is None:
        return spots
    ax, ay = a
    bx, by = b
    L2 = (bx - ax) ** 2 + (by - ay) ** 2 or 1.0

    def score(pt):
        t = max(0.0, min(1.0, ((pt[0] - ax) * (bx - ax) + (pt[1] - ay) * (by - ay)) / L2))
        px, py = ax + t * (bx - ax), ay + t * (by - ay)
        return (math.hypot(pt[0] - px, pt[1] - py) + abs(t - 0.5) * math.sqrt(L2) * 0.25,
                pt)
    return sorted(spots, key=score)


def deploy_mine_units(gs, dice, choose=None) -> List[str]:
    """At deployment, before the ships are placed: each minefield unit becomes
    a minefield (D3x5 by D3x5cm, rolled now) at a spot its owner picks
    (choose(player, name, options [(label, (x, y))], best) -> (x, y); None:
    the AI's, `ranked_spots`); each orbital mine unit becomes a mine marker in a
    planet's gravity well, active at once, between its objective and the
    enemy's deployment zone as far as the well allows (`orbital_mine_spots`,
    owner ruling). The units leave the ship list."""
    from .models import Phenomenon, OrdnanceMarker, OrdnanceType
    logs: List[str] = []
    if dice is None:
        from .dice import DiceRoller
        dice = DiceRoller(mode="auto")
    units = [s for s in gs.get_ships() if "minefield_area" in (s.special_rules or [])
             or "orbital_mine" in (s.special_rules or [])]
    if not units:
        return logs
    gone = set()
    n_field = len(minefields(gs))
    mines_by_player = {}
    for s in units:
        kind = _tag(s, "mf_kind", "mine")
        gone.add(s.id)
        if "orbital_mine" in s.special_rules:
            mines_by_player.setdefault(s.player, []).append(
                (kind, "ods_antibodies" in s.special_rules, int(s.points_value or 0)))
            continue
        a, b = dice.roll_d3(f"{s.name}: width (D3 x 5cm)"), dice.roll_d3(
            f"{s.name}: length (D3 x 5cm)")
        w, h = 5.0 * a, 5.0 * b
        spots = ranked_spots(gs, s.player, w, h)
        if not spots:
            logs.append(f"[Minefield] {s.name}: no legal place for a {w:g}x{h:g}cm minefield "
                        f"(an edge within 15cm of a tabletop feature)")
            continue
        best = spots[0]
        spot = best
        if choose is not None:
            opts = [(f"({x:g}, {y:g})", (x, y)) for x, y in spots[:12]]
            spot = tuple(choose(s.player, s.name, opts, best) or best)
        gs.add_phenomenon(Phenomenon(
            id=f"minefield_{n_field}", phenomenon_type="asteroid_field", x=spot[0], y=spot[1],
            width=w, height=h, special_rules=[MINEFIELD, f"mf_owner:{s.player}",
                                             f"mf_kind:{kind}"]))
        n_field += 1
        logs.append(f"[Minefield] player {s.player}'s {s.name} ({w:g}x{h:g}cm) placed at "
                    f"({spot[0]:g}, {spot[1]:g})")
    planets = [p for p in gs.get_phenomena() if _is_planet(p) and (p.radius or 0) > 0]
    laid = dict(getattr(gs, "orbital_mines_laid", None) or {})
    for player, kinds in sorted(mines_by_player.items()):
        if not planets:
            logs.append(f"[Orbital mines] player {player}: no planet on the table, so its "
                        f"{len(kinds)} orbital mine(s) can't be laid")
            continue
        spots = orbital_mine_spots(gs, player, len(kinds), planets)
        rec = dict(laid.get(str(player)) or {"n": 0, "vp": 0})
        for i, (kind, antibody, pts) in enumerate(kinds):
            mx, my = spots[i]
            vp = pts or ORBITAL_MINE_VP
            rules = ["orbital_mine_vp", f"om_vp:{vp}"]
            mid = f"om_{player}_{rec['n'] + i}"
            if antibody:
                # Orbital Defence Spores as Tyranid Antibodies (Xenos p.117):
                # an antibody squadron (multi-role fighter / assault boat,
                # 15cm), launched by no ship, outside the launch limit
                from .ordnance import craft_stats
                o_type, speed, resilient = craft_stats("antibody", [])
                gs.add_ordnance(OrdnanceMarker(
                    id=mid, ordnance_type=o_type, owner_player=player, launched_by="",
                    x=mx, y=my, heading=0.0, strength=1, speed=speed, launched_turn=0,
                    resilient_save=resilient,
                    special_rules=rules + ["tyranid", "antibody", "no_launch_limit"]))
                continue
            rules += (["phage"] if kind == "phage" else
                      ["deathseed"] if kind == "deathseed" else [])
            gs.add_ordnance(OrdnanceMarker(
                id=mid, ordnance_type=OrdnanceType.MINE_FIELD.value,
                owner_player=player, launched_by="", x=mx, y=my, heading=0.0, strength=1,
                speed=10, launched_turn=0, special_rules=rules))
        rec = {"n": rec["n"] + len(kinds), "vp": rec["vp"] + sum(
            (pts or ORBITAL_MINE_VP) for _k, _a, pts in kinds)}
        laid[str(player)] = rec
        logs.append(f"[Orbital mines] player {player}: {len(kinds)} laid in the gravity well"
                    + (f" ({sum(1 for k in kinds if k[1])} as antibodies)"
                       if any(k[1] for k in kinds) else ""))
    gs.orbital_mines_laid = laid
    gs.ships = [sd for sd in gs.ships if sd["id"] not in gone]
    for line in logs:
        gs.add_log(line)
    return logs


MINE_SPACING = 4.0        # orbital mines 4cm apart, centre to centre (a 20mm marker; reading)
MINE_GRID = 1.0


def orbital_mine_spots(gs, player: int, n: int, planets) -> List[Tuple[float, float]]:
    """Where `player`'s n orbital mines go (owner ruling 2026-12-02: "placed
    between an objective and the enemy deployment zone if possible")."""
    return well_spots(gs, player, n, planets, MINE_SPACING, MINE_MARKER_HALF)


def well_spots(gs, player: int, n: int, planets, spacing: float,
               clearance: float) -> List[Tuple[float, float]]:
    """n points inside a planet's gravity well (`clearance` off the planet, on
    the table), nearest the line from `player`'s objective (else its own
    deployment zone) to the enemy's zone, nearest its middle on ties, at least
    `spacing` apart (owner rulings: orbital mines and high orbit defences go
    between the objective and the enemy deployment zone). If the well lacks
    room, the rest double up on the spots found."""
    MINE_MARKER_HALF_ = clearance
    a = objective_point(gs, player) or _zone_centre(gs, player)
    b = _zone_centre(gs, 3 - player)
    pts = []
    for pl in planets:
        rw, rp = pl.gravity_well_radius, (pl.radius or 0)
        k = int(rw // MINE_GRID) + 1
        for i in range(-k, k + 1):
            for j in range(-k, k + 1):
                x, y = pl.x + i * MINE_GRID, pl.y + j * MINE_GRID
                d = math.hypot(x - pl.x, y - pl.y)
                if rp + MINE_MARKER_HALF_ < d <= rw and 0 < x < gs.table_width \
                        and 0 < y < gs.table_height:
                    pts.append((x, y))
    if not pts:
        return []
    if a is None or b is None:
        a = b = (gs.table_width / 2.0, gs.table_height / 2.0)
    ax, ay = a
    bx, by = b
    L2 = (bx - ax) ** 2 + (by - ay) ** 2

    def score(pt):
        if L2 <= 0:
            return (math.hypot(pt[0] - ax, pt[1] - ay), pt)
        t = max(0.0, min(1.0, ((pt[0] - ax) * (bx - ax) + (pt[1] - ay) * (by - ay)) / L2))
        px, py = ax + t * (bx - ax), ay + t * (by - ay)
        return (round(math.hypot(pt[0] - px, pt[1] - py), 6), round(abs(t - 0.5), 6), pt)
    ranked = sorted(pts, key=score)
    out: List[Tuple[float, float]] = []
    for pt in ranked:
        if all(math.hypot(pt[0] - q[0], pt[1] - q[1]) >= spacing for q in out):
            out.append(pt)
            if len(out) == n:
                break
    while len(out) < n:                 # no room left at the spacing: double up
        out.append(out[len(out) % max(1, len(out))])
    return out


# Scenarios that place their defences by their own rules (Destroy the Docks,
# Line Breaker, Space Assault); elsewhere high orbit defences deploy in a
# planet's gravity well (Support Assets; Planet Strike says so too)
OWN_DEFENCE_PLACEMENT = ("destroy_docks", "line_breaker", "space_assault")


def defence_placements(gs) -> dict:
    """{ship id: (x, y, heading)} for each player's high orbit defences
    (immobile stations, platforms, fortresses, the Tormentor...): inside a
    planet's gravity well, between the objective and the enemy's deployment
    zone (owner ruling, `well_spots`), their bases not overlapping (reading:
    centres their two radii and 0.5cm apart). None in the scenarios that place
    defences their own way, nor without a planet (they deploy normally)."""
    from .scenario_fleets import kind_of_class
    if getattr(gs, "scenario_mode", "") in OWN_DEFENCE_PLACEMENT:
        return {}
    planets = [p for p in gs.get_phenomena() if _is_planet(p) and (p.radius or 0) > 0]
    if not planets:
        return {}
    out = {}
    for player in (1, 2):
        defs = [s for s in gs.get_ships() if s.player == player and s.status != "reserve"
                and "immobile" in (s.special_rules or [])
                and kind_of_class(s.ship_class, s.special_rules) == "defence"]
        if not defs:
            continue
        r = max(s.base_radius for s in defs)
        spots = well_spots(gs, player, len(defs), planets, 2 * r + 0.5, r)
        for s, (x, y) in zip(sorted(defs, key=lambda q: q.id), spots):
            out[s.id] = (x, y, 90.0)
    return out


ORBITAL_MINE_VP = 5


def orbital_mine_vp(gs, player: int) -> int:
    """VP `player` scores for the enemy's orbital mines removed (Rulebook p.67:
    "Mines purchased as defences will award an opponent victory points when
    the markers are removed, regardless of whether the mines were detonated or
    destroyed"): each its cost (an orbital mine 5; Orbital Defence Spores as
    antibodies 10, reading), the value laid less the value still on the table."""
    rec = (getattr(gs, "orbital_mines_laid", None) or {}).get(str(3 - player)) or {}
    laid = int(rec.get("vp", 0)) if isinstance(rec, dict) else ORBITAL_MINE_VP * int(rec)
    left = 0
    for o in gs.ordnance:
        rules = o.get("special_rules") or []
        if o.get("owner_player") == 3 - player and "orbital_mine_vp" in rules:
            left += next((int(r.split(":")[1]) for r in rules if r.startswith("om_vp:")),
                         ORBITAL_MINE_VP)
    return max(0, laid - left)
