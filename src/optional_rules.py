"""Optional blast marker rules (core s.11), chosen in the game's Advanced settings.

"standard": the XR rules. "modern": Optional: Modern Blast Markers (intervening
blasts, overlapping bases). "remastered": Remastered Blast Markers (the modern
rules plus whole-base contact and a firing ship in contact shifting right).
Remastered's spill-over limit is its own Advanced checkbox
(GameState.rule_remastered_spillover, combat._place_shield_impacts). The game sets the mode from
GameState.blast_marker_rules (TurnController, the settings dialog); the engine
reads it here because gunnery and ordnance code don't always see the game state.
"""
import math

MODES = ("standard", "modern", "remastered")
_mode = "standard"


def set_blast_rules(mode: str) -> None:
    global _mode
    _mode = mode if mode in MODES else "standard"


def blast_rules() -> str:
    return _mode


_remastered_suppression = False


def set_suppression_rules(remastered: bool) -> None:
    """Turret suppression mode (Advanced settings, `GameState.
    rule_turret_suppression_remastered`): False = XR (s.27: a surviving fighter
    gives one bomber exactly 3 attacks), True = Remastered p.82 (each fighter in
    the wave adds +1 attack to the wave's total, capped at the surviving bombers)."""
    global _remastered_suppression
    _remastered_suppression = bool(remastered)


def remastered_suppression() -> bool:
    return _remastered_suppression


_phenomena_source = None


def set_phenomena_source(fn) -> None:
    """fn() -> the table's phenomena (TurnController registers the game's), for
    rules the engine checks without a game state: high orbit (s.41) and ships
    firing at each other inside an asteroid field (s.39)."""
    global _phenomena_source
    _phenomena_source = fn


def phenomena() -> list:
    return list(_phenomena_source()) if _phenomena_source is not None else []


def high_orbit_planet(ship, phen=None):
    """The planet whose gravity well the ship is in (high orbit, s.41: "ships
    do not need to move"), or None. Ships on the low orbit table aren't."""
    if "in_low_orbit" in (getattr(ship, "special_rules", None) or []):
        return None
    for p in (phen if phen is not None else phenomena()):
        gw = getattr(p, "gravity_well_radius", 0) or 0
        if gw and math.hypot(ship.x - p.x, ship.y - p.y) <= gw:
            return p
    return hulk_well(ship)


HULK_WELL_CM = 5.0


def hulk_well(ship):
    """A space hulk's own gravity well (Imperium p.44 / Xenos p.69: "reaching
    5cm from its base, affecting other ships like a planet's"): the hulk whose
    well `ship` is in, or None (never its own)."""
    if _ships_source is None:
        return None
    sid = getattr(ship, "id", None)
    for h in _ships_source():
        if h.id == sid or "space_hulk" not in (h.special_rules or []) \
                or h.is_destroyed or h.is_disengaged or h.status != "active":
            continue
        if math.hypot(ship.x - h.x, ship.y - h.y) <= h.base_radius + HULK_WELL_CM:
            return h
    return None


def asteroid_fields_touching(ship, phen=None) -> list:
    """The asteroid fields the ship's base is in or touches."""
    r = getattr(ship, "base_radius", 0) or 0
    return [p for p in (phen if phen is not None else phenomena())
            if p.phenomenon_type == "asteroid_field"
            and abs(ship.x - p.x) <= p.width / 2 + r and abs(ship.y - p.y) <= p.height / 2 + r]


def shared_asteroid_field(a, b, phen=None):
    """An asteroid field both ships are in (s.39: they may fire at each other,
    within 10cm, at half firepower), or None."""
    fa = asteroid_fields_touching(a, phen)
    ids = {p.id for p in asteroid_fields_touching(b, phen)}
    return next((p for p in fa if p.id in ids), None)


_ships_source = None


def set_ship_source(fn) -> None:
    """fn() -> the ships on the table (TurnController registers the game's)."""
    global _ships_source
    _ships_source = fn


def overlap_ships(ship) -> list:
    """Other ships whose base overlaps this ship's base (Modern / Remastered
    "Overlapping bases")."""
    if _ships_source is None:
        return []
    out = []
    for o in _ships_source():
        if o.id == ship.id or getattr(o, "is_destroyed", False) or getattr(o, "is_disengaged", False):
            continue
        if math.hypot(o.x - ship.x, o.y - ship.y) < o.base_radius + ship.base_radius:
            out.append(o)
    return out


def spore_cloud_contacts(ship) -> int:
    """Tyranid spore clouds (Xenos p.103): an enemy ship in contact with a
    Tyranid vessel's base treats that whole base as a blast marker while it
    stays in contact; one per such vessel."""
    if _ships_source is None:
        return 0
    n = 0
    for o in _ships_source():
        if (o.id == ship.id or o.player == ship.player
                or "spore_cloud" not in (getattr(o, "special_rules", None) or [])
                or getattr(o, "is_destroyed", False) or getattr(o, "is_disengaged", False)):
            continue
        if math.hypot(o.x - ship.x, o.y - ship.y) <= o.base_radius + ship.base_radius:
            n += 1
    return n


def touches_blast(ship, blast_markers) -> bool:
    from .geometry import blast_markers_touching_direct
    return bool(blast_markers_touching_direct(ship, blast_markers or []))


def in_blast_contact(ship, blast_markers, ships=None) -> bool:
    """A ship touching blast markers, or (modern / remastered "Overlapping
    bases") one whose base overlaps the base of a ship touching them; no
    cascade along a chain of overlapping ships. An enemy Tyranid spore cloud
    in contact counts too (Xenos p.103)."""
    if touches_blast(ship, blast_markers) or spore_cloud_contacts(ship):
        return True
    if _mode == "standard" or not ships:
        return False
    for o in ships:
        if o.id == ship.id or getattr(o, "is_destroyed", False):
            continue
        if (math.hypot(o.x - ship.x, o.y - ship.y) < o.base_radius + ship.base_radius
                and touches_blast(o, blast_markers)):
            return True
    return False


def blast_gunnery_shift(firer, target, line_shift: int, blast_markers, ships=None) -> int:
    """Right column shifts from blast markers for gunnery. Modern: a target in
    contact counts as behind them (at least one shift). Remastered: one shift if
    the line passes through markers or the firer or target is in contact."""
    if _mode == "standard":
        return line_shift
    contact = in_blast_contact(target, blast_markers, ships)
    if _mode == "remastered":
        contact = contact or in_blast_contact(firer, blast_markers, ships)
    return max(line_shift, 1 if contact else 0)


_sunward_edge = None          # set when Fighting Sunward (s.40) is on


def set_sunward(enabled: bool, edge: str = "north") -> None:
    """Fighting Sunward's edge (None when off). The sunward edge itself also
    sets Eldar speeds whether or not the rule is on, so it is passed on to
    `eldar` every time (it used to be set only when a TurnController was made,
    so an in-game change left Eldar speeds stale)."""
    global _sunward_edge
    _sunward_edge = edge if enabled else None
    from .eldar import set_sunward_edge
    set_sunward_edge(edge)


def sunward_edge():
    return _sunward_edge
