"""BFG:XR Deployment Phase

Handles the pre-game ship placement phase that runs before Turn 1 begins.

Standard BFG deployment: Player 1 deploys within 30cm of their table edge
(y = 0 to 30cm), Player 2 within 30cm of the opposite edge
(y = table_height-30 to table_height).

Squadron coherency: all ships sharing a squadron_id must be placed within
15cm of each other and are deployed as a single placement action.

Deployment order (simplified): Player 1 deploys all ships, then Player 2.

Deployment order (alternating): Players alternate deploying one ship/squadron
at a time, starting with Player 2 (loser of roll-off) by convention.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple

from .models import Ship


COHERENCY_CM = 15.0          # squadron members must be within this distance
ZONE_DEPTH_CM = 30.0         # default deployment zone depth from table edge
SHIP_OVERLAP_CM = 2.5        # minimum centre-to-centre distance between ships
BASE_TOLERANCE_CM = 0.05     # bases may touch (base contact), not overlap


# ── Deployment zone ───────────────────────────────────────────────────────────

@dataclass
class DeploymentZone:
    player: int
    x_min: float
    y_min: float
    x_max: float
    y_max: float
    label: str = ""
    # Further rectangles of the same zone (L-shaped scenario zones, e.g.
    # Domination 3); `contains` accepts any of them
    extra: list = field(default_factory=list)

    def contains(self, x: float, y: float) -> bool:
        if self.x_min <= x <= self.x_max and self.y_min <= y <= self.y_max:
            return True
        return any(r.contains(x, y) for r in self.extra)

    def rects(self) -> list:
        return [self] + list(self.extra)


def get_default_zones(table_width: float, table_height: float) -> List[DeploymentZone]:
    """Return standard two-zone layout (30cm from each long edge)."""
    return [
        DeploymentZone(
            player=1,
            x_min=0.0, y_min=0.0,
            x_max=table_width, y_max=ZONE_DEPTH_CM,
            label="Player 1 Deployment Zone",
        ),
        DeploymentZone(
            player=2,
            x_min=0.0, y_min=table_height - ZONE_DEPTH_CM,
            x_max=table_width, y_max=table_height,
            label="Player 2 Deployment Zone",
        ),
    ]


# ── Placement validation ──────────────────────────────────────────────────────

def validate_placement(
    ship: Ship,
    x: float,
    y: float,
    zone: DeploymentZone,
    placed_ships: List[Ship],
) -> Tuple[bool, str]:
    """
    Check whether placing *ship* at (x, y) is legal.

    Returns (True, "") on success or (False, reason) on failure.
    Squadron coherency is NOT checked here — use validate_squadron_placement
    which validates the whole group at once.
    """
    if not zone.contains(x, y):
        return False, f"Position ({x:.1f}, {y:.1f}) is outside {zone.label}."

    for other in placed_ships:
        if other.id == ship.id:
            continue
        dist = math.hypot(other.x - x, other.y - y)
        if dist < SHIP_OVERLAP_CM:
            return False, f"Too close to {other.name} ({dist:.1f}cm — min {SHIP_OVERLAP_CM}cm)."
        gap = dist - ship.base_radius - other.base_radius
        if gap < -BASE_TOLERANCE_CM:
            # bases may touch, never overlap (owner review E)
            return False, f"Its base overlaps {other.name}'s ({-gap:.1f}cm)."

    return True, ""


def validate_squadron_placement(
    ships: List[Ship],
    positions: List[Tuple[float, float]],
    zone: DeploymentZone,
    placed_ships: List[Ship],
) -> Tuple[bool, List[str]]:
    """
    Validate placing a squadron (multiple ships) at their respective positions.

    *positions* is parallel to *ships*: positions[i] = (x, y) for ships[i].
    Returns (True, []) on success or (False, [errors]).
    """
    errors: List[str] = []

    # Each ship must be in zone and not overlap already-placed ships
    for ship, (x, y) in zip(ships, positions):
        ok, reason = validate_placement(ship, x, y, zone, placed_ships)
        if not ok:
            errors.append(f"{ship.name}: {reason}")

    # All members must be within COHERENCY_CM of each other (pairwise), and
    # their bases may not overlap each other's
    for i, (s1, (x1, y1)) in enumerate(zip(ships, positions)):
        for s2, (x2, y2) in zip(ships[i + 1:], positions[i + 1:]):
            dist = math.hypot(x2 - x1, y2 - y1)
            if dist - s1.base_radius - s2.base_radius < -BASE_TOLERANCE_CM:
                errors.append(f"{s1.name} and {s2.name}: their bases overlap.")
            if dist > COHERENCY_CM:
                errors.append(
                    f"{s1.name} and {s2.name} are {dist:.1f}cm apart — "
                    f"max coherency is {COHERENCY_CM}cm."
                )

    return (len(errors) == 0), errors


# ── Squadron grouping ─────────────────────────────────────────────────────────

def group_ships_for_deployment(ships: List[Ship]) -> List[List[Ship]]:
    """
    Return a list of deployment groups.

    Each group is a list of Ship objects.  A solo ship is a group of one.
    Ships sharing a squadron_id are a single group (deployed all at once).
    Groups are sorted: escorts before capital ships, then by name.
    """
    squads: Dict[str, List[Ship]] = {}
    solos: List[Ship] = []

    for ship in ships:
        if ship.squadron_id:
            squads.setdefault(ship.squadron_id, []).append(ship)
        else:
            solos.append(ship)

    groups: List[List[Ship]] = [[s] for s in solos]
    groups.extend(members for members in squads.values())
    groups.sort(key=lambda g: (g[0].ship_type != "escort", g[0].name))
    return groups


# ── Deployment state ──────────────────────────────────────────────────────────

class DeploymentState:
    """
    Tracks the progress of the deployment phase.

    Attributes
    ----------
    mode : "sequential" | "alternating"
        sequential — P1 deploys all, then P2.
        alternating — players alternate one group at a time (P2 goes first).
    """

    def __init__(
        self,
        p1_ships: List[Ship],
        p2_ships: List[Ship],
        zones: List[DeploymentZone],
        mode: str = "sequential",
        extra_check=None,
    ):
        """extra_check(group, positions, headings, placed ships) -> [errors]:
        a scenario's deployment rules beyond the zone (scenarios.placement_errors)."""
        self.extra_check = extra_check
        self.zones: Dict[int, DeploymentZone] = {z.player: z for z in zones}
        self.mode = mode

        self.groups: Dict[int, List[List[Ship]]] = {
            1: group_ships_for_deployment(p1_ships),
            2: group_ships_for_deployment(p2_ships),
        }
        # Indices into self.groups[player]
        self.next_idx: Dict[int, int] = {1: 0, 2: 0}
        self.placed_ships: List[Ship] = []
        # a group's set-up facing (scenarios.group_facing), if its scenario gives one
        self.facing_of = None

        if mode == "alternating":
            self.active_player = 2  # P2 goes first by convention
        else:
            self.active_player = 1

    # ── Query helpers ─────────────────────────────────────────────────────────

    def current_group(self) -> Optional[List[Ship]]:
        """The group that must be placed next by the active player."""
        p = self.active_player
        idx = self.next_idx[p]
        groups = self.groups[p]
        if idx >= len(groups):
            return None
        return groups[idx]

    def is_complete(self) -> bool:
        return (self.next_idx[1] >= len(self.groups[1]) and
                self.next_idx[2] >= len(self.groups[2]))

    def groups_remaining(self, player: int) -> int:
        return len(self.groups[player]) - self.next_idx[player]

    # ── Placement ─────────────────────────────────────────────────────────────

    def place_group(
        self,
        positions: List[Tuple[float, float]],
        headings: List[float],
    ) -> Tuple[bool, List[str]]:
        """
        Attempt to place the current group at the given positions/headings.

        positions and headings are parallel to current_group().
        Returns (True, []) on success; (False, errors) on failure.
        """
        group = self.current_group()
        if group is None:
            return False, ["No group to place."]
        facing = self.facing_of(group) if self.facing_of is not None else None
        if facing is not None:          # chosen at set-up: the window's rotation doesn't change it
            headings = [facing] * len(group)

        zone = self.zones[self.active_player]
        ok, errors = validate_squadron_placement(
            group, positions, zone, self.placed_ships)
        if not ok:
            return False, errors
        if self.extra_check is not None:
            errors = self.extra_check(group, positions, headings, self.placed_ships)
            if errors:
                return False, errors

        for ship, (x, y), heading in zip(group, positions, headings):
            ship.x = x
            ship.y = y
            ship.heading = heading % 360.0
            self.placed_ships.append(ship)

        self.next_idx[self.active_player] += 1
        self._advance_player()
        return True, []

    def undo_group(self) -> Optional[List[Ship]]:
        """Take back the last group placed (by either player in sequential
        deployment, the one just placed in alternating): it returns to the
        list to place again. Returns the group, or None."""
        for p in ((self.active_player, 3 - self.active_player)
                  if self.mode == "sequential" else (3 - self.active_player, self.active_player)):
            idx = self.next_idx[p] - 1
            if idx < 0:
                continue
            group = self.groups[p][idx]
            if not all(s in self.placed_ships for s in group):
                continue
            ids = {s.id for s in group}
            self.placed_ships = [s for s in self.placed_ships if s.id not in ids]
            self.next_idx[p] = idx
            self.active_player = p
            return group
        return None

    def select_group(self, idx: int) -> bool:
        """Place the active player's groups in any order (owner): the chosen
        unplaced group becomes the one to place next (moved into the slot
        `current_group` reads; the others keep their order, so the list
        doesn't shuffle). False if it is placed already or out of range."""
        p = self.active_player
        nxt = self.next_idx[p]
        if not nxt <= idx < len(self.groups[p]):
            return False
        g = self.groups[p]
        g.insert(nxt, g.pop(idx))
        return True

    def select_member(self, placed: int, ship_id: str) -> bool:
        """Within the squadron being placed (`placed` of its ships placed so
        far), choose which ship goes next (any order, owner)."""
        group = self.current_group()
        if group is None:
            return False
        k = next((i for i, s in enumerate(group) if s.id == ship_id), -1)
        if k < placed:
            return False
        group.insert(placed, group.pop(k))
        return True

    def can_regroup(self) -> bool:
        """Capital ship squadrons are formed before any ship is deployed (s.8)."""
        return self.next_idx[1] == 0 and self.next_idx[2] == 0

    def regroup(self, player: int) -> bool:
        """Rebuild the player's groups from its ships' squadron ids (after
        squadrons were formed or broken up). Only before any ship is placed."""
        if not self.can_regroup():
            return False
        ships = [s for g in self.groups[player] for s in g]
        self.groups[player] = group_ships_for_deployment(ships)
        return True

    def unplace_group(self, player: int, idx: int) -> Optional[List[Ship]]:
        """Take back any group already placed (not only the last one): it
        goes back to the list to place again, and that player places next.
        Returns the group, or None."""
        last = self.next_idx[player] - 1
        if not 0 <= idx <= last:
            return None
        g = self.groups[player]
        g[idx], g[last] = g[last], g[idx]
        group = g[last]
        ids = {s.id for s in group}
        self.placed_ships = [s for s in self.placed_ships if s.id not in ids]
        self.next_idx[player] = last
        self.active_player = player
        return group

    def rotate_placed(self, ship_id: str, degrees: float) -> Optional[Ship]:
        """Turn a ship already placed (and the rest of its squadron) by
        degrees, if the scenario's checks still pass. Returns the ship."""
        ship = next((s for s in self.placed_ships if s.id == ship_id), None)
        if ship is None:
            return None
        group = [s for s in self.placed_ships if s is ship or (
            ship.squadron_id and s.squadron_id == ship.squadron_id and s.player == ship.player)]
        new = [(s.heading + degrees) % 360.0 for s in group]
        if self.extra_check is not None:
            others = [s for s in self.placed_ships if s not in group]
            if self.extra_check(group, [(s.x, s.y) for s in group], new, others):
                return None
        for s, h in zip(group, new):
            s.heading = h
        return ship

    def _advance_player(self):
        """Move to the next player / deployment turn."""
        if self.mode == "sequential":
            if self.next_idx[1] >= len(self.groups[1]):
                self.active_player = 2
            else:
                self.active_player = 1
        else:
            # alternating
            other = 2 if self.active_player == 1 else 1
            if self.groups_remaining(other) > 0:
                self.active_player = other
            # else stay with current player if they still have ships


# ── Engine-side deployment (To do 32: the window's auto-place, also for games
# with no window, e.g. tools/headless_runner.py with builder-saved fleets) ──

def deployment_state(gs, mode: str = "sequential") -> "DeploymentState":
    """The deployment of `gs`'s ships: the scenario's fixed placements made
    (Rescue's flagship), reserves left out, the scenario's zones and rules."""
    from .scenarios import deployment_zones, fixed_placements, placement_errors
    fixed = fixed_placements(gs)
    for sd in gs.ships:
        if sd["id"] in fixed:
            sd["x"], sd["y"], sd["heading"] = fixed[sd["id"]]
    ships = {p: [Ship.from_dict(s) for s in gs.ships if s["player"] == p
                 and s["id"] not in fixed and s.get("status") != "reserve"] for p in (1, 2)}
    zones = deployment_zones(gs) or get_default_zones(gs.table_width, gs.table_height)
    from .scenarios import deployment_order
    order = deployment_order(gs)
    if order is not None:
        mode = order[0]
    state = DeploymentState(
        ships[1], ships[2], zones, mode=mode,
        extra_check=lambda g, pos, hd, placed: placement_errors(gs, g, pos, hd, placed))
    from .scenarios import group_facing
    state.facing_of = lambda g: group_facing(gs, g)
    state.placed_ships.extend(Ship.from_dict(s) for s in gs.ships if s["id"] in fixed)
    if order is not None:
        state.active_player = order[1]
    if not state.groups_remaining(state.active_player):
        # a fleet with nothing to deploy (The Gauntlet's Orks wait off the
        # table): the other places
        state.active_player = 3 - state.active_player
    return state


def grid_positions(group, zone: DeploymentZone, placed) -> List[Tuple[float, float]]:
    """Positions for `group` in `zone`: a compact block (two rows, 6cm apart,
    so a squadron of up to six keeps well within 15cm coherency), at the spot
    nearest the zone's centre that is clear of ships already placed (8cm,
    judgement) and inside the zone."""
    import math
    n = len(group)
    cols = n if n <= 3 else (n + 1) // 2
    rows = 1 if n <= 3 else 2
    step = max(6.0, 2 * max(s.base_radius for s in group) + 0.2)   # bases never overlap
    offsets = [((i % cols - (cols - 1) / 2.0) * step, (i // cols - (rows - 1) / 2.0) * step)
               for i in range(n)]
    cx, cy = (zone.x_min + zone.x_max) / 2.0, (zone.y_min + zone.y_max) / 2.0
    margin = 2.5

    turned = [(oy, ox) for ox, oy in offsets]      # the block turned 90 degrees

    def search(step_cm, clear):
        for offs in (offsets, turned):
            pos = _ring_search(offs, step_cm, clear)
            if pos:
                return pos
        return None

    def _ring_search(offsets, step_cm, clear):
        for ring in range(0, int(100 / step_cm)):
            for dx_i in range(-ring, ring + 1):
                for dy_i in range(-ring, ring + 1):
                    if max(abs(dx_i), abs(dy_i)) != ring:
                        continue
                    px, py = cx + dx_i * step_cm, cy + dy_i * step_cm
                    pos = [(px + ox, py + oy) for ox, oy in offsets]
                    if not all(zone.contains(x, y) and
                               zone.x_min + margin <= x <= zone.x_max - margin and
                               zone.y_min + margin <= y <= zone.y_max - margin for x, y in pos):
                        continue
                    if all(clear(g, x, y, s) for g, (x, y) in zip(group, pos) for s in placed):
                        return pos
        return None

    # 8cm apart (judgement) where there is room; else bases clear of each
    # other (they may not overlap, owner review E), searched finer
    best = search(4.0, lambda g, x, y, s: math.hypot(x - s.x, y - s.y) >= 8.0) or \
        search(1.0, lambda g, x, y, s: math.hypot(x - s.x, y - s.y)
               >= g.base_radius + s.base_radius + 0.2)
    return best or [(cx + ox, cy + oy) for ox, oy in offsets]


def search_valid_positions(gs, state: "DeploymentState", group) -> Optional[list]:
    """The last resort when a group's planned spots aren't legal: spots across
    every rectangle of the active player's zone (nearest each rectangle's
    centre first, 2cm apart), the block as `grid_positions` lays it out or
    turned 90 degrees, the first that passes every check (zone, bases apart,
    coherency, the scenario's own rules). None if there is none."""
    import math
    p = state.active_player
    zone = state.zones[p]
    n = len(group)
    cols = n if n <= 3 else (n + 1) // 2
    rows = 1 if n <= 3 else 2
    step = max(6.0, 2 * max(s.base_radius for s in group) + 0.2)
    offs = [((i % cols - (cols - 1) / 2.0) * step, (i // cols - (rows - 1) / 2.0) * step)
            for i in range(n)]
    layouts = [offs, [(oy, ox) for ox, oy in offs]]
    for r in zone.rects():
        cx, cy = (r.x_min + r.x_max) / 2.0, (r.y_min + r.y_max) / 2.0
        def steps(lo, hi):
            if hi - lo < 2.0:
                return [(lo + hi) / 2.0]           # a line (e.g. a table edge zone)
            out, v = [], lo + 1.0
            while v <= hi - 1.0:
                out.append(v)
                v += 2.0
            return out
        pts = [(math.hypot(x - cx, y - cy), x, y)
               for x in steps(r.x_min, r.x_max) for y in steps(r.y_min, r.y_max)]
        for _d, ax, ay in sorted(pts):
            for lay in layouts:
                pos = [(ax + ox, ay + oy) for ox, oy in lay]
                ok, _e = validate_squadron_placement(group, pos, zone, state.placed_ships)
                if not ok:
                    continue
                if state.extra_check is None:
                    state.__dict__["_found_headings"] = group_headings(gs, state, p, pos)
                    return pos
                for h in _heading_options(gs, state, p, pos):
                    heads = [h] * len(pos) if h is not None else \
                        [placement_heading(gs, state, p, x, y) for x, y in pos]
                    if not state.extra_check(group, pos, heads, state.placed_ships):
                        state.__dict__["_found_headings"] = heads
                        return pos
    return None


def place_with_headings(gs, state, player, positions):
    """state.place_group with one heading for the whole group (a squadron
    faces one way: `group_headings`), or, if the scenario rejects that, each
    ship's own placement heading (e.g. standby ships tangential to a planet).
    Returns (ok, errors) of the last try."""
    per_ship = [placement_heading(gs, state, player, x, y) for x, y in positions]
    tries = [group_headings(gs, state, player, positions)]
    if per_ship != tries[0]:
        tries.append(per_ship)
    ok, errors = False, []
    for heads in tries:
        ok, errors = state.place_group(positions, heads)
        if ok:
            break
    return ok, errors


def group_headings(gs, state, player, positions) -> List[float]:
    """One heading for the whole group (a squadron faces one way): the
    placement heading at the group's centre."""
    cx = sum(x for x, _y in positions) / len(positions)
    cy = sum(y for _x, y in positions) / len(positions)
    return [placement_heading(gs, state, player, cx, cy)] * len(positions)


def _heading_options(gs, state, player, pos):
    """Headings the last-resort search tries (None: `placement_heading` per
    ship): the usual one, those of the player's ships already placed (scenarios
    that make a side face one way), the four table edges."""
    out = [None, round(group_headings(gs, state, player, pos)[0] % 360.0, 1)]
    for s in state.placed_ships:
        if s.player == player and round(s.heading % 360.0, 1) not in out:
            out.append(round(s.heading % 360.0, 1))
    out += [h for h in (0.0, 90.0, 180.0, 270.0) if h not in out]
    return out


def facing_enemy(state: "DeploymentState", player: int, x: float, y: float) -> float:
    """The heading from (x, y) towards the centre of the enemy's deployment
    zone, to the nearest 5 degrees (headings: 0 = +x, 90 = +y)."""
    import math
    other = state.zones.get(3 - player)
    if other is None:
        return 0.0
    cx, cy = (other.x_min + other.x_max) / 2, (other.y_min + other.y_max) / 2
    h = math.degrees(math.atan2(cy - y, cx - x)) % 360.0
    return (round(h / 5.0) * 5.0) % 360.0


def placement_heading(gs, state: "DeploymentState", player: int, x: float, y: float) -> float:
    """A ship's default heading where it is placed: the scenario's required
    facing if it has one (scenarios.auto_heading), else facing the enemy's
    zone. (Before, Auto-Place faced every ship along the table, and a
    scenario's 0-degree facing was taken for "none".)"""
    from .scenarios import auto_heading
    h = auto_heading(gs, player, x, y)
    return facing_enemy(state, player, x, y) if h is None else h


def auto_place(gs, state: "DeploymentState", player: Optional[int] = None) -> List[str]:
    """Place every group still to deploy (the window's Auto-Place): the
    scenario's positions where it has them (scenarios.auto_positions), else a
    row in the zone; headings from the scenario or facing the enemy. Placed
    ships are written to `gs`. Returns the errors of a group that couldn't be
    placed (it stops there). `player`: only that player's groups (the AI
    places its own, ai_deployment)."""
    from .scenarios import auto_positions
    while not state.is_complete():
        if player is not None and state.active_player != player:
            break
        group = state.current_group()
        if group is None:
            break
        p = state.active_player
        zone = state.zones[p]
        positions = (auto_positions(gs, group, zone, state.placed_ships, state.next_idx[p])
                     or grid_positions(group, zone, state.placed_ships))
        ok, errors = place_with_headings(gs, state, p, positions)
        if not ok:
            found = search_valid_positions(gs, state, group)     # the last resort
            if found is not None:
                headings = state.__dict__.pop("_found_headings")
                ok, errors = state.place_group(found, headings)
        if not ok:
            return [f"{group[0].name}: {e}" for e in errors]
        for ship in state.placed_ships[-len(group):]:
            gs.update_ship(ship)
    return []
