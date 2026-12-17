"""BFG:XR Ordnance Phase - Torpedo and attack craft resolution"""
import math
from .decoy import true_viewed as _true_viewed
from typing import List, Dict, Optional, Tuple
from .models import (Ship, OrdnanceMarker, BlastMarker, OrdnanceType,
                     SpecialOrder, signed_angle_diff, armament_halved)
from .game_state import GameState
from . import recorder as _rec
from .geometry import (BASE_CONTACT_MARGIN_CM, circle_touches_torpedo,
                        TORP_BODY_HALF_W_CM, ATTACK_CRAFT_HALF_SIDE_CM)
from .dice import DiceRoller


# Default torpedo marker speed (cm/turn) when the weapon entry has no override
TORPEDO_SPEED_DEFAULT = 30


def rail_bonus(marker, game_state) -> float:
    """Rail-Accelerated Torpedoes (Xenos refit): +10cm on the turn launched."""
    if "refit:rail_torps" in (marker.special_rules or []) \
            and marker.launched_turn == game_state.turn_number \
            and marker.ordnance_type.startswith("torpedo") \
            and marker.ordnance_type != OrdnanceType.TORPEDO_BOMBER.value:
        return 10.0
    return 0.0


def move_ordnance(marker: OrdnanceMarker, game_state: GameState, dice=None):
    """Move a single ordnance marker forward along its heading.
    Tau guided missiles are player-controlled and should be moved via the dialog,
    not auto-moved here. This function only handles non-guided ordnance."""
    # Skip Tau missiles - they are player-controlled
    if (marker.ordnance_type == OrdnanceType.TORPEDO_GUIDED.value
            and marker.can_turn):
        return  # player moves these via dialog

    # CAP fighters stay with their parent ship; position updated separately
    if marker.cap_ship_id:
        return

    # Attack craft fly at their target, turning freely, up to their speed (s.18)
    if marker.ordnance_type in ATTACK_CRAFT_TYPES and marker.craft_target_id:
        point = craft_target_point(marker, game_state)
        if point is not None:
            move_craft_toward(marker, *point)
            return
        marker.craft_target_id = ""     # target gone: carry straight on

    # Mine fields home on the nearest enemy ship automatically
    if marker.ordnance_type == OrdnanceType.MINE_FIELD.value:
        ships = game_state.get_ships()
        # a negative energy veil can't be detected by mines (Xenos p.45); a mine
        # in base contact still attacks it (the contact check, not this one)
        enemies = [s for s in ships
                   if s.player != marker.owner_player
                   and not s.is_destroyed and not s.is_disengaged
                   and "negative_energy_veil" not in s.special_rules]
        if not enemies:
            return
        nearest = min(enemies,
                      key=lambda s: math.sqrt((s.x - marker.x)**2
                                              + (s.y - marker.y)**2))
        dx = nearest.x - marker.x
        dy = nearest.y - marker.y
        dist = math.sqrt(dx**2 + dy**2)
        speed = marker.speed
        if "daemon_mine" in (marker.special_rules or []):
            if dice is None:
                from .dice import DiceRoller
                dice = DiceRoller(mode="auto")
            extra = dice.roll_d6(1, "Daemon mine: 10+D6cm")[0]   # Daemon Blockade
            speed += extra
            game_state.add_log(f"Daemon mine moves {speed:g}cm (10 + {extra})")
        if dist > 0:
            marker.x += speed * dx / dist
            marker.y += speed * dy / dist
            marker.heading = math.degrees(math.atan2(dy, dx)) % 360
        return

    rad = math.radians(marker.heading)
    speed = marker.speed + rail_bonus(marker, game_state)
    marker.x += speed * math.cos(rad)
    marker.y += speed * math.sin(rad)


def craft_target_point(marker: OrdnanceMarker,
                       game_state: GameState) -> Optional[Tuple[float, float]]:
    """Where an attack craft squadron's target is now: a ship still in play or
    an ordnance marker still on the table. None if it's gone."""
    tid = marker.craft_target_id
    ship = game_state.get_ship_by_id(tid)
    if ship is not None:
        if ship.is_destroyed or ship.is_disengaged:
            return None
        # AI craft fly round asteroid fields, warp rifts and blast markers when
        # a detour is worth more (owner; ai_hazards.best_route); a human's craft
        # go straight at the target they were given
        ai = getattr(game_state, "ai_player", None)
        if (ai is not None and marker.owner_player == ai
                and marker.ordnance_type in ATTACK_CRAFT_TYPES):
            from .ai_hazards import best_route
            route = best_route(marker.x, marker.y, ship.x, ship.y, game_state, "craft",
                               marker.speed or 20)
            if route[3] is not None and math.hypot(route[3][0] - marker.x,
                                                   route[3][1] - marker.y) > 1.0:
                return route[3]
        return ship.x, ship.y
    for o in game_state.ordnance:
        if o["id"] == tid and o["id"] != marker.id:
            return o["x"], o["y"]
    return None


def move_craft_toward(marker: OrdnanceMarker, tx: float, ty: float) -> float:
    """Move straight at (tx, ty), up to the craft's speed, stopping there if it
    is closer (s.18: attack craft may turn as often as desired). Returns the
    distance moved."""
    dx, dy = tx - marker.x, ty - marker.y
    dist = math.hypot(dx, dy)
    if dist < 1e-9:
        return 0.0
    step = min(marker.speed, dist)
    marker.heading = math.degrees(math.atan2(dy, dx)) % 360
    marker.x += dx / dist * step
    marker.y += dy / dist * step
    return step


def ai_craft_target(marker: OrdnanceMarker, game_state: GameState) -> str:
    """AI choice of target for one attack craft squadron: fighters intercept the
    most threatening enemy ordnance within two moves (ai_hazards.marker_threat_vp,
    nearest on a tie); craft that attack ships go for the
    nearest enemy ship; anything else heads for the nearest enemy ship too."""
    def dist(x, y):
        return math.hypot(x - marker.x, y - marker.y)

    enemy_ships = [s for s in game_state.get_ships()
                   if s.player != marker.owner_player and not s.is_destroyed
                   and not s.is_disengaged
                   and s.status not in ("drifting_hulk", "burning_hulk")]
    from .aa_turn import doomed           # AA delayed damage: no craft at a doomed ship
    enemy_ships = [s for s in enemy_ships if not doomed(game_state, s)] or enemy_ships
    if "fighter" in craft_roles(marker.ordnance_type):
        enemy_ord = [o for o in game_state.ordnance
                     if o["owner_player"] != marker.owner_player
                     and dist(o["x"], o["y"]) <= 2 * marker.speed]
        if enemy_ord:
            # the most dangerous first (a mine before a small salvo), then the nearest
            from .ai_hazards import marker_threat_vp
            return max(enemy_ord, key=lambda o: (
                marker_threat_vp(OrdnanceMarker.from_dict(o), game_state, marker.owner_player),
                -dist(o["x"], o["y"])))["id"]
    if enemy_ships:
        return min(enemy_ships, key=lambda s: dist(s.x, s.y)).id
    return ""


def plan_fighter_intercepts(game_state: GameState, player: int) -> Dict[str, str]:
    """Owner guidance: do the most good with the fighters. A fighter removes
    one marker it meets: a whole torpedo salvo, one mine, or one squadron of a
    wave (lead first). Greedy across the fleet: take the fighter / target pair
    that saves the most VP (ai_hazards.intercept_gain; half for a target only
    reachable next phase), then update what's covered (a mine or salvo needs one
    fighter; each further fighter on a wave meets its next squadron), repeat.
    Returns {fighter id: target id}."""
    from .ai_hazards import intercept_gain
    fighters = [OrdnanceMarker.from_dict(o) for o in game_state.ordnance
                if o["owner_player"] == player and o["ordnance_type"] in ATTACK_CRAFT_TYPES
                and not o.get("cap_ship_id") and "fighter" in craft_roles(o["ordnance_type"])]
    enemies = [OrdnanceMarker.from_dict(o) for o in game_state.ordnance
               if o["owner_player"] != player and not o.get("cap_ship_id")
               and o["ordnance_type"] != "mine_field"]
    # a wave is one target (its lead); lone markers are their own
    targets = {}
    for e in enemies:
        targets.setdefault(e.wave_id or e.id, e)
    taken: Dict[str, int] = {}
    plan: Dict[str, str] = {}
    free = list(fighters)
    while free:
        best = None
        for f in free:
            for key, t in targets.items():
                d = math.hypot(t.x - f.x, t.y - f.y)
                if d > 2 * (f.speed or 0):
                    continue
                gain = intercept_gain(game_state, player, t, taken.get(key, 0))
                if d > (f.speed or 0):
                    gain *= 0.5                    # only next phase
                if gain > 0 and (best is None or (gain, -d) > (best[0], -best[3])):
                    best = (gain, f, key, d)
        if best is None:
            break
        _, f, key, _ = best
        plan[f.id] = targets[key].id
        taken[key] = taken.get(key, 0) + 1
        free.remove(f)
    return plan


def plan_has_run(plan: Dict[str, str], game_state: GameState, player: int) -> bool:
    """True when the fighter plan considered some enemy ordnance (so a fighter
    left out of it has nothing useful in reach)."""
    return bool(plan) or not any(o["owner_player"] != player for o in game_state.ordnance)


def assign_ai_craft_targets(game_state: GameState, player: int) -> int:
    """Give each of the player's attack craft (not on CAP) a target for this
    ordnance phase: fighters by plan_fighter_intercepts, the rest (and spare
    fighters) by ai_craft_target. Returns how many were assigned."""
    plan = plan_fighter_intercepts(game_state, player)
    # Bombers / assault boats (and the fighters in their waves): by expected VP
    # with focus, fleet-wide (ai_hazards.plan_strike_targets)
    from .ai_hazards import plan_strike_targets
    strikes = plan_strike_targets(game_state, player)
    # Torpedo bombers / Tiger Sharks (s.21) never attack ships: their wave
    # flies at the ship its salvo is worth most against (re-chosen each phase,
    # so a destroyed target is replaced), the whole wave together
    from .ai_hazards import torpedo_bomber_flight_target
    tb_target = {}
    for g in _torpedo_bomber_flights(game_state, player):
        t = torpedo_bomber_flight_target(game_state, g, player)
        for m in g:
            tb_target[m.id] = t
            if m.wave_id:
                tb_target.update({o["id"]: t for o in game_state.ordnance
                                  if o.get("wave_id") == m.wave_id})
    n = 0
    for i, o in enumerate(game_state.ordnance):
        if (o["owner_player"] != player or o["ordnance_type"] not in ATTACK_CRAFT_TYPES
                or o.get("cap_ship_id")):
            continue
        m = OrdnanceMarker.from_dict(o)
        if m.id in tb_target:
            m.craft_target_id = tb_target[m.id]
        elif m.id in strikes and (m.wave_id or attacks_ships(m.ordnance_type)):
            m.craft_target_id = strikes[m.id]
        elif m.id in plan:
            m.craft_target_id = plan[m.id]
        elif "fighter" in craft_roles(m.ordnance_type) and plan_has_run(plan, game_state, player):
            # a spare fighter: everything in reach is already covered, so it
            # doesn't double up; it advances on the nearest enemy ship
            ships = [x for x in game_state.get_ships() if x.player != player
                     and not x.is_destroyed and not x.is_disengaged
                     and x.status not in ("drifting_hulk", "burning_hulk")]
            m.craft_target_id = (min(ships, key=lambda x: math.hypot(x.x - m.x, x.y - m.y)).id
                                 if ships else "")
        else:
            m.craft_target_id = ai_craft_target(m, game_state)
        game_state.ordnance[i] = m.to_dict()
        n += 1
    return n


def degrade_tau_missiles(game_state: GameState, dice: DiceRoller,
                         current_turn: int):
    """
    Tau missile degradation: for salvos from previous turns,
    roll 1D6 per strength point. Each 1 reduces strength by 1.
    """
    to_remove = []
    for i, o_dict in enumerate(game_state.ordnance):
        marker = OrdnanceMarker.from_dict(o_dict)
        if (marker.ordnance_type == OrdnanceType.TORPEDO_GUIDED.value
                and marker.launched_turn < current_turn
                and marker.strength > 0):
            rolls = dice.roll_d6(
                marker.strength,
                f"Tau missile Str {marker.strength} degradation (each 1 = lose 1 Str)")
            losses = rolls.count(1)
            if losses > 0:
                marker.strength = max(0, marker.strength - losses)
                game_state.add_log(
                    f"Tau missile salvo lost {losses} strength (now {marker.strength})")
                game_state.ordnance[i] = marker.to_dict()
            if marker.strength <= 0:
                to_remove.append(marker.id)
                game_state.add_log("Tau missile salvo burned out")
    game_state.ordnance = [o for o in game_state.ordnance if o["id"] not in to_remove]


def get_massed_turret_bonus(ship: Ship, all_ships: List[Ship]) -> int:
    """
    Massed turrets: +1 per non-crippled friendly ship in base contact, max +3.
    Crippled ships cannot contribute.
    """
    bonus = 0
    pool = list(all_ships) + ([] if any(a.id == ship.id for a in all_ships) else [ship])
    for ally in pool:
        # Fleet Defence Turrets (Mechanicus Gift): +1 to every friendly ship
        # within 15cm, itself included, measured stem to stem (owner review C45:
        # "distances for ... ship-to-ship effects are measured from the stem")
        # A crippled ship can't contribute massed turrets, so a crippled Fleet
        # Defence Turrets ship gives no +1, not even to itself (owner ruling)
        if ("fleet_defence_turrets" in ally.special_rules and ally.player == ship.player
                and not (ally.is_destroyed or ally.is_disengaged or ally.is_crippled)
                and ally.status not in ("drifting_hulk", "burning_hulk")
                and math.hypot(ally.x - ship.x, ally.y - ship.y) <= 15.0 + 1e-9):
            bonus += 1
        if ally.id == ship.id:
            continue
        if ally.player != ship.player:
            continue
        from .star_forts import station_id, quadrant_of, is_basilica
        if is_basilica(ally):
            continue                 # the basilica has no turrets of its own
        if station_id(ally) and station_id(ally) == station_id(ship) and quadrant_of(ship):
            # a star fort quadrant masses with its two neighbours only
            if (quadrant_of(ally)[1] - quadrant_of(ship)[1]) % 4 not in (1, 3):
                continue
        if ally.is_destroyed or ally.is_disengaged or ally.is_crippled:
            continue
        dist = math.sqrt((ally.x - ship.x)**2 + (ally.y - ship.y)**2)
        if dist <= ally.base_radius + ship.base_radius + BASE_CONTACT_MARGIN_CM:
            bonus += 1
    return min(3, bonus)


def check_torpedo_contact(marker: OrdnanceMarker, ship: Ship) -> bool:
    """Check if a torpedo marker contacts a ship's base."""
    return circle_touches_torpedo(ship.x, ship.y, ship.base_radius,
                                   marker.x, marker.y, marker.heading)


def is_boarding_torpedo(marker: OrdnanceMarker) -> bool:
    return marker.ordnance_type == OrdnanceType.TORPEDO_BOARDING.value


def ignores_friendly(marker: OrdnanceMarker) -> bool:
    """Boarding and seeking torpedoes ignore friendly ships and attack craft (s.16)."""
    return marker.ordnance_type in (OrdnanceType.TORPEDO_BOARDING.value,
                                    OrdnanceType.TORPEDO_SEEKING.value)


def torpedo_valid_target(marker: OrdnanceMarker, ship: Ship) -> bool:
    """Ordnance attacks the first valid target it contacts (s.15). Any ship is a
    valid target for torpedoes (s.16: friend or foe), hulks included (a hulk
    that takes damage rolls catastrophic damage again, owner ruling). Boarding
    torpedoes always ignore friendly ships and may ignore hulks (s.16, Torpedo
    Types); here they always pass over hulks, where a raid would do nothing."""
    if marker.ordnance_type == OrdnanceType.TORPEDO_SEEKING.value:
        return ship.player != marker.owner_player
    if not is_boarding_torpedo(marker):
        return True
    return (ship.player != marker.owner_player
            and ship.status not in ("drifting_hulk", "burning_hulk"))


BOARDING_TORP_MAX_TURN = 45.0


def boarding_torp_may_turn(marker: OrdnanceMarker, turn_number: int) -> bool:
    """Boarding torpedoes are manned and may turn up to 45° before moving, but
    not in the ordnance phase of the turn they were launched (s.16)."""
    return is_boarding_torpedo(marker) and marker.launched_turn < turn_number


def boarding_torp_suggested_turn(marker: OrdnanceMarker, ships: List[Ship]) -> float:
    """Signed turn (+ = anticlockwise) pointing the salvo as close as 45° allows
    at the nearest enemy ship that isn't a hulk; 0 if there is none."""
    enemies = [s for s in ships if s.player != marker.owner_player
               and not s.is_destroyed and not s.is_disengaged
               and s.status not in ("drifting_hulk", "burning_hulk")]
    if not enemies:
        return 0.0
    t = min(enemies, key=lambda s: math.hypot(s.x - marker.x, s.y - marker.y))
    desired = math.degrees(math.atan2(t.y - marker.y, t.x - marker.x)) % 360
    diff = signed_angle_diff(desired, marker.heading)
    return max(-BOARDING_TORP_MAX_TURN, min(BOARDING_TORP_MAX_TURN, diff))


def turn_boarding_torp(marker: OrdnanceMarker, degrees: float) -> None:
    """Rotate the salvo about its centre (clamped to 45°) before it moves."""
    degrees = max(-BOARDING_TORP_MAX_TURN, min(BOARDING_TORP_MAX_TURN, degrees))
    marker.heading = (marker.heading + degrees) % 360


def seeking_turn(marker: OrdnanceMarker, ships: List[Ship]) -> float:
    """Seeking torpedoes (s.16) must turn up to 45° before moving, in each
    ordnance phase after launch, to point as close as possible at the nearest
    enemy ship (the largest, if several are equally near). Returns the turn."""
    enemies = [s for s in ships if s.player != marker.owner_player
               and not s.is_destroyed and not s.is_disengaged
               and s.status not in ("drifting_hulk", "burning_hulk")]
    if not enemies:
        return 0.0
    size = {"escort": 0, "cruiser": 1, "battleship": 2}
    dist = {s.id: math.hypot(s.x - marker.x, s.y - marker.y) for s in enemies}
    near = min(dist.values())
    t = max((s for s in enemies if dist[s.id] - near < 1e-6),
            key=lambda s: (size.get(s.ship_type, 1), s.hits_max))
    desired = math.degrees(math.atan2(t.y - marker.y, t.x - marker.x)) % 360
    diff = signed_angle_diff(desired, marker.heading)
    return max(-BOARDING_TORP_MAX_TURN, min(BOARDING_TORP_MAX_TURN, diff))


def guided_control(marker: OrdnanceMarker, game_state: GameState, dice: DiceRoller,
                   reroll_fn=None, choose_enemy_fn=None) -> Tuple[Optional[int], List[str]]:
    """Guided torpedoes (s.16) may turn up to 45° before moving (not in the
    ordnance phase of their launch), only if the launching ship first passes a
    Leadership test; a launching ship no longer in play can't, so the salvo
    doesn't turn. If it fails, one enemy ship, chosen by the enemy player, may
    try to take control with a Leadership test of its own; if it passes, its
    owner turns them.

    reroll_fn(player, ship, roll) -> bool: whether that player spends a fleet
    commander re-roll on a failed test (None: no re-rolls). choose_enemy_fn(
    enemy player, candidate ships) -> ship or None (None: no attempt);
    without one, the enemy ship with the best Leadership tries.
    Returns (player who turns the salvo or None, log lines)."""
    logs = []
    if marker.launched_turn >= game_state.turn_number:
        return None, logs
    launcher = game_state.get_ship_by_id(marker.launched_by)
    if launcher is None or launcher.is_destroyed or launcher.is_disengaged:
        logs.append("  Guided torpedoes: the launching ship is gone; they can't turn")
        return None, logs

    from .movement import sirens_summon

    def test(ship, label):
        if sirens_summon(ship, game_state):
            # Siren's Summon: no Leadership tests within 15cm of it
            logs.append(f"  {ship.name} can't take the {label} test (Siren's Summon)")
            return 99                          # counts as failed
        from .chaos_undivided import before_test as _undivided
        _undivided(game_state, ship, label)
        roll = dice.roll_2d6(f"{ship.name} {label} (Ld {ship.leadership})")
        if roll > ship.leadership and reroll_fn is not None and reroll_fn(ship.player, ship, roll):
            logs.append(f"  {ship.name} rolled {roll}: fleet re-roll")
            roll = dice.roll_2d6(f"{ship.name} {label} re-roll (Ld {ship.leadership})")
            from .abaddon import after_reroll   # Strands; "You Have Failed Me"
            if after_reroll(game_state, dice, ship, {"passed": roll <= ship.leadership})["passed"]:
                roll = min(roll, ship.leadership)
        return roll

    roll = test(launcher, "guides torpedoes")
    if roll <= launcher.leadership:
        logs.append(f"  {launcher.name} guides its torpedoes (rolled {roll})")
        return marker.owner_player, logs
    logs.append(f"  {launcher.name} fails to guide its torpedoes (rolled {roll})")
    enemies = [s for s in game_state.get_ships() if s.player != marker.owner_player
               and not s.is_destroyed and not s.is_disengaged
               and s.status not in ("drifting_hulk", "burning_hulk")]
    if not enemies:
        return None, logs
    enemy_player = enemies[0].player
    if choose_enemy_fn is not None:
        e = choose_enemy_fn(enemy_player, enemies)
        if e is None:
            logs.append("  The enemy doesn't try to take control")
            return None, logs
    else:
        e = max(enemies, key=lambda s: s.leadership)
    roll = test(e, "tries to take control")
    if roll <= e.leadership:
        logs.append(f"  {e.name} takes control of the torpedoes (rolled {roll})")
        return e.player, logs
    logs.append(f"  {e.name} fails to take control (rolled {roll})")
    return None, logs


def guided_suggested_turn(marker: OrdnanceMarker, ships: List[Ship], controller: int) -> float:
    """The turn a controller would like: at the nearest ship of the controller's
    enemy (for the owner, an enemy ship; for an enemy who took control, one of
    the owner's ships)."""
    targets = [s for s in ships if s.player != controller
               and not s.is_destroyed and not s.is_disengaged
               and s.status not in ("drifting_hulk", "burning_hulk")]
    if not targets:
        return 0.0
    t = min(targets, key=lambda s: math.hypot(s.x - marker.x, s.y - marker.y))
    desired = math.degrees(math.atan2(t.y - marker.y, t.x - marker.x)) % 360
    diff = signed_angle_diff(desired, marker.heading)
    return max(-BOARDING_TORP_MAX_TURN, min(BOARDING_TORP_MAX_TURN, diff))


def torpedo_in_launch_arc(marker: OrdnanceMarker, ship: Ship,
                          game_state: GameState) -> bool:
    """On the turn it is launched, a salvo cannot attack a target that is not
    in its firing arc (s.16): the arc of the launcher's torpedo weapon, seen
    from the launcher (which hasn't moved since it launched this turn).
    A torpedo bomber / Tiger Shark salvo ("limited_fuel") is placed, not
    launched: its bombers left the carrier on an earlier turn and its facing
    is the player's choice, so no arc applies (owner ruling, s.21)."""
    if marker.launched_turn != game_state.turn_number:
        return True
    if "limited_fuel" in (marker.special_rules or []):
        return True
    launcher = game_state.get_ship_by_id(marker.launched_by)
    if launcher is None:
        return True
    arcs = next((w.get("arcs") for w in launcher.weapons
                 if w.get("weapon_type") == "torpedo"), None) or ["front"]
    return launcher.get_target_arc(ship.x, ship.y).value in arcs


def torpedo_may_attack(marker: OrdnanceMarker, ship: Ship,
                       game_state: GameState) -> bool:
    """A torpedo salvo touching this ship attacks it (s.15, s.16) unless it is
    not a valid target (torpedo_valid_target), it is outside the salvo's arc on
    its launch turn, or the salvo already attacked it this full turn (one
    player's turn and the other's: two turn numbers in this game)."""
    if not torpedo_valid_target(marker, ship):
        return False
    if not torpedo_in_launch_arc(marker, ship, game_state):
        return False
    last = (marker.attacked_turns or {}).get(ship.id)
    return last is None or game_state.turn_number - last >= 2


def turret_reroll(ship: Ship, game_state: Optional[GameState] = None) -> bool:
    """The ship re-rolls missed turret dice: a Mechanicus Experimental Ship's
    improvement, or a Tau vessel within range of tracking systems (Tau faction
    rules; itself included)."""
    if "turret_reroll" in (ship.special_rules or []):
        return True
    from .combat import _has_tracking_support
    return _has_tracking_support(ship, game_state.get_ships() if game_state is not None else None)


def turret_kill_p(ship: Ship, need: int, game_state: Optional[GameState] = None) -> float:
    """Chance one turret die removes its target: hits on `need`, a miss
    re-rolled where turret_reroll allows."""
    p = max(0, 7 - need) / 6.0
    return 1 - (1 - p) ** 2 if turret_reroll(ship, game_state) else p


def turret_dice(dice, ship: Ship, n: int, need: int, label: str,
                game_state: Optional[GameState] = None) -> List[int]:
    """Roll a ship's turret dice; a Mechanicus Experimental Ship with the
    "re-roll missed turret hits" improvement, or a Tau ship within range of
    tracking systems, re-rolls the misses (`turret_reroll`). Tyranid
    spore cysts (Xenos p.105): for each blast marker the ship touches one
    turret attack hits only on a 6 (a separate group: those dice are listed
    first, a result below 6 among them returned as a miss, 1)."""
    if game_state is not None:
        from .dark_eldar import mimic_reveal
        mimic_reveal(game_state, ship.id)          # turrets defending reveal a mimic engine
    rolls = dice.roll_d6(n, label)
    if turret_reroll(ship, game_state):
        misses = [r for r in rolls if r < need]
        if misses:
            again = dice.roll_d6(len(misses), f"{ship.name} re-rolls missed turret hits")
            rolls = [r for r in rolls if r >= need] + list(again)
    if "tyranid" in (ship.special_rules or []) and game_state is not None:
        from .geometry import count_blast_markers_touching
        k = min(len(rolls), count_blast_markers_touching(ship, game_state.get_blast_markers()))
        rolls = [r if r == 6 else 1 for r in rolls[:k]] + list(rolls[k:])
    return rolls


def turret_hit_on(ship: Ship, marker=None) -> int:
    """Turrets hit ordnance on 4+ (s.28); Ork turrets on 5+ (Xenos, Turret
    Defences). Eldar (MMS p.4): their turrets +1 to hit; Eldar ordnance is
    stealthy, -2 to be hit by enemy turrets ("usually only hitting on a 6+";
    reading: never worse than 6+)."""
    need = 5 if ("ork_turrets" in ship.special_rules
                 and "turrets_4plus" not in ship.special_rules) else 4   # Ork hulk Extra Turrets
    if "eldar_mms" in (ship.special_rules or []):
        need -= 1
    if marker is not None and is_eldar_ordnance(marker):
        need += 2
    if marker is not None:
        # Dark Eldar flickerfields (Xenos p.5): +2 against their torpedoes and
        # attack craft, not mines, to a maximum of 6+
        from .dark_eldar import flickerfield_penalty
        need += flickerfield_penalty(marker)
    return max(2, min(6, need))


def is_eldar_ordnance(marker) -> bool:
    """Markers carry their launcher's special rules, so Eldar ordnance has
    `eldar_mms` (stealth, torpedoes re-rolling misses)."""
    return "eldar_mms" in (getattr(marker, "special_rules", None) or [])


def turrets_blocked(ship: Ship, kind: str) -> bool:
    """s.28: a ship that uses its turrets against attack craft ("craft") may not
    use them against torpedoes or mines ("torp") in the same phase, and vice
    versa. Ork ships always use their turrets against all ordnance."""
    if "ork_turrets" in ship.special_rules or "tyranid" in ship.special_rules:
        return False          # Tyranid spore cysts: "always ... against any type of ordnance"
    return bool(ship.turrets_used_vs) and ship.turrets_used_vs != kind


def mark_turrets_used(ship: Ship, kind: str, game_state: GameState) -> None:
    if not ship.turrets_used_vs:
        ship.turrets_used_vs = kind
        game_state.update_ship(ship)


def choose_turret_target(ship: Ship, craft: List[OrdnanceMarker],
                         torps: List[OrdnanceMarker], game_state: GameState,
                         ai: bool = True) -> str:
    """Attack craft and torpedoes / mines touch the ship in one phase (s.28):
    "craft" or "torp". A human owner is asked (GameState.turret_choice_hook);
    the AI takes whichever saves more expected hits."""
    hook = getattr(game_state, "turret_choice_hook", None)
    if not ai and hook is not None:
        choice = hook(ship, craft, torps)
        if choice in ("craft", "torp"):
            return choice
    t = ordnance_turrets(ship, game_state)
    p = (7 - turret_hit_on(ship)) / 6.0
    ph = max(1, 7 - ship.lowest_armor_value) / 6.0
    # Turrets fire their full value at each wave / lone squadron, salvo and mine
    groups: Dict[str, int] = {}
    for m in craft:
        groups[m.wave_id or m.id] = groups.get(m.wave_id or m.id, 0) + 1
    # hits a bomber squadron would do: D6 attacks less one per turret
    per_sq = sum(max(0, k - ship.effective_turrets) for k in range(1, 7)) / 6.0 * ph
    vs_craft = sum(min(n, t * p) * per_sq for n in groups.values())
    vs_torp = 0.0
    for m in torps:
        if "mine" in m.ordnance_type:             # any success: 4D6 instead of 8D6
            vs_torp += (1 - (1 - p) ** t) * 4 * ph
        else:                                     # each success: one torpedo fewer
            vs_torp += min(m.strength, t * p) * ph
    return "craft" if vs_craft >= vs_torp else "torp"


def ordnance_turrets(target: Ship, game_state: GameState) -> int:
    """Turrets a ship fires at ordnance: halved (rounding up) for the next
    ordnance attack after Promethean Unguents barrage bombs hit it this turn."""
    t = target.effective_turrets
    if t and target.turrets_halved_turn == game_state.turn_number:
        t = (t + 1) // 2
    return t


def end_ordnance_attack(target: Ship, game_state: GameState) -> None:
    """An ordnance attack has been resolved: Promethean turret halving is used up."""
    if target.turrets_halved_turn == game_state.turn_number:
        fresh = game_state.get_ship_by_id(target.id) or target
        fresh.turrets_halved_turn = target.turrets_halved_turn = -1
        game_state.update_ship(fresh)


def promethean_barrage(marker: OrdnanceMarker) -> bool:
    return (marker.ordnance_type == OrdnanceType.TORPEDO_BARRAGE.value
            and "chapter_tactic:promethean_unguents" in (marker.special_rules or []))


@_true_viewed
def resolve_torpedo_attack(marker: OrdnanceMarker, target: Ship,
                           dice: DiceRoller, game_state: GameState,
                           all_ships: List[Ship] = None,
                           brace_decision_fn=None) -> Dict:
    """Resolve torpedo attack. Bypasses shields. Turrets defend first.
    Turrets cannot fire if already used against attack craft this phase.

    Boarding torpedoes (core rules s.31): each hit is one hit-and-run raid
    instead of a point of damage. The target may brace before the raids are
    rolled: brace_decision_fn(target, msg, n_raids) -> (wanted, passed), as for
    assault boats; a ship already on Brace for Impact saves each raid on 4+.
    Without a callback an unbraced target does not brace."""
    target = _decoy_real(game_state, target, marker)
    result = {"hits": 0, "turret_kills": 0, "remaining_strength": marker.strength,
              "raids": None}

    # A hulk can no longer fight (s.34): no turret fire
    is_hulk = target.status in ("drifting_hulk", "burning_hulk")
    turrets = 0 if is_hulk else ordnance_turrets(target, game_state)

    # Massed turrets: +1 per non-crippled friendly ship in base contact (max +3)
    if all_ships and not is_hulk:
        bonus = get_massed_turret_bonus(target, all_ships)
        if bonus > 0:
            turrets += bonus
            game_state.add_log(
                f"  {target.name} massed turrets: +{bonus} "
                f"(total {turrets})")

    # s.28: turrets used against attack craft this phase can't fire at torpedoes
    if turrets > 0 and turrets_blocked(target, "torp"):
        game_state.add_log(f"  {target.name} turrets already used vs attack craft this phase")
        turrets = 0

    if turrets > 0:
        need = turret_hit_on(target, marker)
        turret_rolls = turret_dice(dice, target, turrets,
                                   need, f"{target.name} turrets vs torpedoes ({need}+)",
                                   game_state)
        turret_kills = sum(1 for d in turret_rolls if d >= need)
        result["turret_kills"] = turret_kills
        result["remaining_strength"] = max(0, marker.strength - turret_kills)
        game_state.add_log(f"{target.name} turrets destroy {turret_kills} torpedoes")
        mark_turrets_used(target, "torp", game_state)

    end_ordnance_attack(target, game_state)
    if result["remaining_strength"] <= 0:
        return result

    # Determine armor facing (Promethean Unguents barrage bombs always hit on 4+)
    promethean = promethean_barrage(marker)
    armor = 4 if promethean else target.armor_vs(marker.x, marker.y)
    if "mucous_membrane" in target.special_rules and not promethean:
        armor = min(6, armor + 1)      # Tyranid Mucous Membrane: torpedoes count Armour +1

    attack_rolls = dice.roll_d6(
        result["remaining_strength"],
        f"Torpedoes vs {target.name} (need {armor}+)")
    result["hits"] = sum(1 for d in attack_rolls if d >= armor)
    misses = len(attack_rolls) - result["hits"]
    if misses and (is_eldar_ordnance(marker) or (
            "dark_eldar" in (marker.special_rules or [])
            and marker.ordnance_type == OrdnanceType.TORPEDO_STANDARD.value)):
        # Eldar torpedoes must re-roll misses (MMS p.4); so must Dark Eldar
        # plasma torpedoes (their standard torpedoes, Xenos p.5)
        result["hits"] += sum(1 for d in dice.roll_d6(
            misses, f"Torpedoes re-roll misses (need {armor}+)") if d >= armor)

    # Torpedoes that scored hits are spent; the rest pass through and keep moving.
    result["remaining_strength"] = max(0, result["remaining_strength"] - result["hits"])
    if result["hits"] > 0 and not is_hulk:
        # Dark Eldar shadowfields (Xenos p.5): a save against each ordnance hit
        from .dark_eldar import shadowfield_saves
        saved = shadowfield_saves(dice, target, result["hits"], "torpedoes", game_state,
                                  (marker.x, marker.y))
        if saved:
            game_state.add_log(f"  {target.name} shadowfield saves {saved} torpedo hit(s)")
            result["hits"] -= saved

    if result["hits"] > 0 and is_boarding_torpedo(marker):
        game_state.add_log(
            f"Boarding torpedoes hit {target.name}: {result['hits']} hit-and-run "
            f"raid(s); {result['remaining_strength']} torp(s) pass through")
        result["raids"] = _boarding_torpedo_raids(
            marker, target, result["hits"], dice, game_state, brace_decision_fn)
    elif result["hits"] > 0 and promethean:
        # Promethean Unguents (Salamanders): no damage; a blast marker per hit,
        # fanned out like shield impacts, and half turrets vs the next ordnance
        # attack on it this turn
        from .combat import _place_shield_impacts
        game_state.add_log(
            f"Promethean barrage bombs hit {target.name} {result['hits']} time(s): "
            f"{result['hits']} blast marker(s), turrets halved for the next ordnance "
            f"attack this turn; {result['remaining_strength']} pass through")
        _place_shield_impacts(target, result["hits"], game_state, (marker.x, marker.y))
        fresh = game_state.get_ship_by_id(target.id) or target
        fresh.turrets_halved_turn = target.turrets_halved_turn = game_state.turn_number
        game_state.update_ship(fresh)
    elif result["hits"] > 0 and marker.ordnance_type == OrdnanceType.TORPEDO_LEECH.value:
        # Leech torpedoes: no damage; each hit an automatic Thrusters Damaged
        # crit, its extra damage not applied (Xenos p.5)
        game_state.add_log(f"Leech torpedoes hit {target.name} {result['hits']} time(s): "
                           f"{result['hits']} Thrusters Damaged crit(s), no damage; "
                           f"{result['remaining_strength']} pass through")
        if not is_hulk:
            from .combat import add_thrusters_crits
            add_thrusters_crits(target, result["hits"], game_state)
    elif result["hits"] > 0 and marker.ordnance_type == OrdnanceType.TORPEDO_MELTA.value:
        # Melta: no damage; each hit is an automatic Fire critical hit, even on
        # ships whose critical hit table has no Fire result. A hulk takes no damage.
        game_state.add_log(f"Melta torpedoes hit {target.name} {result['hits']} time(s): "
                           f"{result['hits']} Fire critical hit(s), no damage; "
                           f"{result['remaining_strength']} pass through")
        if not is_hulk:
            from .combat import add_fire_crits
            add_fire_crits(target, result["hits"], game_state)
        elif target.status == "drifting_hulk":
            # Owner ruling: a hulk hit by a melta salvo becomes a burning hulk
            fresh = game_state.get_ship_by_id(target.id) or target
            fresh.status = target.status = "burning_hulk"
            game_state.update_ship(fresh)
            game_state.add_log(f"  {target.name} (hulk) is set ablaze: now a burning hulk")
    elif result["hits"] > 0 and marker.ordnance_type == OrdnanceType.TORPEDO_VORTEX.value:
        game_state.add_log(f"Vortex torpedoes hit {target.name} {result['hits']} time(s): "
                           f"1 damage and an automatic critical hit each; "
                           f"{result['remaining_strength']} pass through")
        from .combat import apply_damage
        braced = target.special_order == SpecialOrder.BRACE_FOR_IMPACT.value
        apply_damage(target, result["hits"], dice, game_state,
                     ignores_shields=True, target_braced=braced,
                     attacker_key=marker.id, auto_crit=True)
    elif result["hits"] > 0 and marker.ordnance_type == OrdnanceType.TORPEDO_BARRAGE.value:
        game_state.add_log(
            f"Barrage bombs hit {target.name} {result['hits']} time(s) (stopped by shields); "
            f"{result['remaining_strength']} pass through")
        from .combat import apply_damage
        braced = target.special_order == SpecialOrder.BRACE_FOR_IMPACT.value
        apply_damage(target, result["hits"], dice, game_state,
                     ignores_shields=False, target_braced=braced,
                     attacker_key=marker.id, origin=(marker.x, marker.y))
    elif result["hits"] > 0:
        game_state.add_log(
            f"Torpedoes hit {target.name} for {result['hits']} damage (bypasses shields); "
            f"{result['remaining_strength']} torp(s) pass through")
        from .combat import apply_damage
        braced = target.special_order == SpecialOrder.BRACE_FOR_IMPACT.value
        apply_damage(target, result["hits"], dice, game_state,
                     ignores_shields=True, target_braced=braced,
                     attacker_key=marker.id)

    return result


def _boarding_torpedo_raids(marker: OrdnanceMarker, target: Ship, n_raids: int,
                            dice: DiceRoller, game_state: GameState,
                            brace_decision_fn) -> Dict:
    from .hit_and_run import resolve_raids
    target = game_state.get_ship_by_id(target.id) or target
    if target.special_order == SpecialOrder.BRACE_FOR_IMPACT.value:
        wanted, passed = True, True
        game_state.add_log(f"  {target.name} already braced — will roll to repel each raid")
    elif brace_decision_fn is not None:
        msg = (f"{target.name} is hit by {n_raids} boarding torpedo(es): "
               f"{n_raids} hit-and-run raid(s)!\n"
               f"Attempt Brace For Impact before the raids are rolled?\n"
               f"(A passed brace lets you roll 4+ to repel each raid)")
        wanted, passed = brace_decision_fn(target, msg, n_raids)
        target = game_state.get_ship_by_id(target.id) or target
    else:
        wanted, passed = False, False
    summary = resolve_raids(n_raids, target, passed, dice, game_state,
                            source_name="Boarding torpedo",
                            attacker_rules=marker.special_rules)
    summary["brace_wanted"] = wanted
    summary["brace_passed"] = passed
    return summary


@_true_viewed
def resolve_mine_contact(marker: OrdnanceMarker, ship: Ship,
                         dice: DiceRoller, game_state: GameState,
                         all_ships: List[Ship] = None) -> Dict:
    """
    Resolve a single mine detonating against a ship.

    Turret defense: roll the ship's effective turrets (plus massed turret bonus).
    - If ANY die scores 4+: mine attacks with 4D6 instead of 8D6.
    - Otherwise: mine attacks with 8D6.
    Mine damage ignores shields (core rules s.17; some rulebook printings say
    otherwise, which the booklet calls an error).
    Turret split (s.28): mines count with torpedoes, so turrets already used
    against attack craft this phase can't fire at a mine (Orks excepted); Ork
    turrets need 5+.
    """
    ship = _decoy_real(game_state, ship, marker)
    result = {"hits": 0, "attack_dice": 8}
    if "daemon_mine" in (marker.special_rules or []):
        # Daemon Blockade: this one reached a ship (no VP for the attacker)
        st = dict(game_state.scenario_state or {})
        st["daemon_detonated"] = st.get("daemon_detonated", 0) + 1
        game_state.scenario_state = st

    turrets = ordnance_turrets(ship, game_state)
    end_ordnance_attack(ship, game_state)

    # Massed turrets: +1 per non-crippled friendly ship in base contact (max +3)
    if all_ships:
        bonus = get_massed_turret_bonus(ship, all_ships)
        if bonus > 0:
            turrets += bonus
            game_state.add_log(
                f"  {ship.name} massed turrets: +{bonus} (total {turrets})")
    attack_dice = 8
    if turrets > 0 and turrets_blocked(ship, "torp"):
        game_state.add_log(f"  {ship.name} turrets already used vs attack craft this phase")
        turrets = 0

    if turrets > 0:
        need = turret_hit_on(ship, marker)
        turret_rolls = turret_dice(
            dice, ship, turrets, need, f"{ship.name} turrets vs mine (any {need}+ reduces to 4D6)",
            game_state)
        mark_turrets_used(ship, "torp", game_state)
        if any(r >= need for r in turret_rolls):
            attack_dice = 4
            game_state.add_log(
                "  Turrets reduce mine attack to 4D6")
        else:
            game_state.add_log(
                "  Turrets fail — mine attacks with 8D6")

    result["attack_dice"] = attack_dice

    # Bearing determines which armor face the mine hits
    armor = ship.armor_vs(marker.x, marker.y)

    attack_rolls = dice.roll_d6(attack_dice,
                                 f"Mine vs {ship.name} ({armor}+)")
    result["hits"] = sum(1 for r in attack_rolls if r >= armor)
    from .dark_eldar import shadowfield_saves
    result["hits"] -= shadowfield_saves(dice, ship, result["hits"], "mine", game_state,
                                        (marker.x, marker.y))

    if result["hits"] > 0 and "phage" in (marker.special_rules or []):
        # Tyranid phage mines (Xenos p.103): each hull hit is a Fire critical
        # instead of a point of damage, whatever the target's crit table
        # (reading: Brace's 4+ save still saves a hit)
        n = result["hits"]
        if ship.special_order == SpecialOrder.BRACE_FOR_IMPACT.value:
            saves = dice.roll_d6(n, f"{ship.name} brace saves vs phage mine (4+)")
            n -= sum(1 for r in saves if r >= 4)
        if n > 0:
            from .combat import add_fire_crits
            add_fire_crits(ship, n, game_state)
        game_state.add_log(f"  Phage mine: {n} Fire critical(s) on {ship.name}")
    elif result["hits"] > 0:
        from .combat import apply_damage
        braced = ship.special_order == SpecialOrder.BRACE_FOR_IMPACT.value
        apply_damage(ship, result["hits"], dice, game_state,
                     ignores_shields=True, target_braced=braced)
        game_state.add_log(
            f"  Mine: {result['hits']} hit(s) on {ship.name} (ignores shields)")

    return result


def resolve_bomber_interception(bomber_count: int,
                                 target: Ship,
                                 all_ships: List[Ship],
                                 dice: DiceRoller,
                                 game_state: GameState, marker=None) -> Dict:
    """
    Phase 1 turret interception: the target ship (plus massed turret bonus from
    non-crippled allies in base contact) fires at an incoming wave of attacking
    craft (bombers and assault boats) before they attack (core rules s.28).

    Each turret rolls D6; 4+ kills one marker (capped at bomber_count).
    Massed turret bonus applies here (long-range interception).
    Sets turrets_used_vs='craft' on the target so torpedo defence is blocked.

    Returns {"killed": int, "log": [str]}
    """
    turrets = ordnance_turrets(target, game_state)
    bonus = get_massed_turret_bonus(target, all_ships) if all_ships else 0
    turrets += bonus

    if turrets <= 0 or bomber_count <= 0:
        return {"killed": 0, "log": []}
    if turrets_blocked(target, "craft"):
        # s.28 "vice versa": turrets used against torpedoes / mines this phase
        return {"killed": 0, "log": [f"  {target.name} turrets already used vs "
                                     f"torpedoes / mines this phase: no shots at the attack craft"]}

    need = turret_hit_on(target, marker)
    rolls = turret_dice(
        dice, target, turrets, need,
        f"Phase 1 interception: {target.name} vs {bomber_count} attack craft ({need}+)",
        game_state)
    kills = min(sum(1 for r in rolls if r >= need), bomber_count)

    bonus_str = f" +{bonus} massed" if bonus else ""
    log = [
        f"  Phase 1 interception vs {target.name}: "
        f"{turrets} turrets{bonus_str}, "
        f"rolls {rolls} → {kills}/{bomber_count} attack craft destroyed"
    ]

    # Mark turrets as used vs craft this phase (blocks torpedo defence)
    mark_turrets_used(target, "craft", game_state)

    return {"killed": kills, "log": log}


@_true_viewed
def resolve_bomber_attack(marker: OrdnanceMarker, target: Ship,
                          dice: DiceRoller, game_state: GameState,
                          suppressed_by_fighter: bool = False,
                          bonus_attacks: int = 0) -> Dict:
    """
    Resolve bomber attack. D6 attacks per squadron vs lowest armor. Bypasses shields.

    Per XR rules:
    - Turret reduction uses base turrets ONLY; massed turret bonus does not apply.
    - Turret reduction always applies, even if turrets fired at torpedoes or mines this
      phase (owner ruling: only the shoot-down roll is blocked by s.28's "vice versa").

    Turret suppression modes:
      XR (default): suppressed_by_fighter=True → exactly 3 attacks, turrets bypassed.
      Remastered p.82: the wave's fighter bonus (waves.ship_attack_plan "bonus")
      is added once, as `bonus_attacks`, on top of one bomber's normal D6 -
      turrets (minimum 0 before the bonus).
    """
    target = _decoy_real(game_state, target, marker)
    result = {"attacks": 0, "hits": 0, "turret_reduction": 0, "suppressed": False}

    # Base turrets only — massed turret bonus does NOT apply to bomber attack reduction
    turret_reduction = ordnance_turrets(target, game_state)
    end_ordnance_attack(target, game_state)

    if marker.ordnance_type == OrdnanceType.FIGHTA_BOMMER.value:
        # Ork rules: Fighta-Bommerz make only D3+1 attacks per squadron, and
        # turrets cannot reduce them below 1 (Ork pilots always try to ram)
        mark_turrets_used(target, "craft", game_state)
        roll = dice.roll_d3(f"Fighta-Bommerz attacks on {target.name} (D3+1)")
        total_attacks = max(1, roll + 1 - turret_reduction)
        result["turret_reduction"] = turret_reduction
        game_state.add_log(f"  Fighta-Bommerz: D3+1 = {roll + 1} - {turret_reduction} "
                           f"turrets = {total_attacks} attack(s) (minimum 1)")
    elif suppressed_by_fighter:
        # XR mode: fighter suppression gives this bomber exactly 3 attacks,
        # ignoring turrets; 4 for bombers that re-roll their attacks (s.27:
        # Eldar, MMS p.4)
        from .waves import bombers_reroll
        total_attacks = 4 if bombers_reroll(marker.special_rules) else 3
        result["suppressed"] = True
        result["turret_reduction"] = 0
        game_state.add_log(
            f"  Fighter suppression: {marker.ordnance_type} gets 3 attacks "
            f"(turrets bypassed)")
    else:
        # Mark turrets as used vs craft so torpedo defence knows (owner ruling:
        # the attack reduction applies even after turrets fired at torpedoes)
        mark_turrets_used(target, "craft", game_state)

        attack_roll = dice.roll_d6(1, f"Bomber attacks on {target.name}")[0]
        attack_roll = _bomber_attack_reroll(marker, target, attack_roll, bonus_attacks,
                                            dice, game_state)
        total_attacks = max(0, attack_roll - turret_reduction)
        if bonus_attacks > 0:
            # Remastered p.82: the wave's fighters add their attacks on top
            total_attacks += bonus_attacks
            game_state.add_log(
                f"  Remastered suppression: roll {attack_roll} - {turret_reduction} "
                f"turrets + {bonus_attacks} from the wave's fighters "
                f"= {total_attacks} attacks")

        result["turret_reduction"] = turret_reduction

    if "mucous_membrane" in target.special_rules:
        # Tyranid Mucous Membrane: bombers make one attack fewer (reading:
        # Fighta-Bommerz keep their minimum of one)
        floor = 1 if marker.ordnance_type == OrdnanceType.FIGHTA_BOMMER.value else 0
        total_attacks = max(floor, total_attacks - 1)
        game_state.add_log(f"  {target.name}'s mucous membrane: -1 attack")
    result["attacks"] = total_attacks

    if total_attacks > 0:
        armor = target.lowest_armor_value
        hit_rolls = dice.roll_d6(total_attacks, f"Bomber hits vs {target.name} ({armor}+)")
        result["hits"] = sum(1 for d in hit_rolls if d >= armor)
        from .dark_eldar import shadowfield_saves
        saved = shadowfield_saves(dice, target, result["hits"], "bombers", game_state,
                                  (marker.x, marker.y))
        if saved:
            game_state.add_log(f"  {target.name} shadowfield saves {saved} bomber hit(s)")
            result["hits"] -= saved

        if result["hits"] > 0:
            from .combat import apply_damage
            braced = target.special_order == SpecialOrder.BRACE_FOR_IMPACT.value
            apply_damage(target, result["hits"], dice, game_state,
                         ignores_shields=True, target_braced=braced,
                         attacker_key=marker.id)
            game_state.add_log(f"Bombers hit {target.name} for {result['hits']} damage")

    return result


def _bomber_attack_reroll(marker: OrdnanceMarker, target: Ship, roll: int, bonus: int,
                          dice: DiceRoller, game_state: GameState) -> int:
    """Eldar bombers may re-roll the attack run dice (MMS p.4: their number of
    attacks), Dark Eldar bombers too (owner ruling); the second roll stands. A human owner is asked
    (`GameState.bomber_reroll_hook`, with "Auto"); the AI and "Auto" re-roll
    when a fresh D6 is worth more expected VP (waves.best_bomber_reroll)."""
    from .waves import bombers_reroll, best_bomber_reroll
    if (marker.ordnance_type != OrdnanceType.BOMBER.value
            or not bombers_reroll(marker.special_rules)):
        return roll
    best = best_bomber_reroll(roll, target, game_state, bonus)
    hook = getattr(game_state, "bomber_reroll_hook", None)
    answer = hook(marker.owner_player, target, roll, best) if hook is not None else None
    use = best if answer is None else bool(answer)
    if not use:
        return roll
    new = dice.roll_d6(1, f"Bombers re-roll attacks on {target.name}")[0]
    game_state.add_log(f"  Bombers re-roll their attacks: {roll} -> {new}")
    return new


def resolve_fighter_intercept(fighter: OrdnanceMarker,
                              target: OrdnanceMarker,
                              dice: DiceRoller,
                              game_state: GameState) -> Dict:
    """
    Resolve fighter vs ordnance contact. Fighters MUST intercept.

    Fighter vs torpedo/missile: BOTH removed. Entire salvo destroyed regardless of strength.
    Fighter vs attack craft: mutual destruction. Resilient saves apply.
    Fighter vs fighter: mutual destruction. Resilient saves apply.
    Fighter vs mine: both removed.

    Returns {"fighter_removed": bool, "target_removed": bool}
    """
    result = {"fighter_removed": True, "target_removed": True}

    is_torpedo = is_torpedo_salvo(target)

    if is_torpedo:
        # One fighter marker destroys the ENTIRE torpedo salvo
        # Both the fighter and the full salvo are removed
        game_state.add_log(
            f"Fighter intercepts {target.ordnance_type} "
            f"Str {target.strength} - entire salvo destroyed!")

        # Fighter resilient save
        if resilient_save_roll(fighter, target, dice, "fighter"):
            result["fighter_removed"] = False
            game_state.add_log("  Fighter passes resilient save, survives!")

    else:
        # Fighter vs attack craft: mutual destruction
        game_state.add_log(
            f"Fighter intercepts {target.ordnance_type} - mutual destruction")

        # Fighter resilient save
        if resilient_save_roll(fighter, target, dice, "fighter"):
            result["fighter_removed"] = False
            game_state.add_log("  Fighter passes resilient save!")

        # Target resilient save
        if resilient_save_roll(target, fighter, dice, target.ordnance_type):
            result["target_removed"] = False
            game_state.add_log(
                f"  {target.ordnance_type} passes resilient save!")

        # s.23: if both pass, they must keep interacting and, unable to save
        # twice in a phase (an Eldar fighter: twice against the same wave),
        # both are removed
        if not result["fighter_removed"] and not result["target_removed"]:
            result["fighter_removed"] = result["target_removed"] = True
            game_state.add_log("  Both passed their saves: they interact again and "
                               "both are removed")

    return result


MMS_FIGHTER_SAVE = 4


def mms_fighter(marker: OrdnanceMarker) -> bool:
    """Eldar fighters (MMS p.4) and, by owner ruling (2026-12-03), Dark Eldar
    fighters (Raptors): a 4+ save against each enemy wave they encounter, and
    each fighter of a wave intercepts once before survivors intercept again
    (waves.rotate_saved_fighter)."""
    rules = getattr(marker, "special_rules", None) or []
    return (marker.ordnance_type == OrdnanceType.FIGHTER.value
            and ("eldar_mms" in rules or "dark_eldar" in rules))


def wave_key(marker: OrdnanceMarker) -> str:
    """The enemy 'wave' an Eldar fighter saves against: its wave, or the lone
    marker (a CAP squadron, a torpedo salvo) itself."""
    return marker.wave_id or marker.id


def resilient_save_roll(marker: OrdnanceMarker, opponent: OrdnanceMarker,
                        dice: DiceRoller, label: str) -> bool:
    """A resilient save when `marker` meets `opponent` (s.23): once per phase
    (`resilient_used`; reset each turn); Eldar / Dark Eldar fighters 4+ once
    against each enemy wave (`saved_vs`, MMS p.4). True if passed."""
    if mms_fighter(marker):
        key = wave_key(opponent)
        if key in (marker.saved_vs or []):
            return False
        need = MMS_FIGHTER_SAVE
        if dice.roll_d6(1, f"Eldar fighter save vs this wave ({need}+)")[0] >= need:
            marker.saved_vs = list(marker.saved_vs or []) + [key]
            marker.resilient_used = True
            return True
        return False
    if marker.resilient_save > 0 and not marker.resilient_used:
        if dice.roll_d6(1, f"Resilient save for {label} ({marker.resilient_save}+)")[0] \
                >= marker.resilient_save:
            marker.resilient_used = True
            return True
    return False


def rotate_saved_fighter(markers: List[OrdnanceMarker], fighter: OrdnanceMarker,
                         removed=frozenset()) -> None:
    """MMS p.4: "each Eldar fighter gets to intercept once before any extra
    interceptions take place by surviving fighters". An Eldar / Dark Eldar
    fighter leading its wave that survived an interception by its save moves
    behind the wave's other fighters (still ahead of its other craft, s.25);
    a fighter not in a wave, or not leading, is left as it is."""
    if not fighter.wave_id or not mms_fighter(fighter) or not fighter.saved_vs:
        return
    from .waves import members
    ms = members(markers, fighter.wave_id, removed)
    if not ms or ms[0].id != fighter.id:
        return
    k = 1
    while k < len(ms) and is_fighter_type(ms[k]):
        k += 1
    if k <= 1:
        return
    for i, m in enumerate(ms[1:k] + [ms[0]] + ms[k:]):
        m.wave_order = i


def check_ordnance_contact(marker1: OrdnanceMarker,
                           marker2: OrdnanceMarker) -> bool:
    """Check if two ordnance markers are in contact."""
    dist = math.sqrt((marker1.x - marker2.x)**2 + (marker1.y - marker2.y)**2)
    return dist <= 2.5  # roughly base contact for ordnance markers


def is_fighter_type(marker: OrdnanceMarker) -> bool:
    """Check if an ordnance marker acts as a fighter (intercepts ordnance).

    Mantas are bombers (resilient), not fighters — they do not intercept.
    """
    return "fighter" in craft_roles(marker.ordnance_type)


def is_torpedo_salvo(marker: OrdnanceMarker) -> bool:
    """A torpedo marker (any torpedo type); torpedo bombers are attack craft."""
    return ("torpedo" in marker.ordnance_type
            and marker.ordnance_type != OrdnanceType.TORPEDO_BOMBER.value)


def friendly_ordnance_contact(m1: OrdnanceMarker, m2: OrdnanceMarker) -> Optional[str]:
    """What happens when two markers of the same player touch:
    "collide" (two torpedo salvos detonate, s.16), "intercept" (a fighter
    intercepts torpedoes, friend or foe, s.19), or None (no interaction).
    Bombers and assault boats avoid ordnance other than enemy fighters
    (s.20, s.22); mines ignore all ordnance except enemy fighters (s.17);
    boarding and seeking torpedoes ignore friendly attack craft (s.16)."""
    t1, t2 = is_torpedo_salvo(m1), is_torpedo_salvo(m2)
    if t1 and t2:
        return "collide"
    for f, t, t_is_torp in ((m1, m2, t2), (m2, m1, t1)):
        if is_fighter_type(f) and t_is_torp and not ignores_friendly(t):
            return "intercept"
    return None


def _interaction_pass(ordnance, to_remove, logs, dice, game_state, is_lead):
    """One pass over every pair of touching markers; markers in a wave only
    interact while they lead it."""
    for i, m1 in enumerate(ordnance):
        if m1.id in to_remove:
            continue
        if m1.cap_ship_id:
            continue  # CAP fighters intercept via ship contact, not open-space interactions
        for j, m2 in enumerate(ordnance):
            if i >= j or m2.id in to_remove or m1.id in to_remove:
                continue
            if m2.cap_ship_id:
                continue  # same for the other marker
            if m1.wave_id and m1.wave_id == m2.wave_id:
                continue  # a wave's own squadrons
            if not (is_lead(m1, ordnance, to_remove) and is_lead(m2, ordnance, to_remove)):
                continue
            same_player = (m1.owner_player == m2.owner_player)
            if same_player:
                kind = friendly_ordnance_contact(m1, m2)
                if kind is None or not check_ordnance_contact(m1, m2):
                    continue
                rm1, rm2 = True, True
                if kind == "intercept":
                    # A friendly fighter intercepts a torpedo salvo (s.19);
                    # a resilient fighter may save
                    fighter = m1 if is_fighter_type(m1) else m2
                    salvo = m2 if fighter is m1 else m1
                    if resilient_save_roll(fighter, salvo, dice, "fighter vs friendly torpedoes"):
                        rotate_saved_fighter(ordnance, fighter, to_remove)
                        if fighter is m1:
                            rm1 = False
                        else:
                            rm2 = False
                logs.append(
                    f"  Friendly fire: {m1.ordnance_type} vs {m2.ordnance_type}")
                if rm1:
                    to_remove.add(m1.id)
                if rm2:
                    to_remove.add(m2.id)
                continue

            if not check_ordnance_contact(m1, m2):
                continue

            # Fighter vs anything: compulsory intercept
            m1_is_fighter = is_fighter_type(m1)
            m2_is_fighter = is_fighter_type(m2)

            if m1_is_fighter or m2_is_fighter:
                # Fighter vs anything (fighter vs fighter: mutual destruction
                # with resilient saves)
                f, t = (m1, m2) if m1_is_fighter else (m2, m1)
                result = resolve_fighter_intercept(f, t, dice, game_state)
                if result["fighter_removed"]:
                    to_remove.add(f.id)
                if result["target_removed"]:
                    to_remove.add(t.id)
                # MMS: an Eldar fighter that survived goes behind its wave's
                # other fighters (each intercepts once before survivors again)
                for m in (f, t):
                    if m.id not in to_remove:
                        rotate_saved_fighter(ordnance, m, to_remove)

            else:
                # Daemon Blockade: a daemon mine destroys any enemy ordnance
                # but fighters it meets and isn't removed itself
                d1 = "daemon_mine" in (m1.special_rules or [])
                d2 = "daemon_mine" in (m2.special_rules or [])
                if d1 != d2:
                    gone = m2 if d1 else m1
                    to_remove.add(gone.id)
                    logs.append(f"A daemon mine destroys {gone.ordnance_type}")
                    continue
                # Non-fighter vs non-fighter (e.g. torpedo vs torpedo)
                # Both torpedo salvos are destroyed on contact
                is_torp1 = is_torpedo_salvo(m1)
                is_torp2 = is_torpedo_salvo(m2)
                if is_torp1 and is_torp2:
                    to_remove.add(m1.id)
                    to_remove.add(m2.id)
                    logs.append(
                        "Torpedo salvos collide and detonate!")



def resolve_ordnance_interactions(game_state: GameState,
                                   dice: DiceRoller) -> List[str]:
    """
    Resolve all ordnance-vs-ordnance interactions after movement.
    Fighters intercept enemy ordnance they contact (compulsory).
    Torpedo salvos that contact each other are both destroyed.
    Between friendly markers see friendly_ordnance_contact.
    Returns log messages.
    """
    logs = []
    to_remove = set()

    ordnance = [OrdnanceMarker.from_dict(o) for o in game_state.ordnance]
    from .waves import is_lead

    # Waves interact one squadron at a time from the lead (s.25): repeat until
    # nothing more happens, so the next squadron of a wave meets what's left
    def state():
        return (len(to_remove), sum(1 for m in ordnance if m.resilient_used),
                sum(len(m.saved_vs or []) for m in ordnance),
                tuple(m.wave_order for m in ordnance))
    while True:
        before = state()
        _interaction_pass(ordnance, to_remove, logs, dice, game_state, is_lead)
        if state() == before:
            break

    # Remove destroyed ordnance and persist state changes on survivors
    # (resilient_used flag may have been set on markers that survived)
    surviving = {m.id: m for m in ordnance if m.id not in to_remove}
    if to_remove:
        game_state.ordnance = [
            surviving[o["id"]].to_dict() if o["id"] in surviving else o
            for o in game_state.ordnance
            if o["id"] not in to_remove]
        logs.append(f"  {len(to_remove)} ordnance markers removed")
    elif any(m.resilient_used or m.saved_vs for m in ordnance):
        # No removals but saves / wave order changed — persist them
        id_to_marker = {m.id: m for m in ordnance}
        game_state.ordnance = [
            id_to_marker[o["id"]].to_dict() if o["id"] in id_to_marker else o
            for o in game_state.ordnance]

    return logs


def check_ordnance_vs_blast(marker: OrdnanceMarker,
                            blast_markers: List[BlastMarker],
                            dice: DiceRoller) -> bool:
    """Check if ordnance moving through blast markers is destroyed (D6=6). Returns True if destroyed."""
    # Promethean Unguents: Thunderhawks move through blast markers without a roll
    if (marker.ordnance_type == OrdnanceType.THUNDERHAWK.value
            and "chapter_tactic:promethean_unguents" in (marker.special_rules or [])):
        return False
    for bm in blast_markers:
        dist = math.sqrt((marker.x - bm.x)**2 + (marker.y - bm.y)**2)
        if dist < 2.0:
            need = 5 if marker.ordnance_type == OrdnanceType.TORPEDO_SEEKING.value else 6
            roll = dice.roll_d6(1, f"Ordnance through blast marker ({need}+ = destroyed)")[0]
            return roll >= need
    return False


def check_ordnance_vs_blast_contact(dice: DiceRoller) -> bool:
    """Modern / Remastered blast markers: ordnance attacking a ship in contact
    with blast markers is treated as moving through them: destroyed on a 6."""
    return dice.roll_d6(1, "Ordnance attacking a ship in blast markers (6 = destroyed)")[0] == 6


_TORP_LIKE = {
    OrdnanceType.TORPEDO_STANDARD.value,
    OrdnanceType.TORPEDO_SHORT_BURN.value,
    OrdnanceType.TORPEDO_BARRAGE.value,
    OrdnanceType.TORPEDO_GUIDED_LD.value,
    OrdnanceType.TORPEDO_SEEKING.value,
    OrdnanceType.TORPEDO_MELTA.value,
    OrdnanceType.TORPEDO_VORTEX.value,
    OrdnanceType.TORPEDO_BOARDING.value,
    OrdnanceType.TORPEDO_GUIDED.value,
    OrdnanceType.TORPEDO_BOARDING_GUIDED.value,
    OrdnanceType.MINE_FIELD.value,
}

_ATTACK_CRAFT = {
    OrdnanceType.FIGHTER.value,
    OrdnanceType.BOMBER.value,
    OrdnanceType.ASSAULT_BOAT.value,
    OrdnanceType.TORPEDO_BOMBER.value,
    OrdnanceType.MANTA.value,
    OrdnanceType.BARRACUDA.value,
    OrdnanceType.THUNDERHAWK.value,
    OrdnanceType.GUN_CUTTER.value,
    OrdnanceType.FIGHTA_BOMMER.value,
}

# Ordnance types that navigate around planets (no auto-destroy on planet contact).
# Attack craft and guided boarding torps qualify; standard torps and mines do not.
_PLANET_IMMUNE = _ATTACK_CRAFT | {
    OrdnanceType.TORPEDO_BOARDING_GUIDED.value,
}


def check_ordnance_vs_phenomena(marker: OrdnanceMarker,
                                 phenomena,
                                 dice: DiceRoller, start=None) -> Tuple[bool, str]:
    """
    Check if ordnance is destroyed by terrain phenomena.

    Standard torpedoes / mines:
        asteroid fields, planets, warp rifts = auto-destroyed
        gas/dust cloud = D6=6 destroys
    Guided boarding torpedoes:
        asteroid fields, warp rifts = auto-destroyed
        planets = no effect (navigate around)
        gas/dust cloud = D6=6 destroys
    Attack craft (fighters, bombers, assault boats, Manta, Barracuda, torpedo bombers):
        asteroid field = D6=6 destroys
        warp rift = auto-destroyed
        planets = no effect
        gas/dust cloud = D6=6 destroys (owner ruling)

    start: where the marker began this move; with it, terrain anywhere along
    the move counts (s.39: craft "which move through an asteroid field"),
    e.g. bombers launched from a carrier parked inside one. Without it only
    where the marker ends.

    Returns (destroyed: bool, reason: str).
    """
    is_torp = marker.ordnance_type in _TORP_LIKE
    is_craft = marker.ordnance_type in _ATTACK_CRAFT
    if not is_torp and not is_craft:
        return False, ""

    planet_immune = marker.ordnance_type in _PLANET_IMMUNE

    # Approximate marker half-size for terrain contact (circular bounding radius)
    marker_r = TORP_BODY_HALF_W_CM if is_torp else ATTACK_CRAFT_HALF_SIDE_CM

    if start is not None:
        sx, sy = start
        n = max(1, int(math.hypot(marker.x - sx, marker.y - sy) / 0.5))
        points = [(sx + (marker.x - sx) * k / n, sy + (marker.y - sy) * k / n)
                  for k in range(n + 1)]
    else:
        points = [(marker.x, marker.y)]

    for p in phenomena:
        if "planet" in p.phenomenon_type and p.radius > 0:
            in_contact = any(math.hypot(x - p.x, y - p.y) <= p.radius + marker_r
                             for x, y in points)
        else:
            in_contact = any(abs(x - p.x) <= p.width / 2 + marker_r and
                             abs(y - p.y) <= p.height / 2 + marker_r for x, y in points)

        if not in_contact:
            continue

        ptype = p.phenomenon_type

        if is_craft:
            if ptype == "asteroid_field":
                roll = dice.roll_d6(1, "Attack craft in asteroid field (6=destroyed)")[0]
                if roll == 6:
                    return True, "asteroid_field"
            elif ptype == "warp_rift":
                return True, ptype
            elif ptype == "gas_dust_cloud":
                # Owner ruling: attack craft in a gas / dust cloud are destroyed
                # on a 6, like torpedoes ("may destroy ordnance")
                roll = dice.roll_d6(1, "Attack craft in dust cloud (6=destroyed)")[0]
                if roll == 6:
                    return True, "gas_dust_cloud"
            # Planets have no effect on attack craft
        else:
            # Torpedoes and mines
            if "planet" in ptype:
                if not planet_immune:
                    return True, ptype
                # guided boarding torps navigate around planets
            elif ptype in ("asteroid_field", "warp_rift"):
                return True, ptype
            elif ptype == "gas_dust_cloud":
                roll = dice.roll_d6(1, "Ordnance through dust cloud (6=destroyed)")[0]
                if roll == 6:
                    return True, "gas_dust_cloud"

    return False, ""


def compute_torpedo_launch_exempt(launcher: Ship,
                                   game_state: GameState) -> List[str]:
    """Ship IDs the torpedoes launched by `launcher` pass through: the launcher
    and every friendly ship in contiguous base contact with it when they are
    fired (s.15-16: "fire its torpedoes 'through' an allied ship ... in base
    contact"; combined salvos "will not hit vessels in contiguous base
    contact"). combined_exempt() does the same for a combining group."""
    return combined_exempt([launcher], game_state)


def combined_exempt(launchers: List[Ship], game_state: GameState) -> List[str]:
    from .boarding import ships_in_base_contact
    friends = [s for s in game_state.get_ships()
               if s.player == launchers[0].player and not s.is_destroyed and not s.is_disengaged]
    chain = {s.id for s in launchers}
    grew = True
    while grew:
        grew = False
        for s in friends:
            if s.id in chain:
                continue
            if any(ships_in_base_contact(s, o) for o in friends if o.id in chain):
                chain.add(s.id)
                grew = True
    return sorted(chain)


def mine_launch_strength(ship: Ship, weapon: Dict) -> int:
    """Mines a launcher lays now (s.17: one per launcher a turn), halved
    (rounding up) when crippled and again when braced, as all ordnance (s.15)."""
    n = weapon.get("strength", 0) or 0
    if ship.is_crippled:
        n = ship.crippled_value(n)
    if ship.special_order == "brace_for_impact":
        n = (n + 1) // 2
    if armament_halved(ship):
        n = (n + 1) // 2         # Navigate the Storm: armaments at half strength (answer 14)
    return n


@_rec.logged("launch", lambda r, A: (A["gs"], dict(
    ship=A["ship"].id, weapon=_rec.weapon_label(A["ship"], A["weapon"]), what="mines",
    markers=[m.id for m in r or []])))
def lay_mines(ship: Ship, weapon: Dict, gs: GameState) -> List[OrdnanceMarker]:
    """Launch one mine per mine launcher (s.17) at the end of the shooting
    phase, placed on the ship's base; they move 10cm towards the nearest enemy
    vessel in every ordnance phase. Unloads the ship (mark_launched). Returns
    the markers."""
    fresh = gs.get_ship_by_id(ship.id) or ship
    if not fresh.ordnance_loaded_mines:
        return []
    from .low_orbit import launch_forbidden
    if launch_forbidden(fresh, "mine"):
        gs.add_log(f"{fresh.name}: mines can't be laid in low orbit")
        return []
    n = mine_launch_strength(fresh, weapon)
    exempt = compute_torpedo_launch_exempt(fresh, gs)
    out = []
    for i in range(n):
        m = OrdnanceMarker(
            id=f"mine_{fresh.id}_{gs.turn_number}_{i}_{gs.next_serial()}",
            ordnance_type=OrdnanceType.MINE_FIELD.value, owner_player=fresh.player,
            launched_by=fresh.id, x=fresh.x + (i - n / 2) * 1.5, y=fresh.y,
            heading=fresh.heading, strength=1, speed=weapon.get("mine_speed", 10),
            launched_turn=gs.turn_number, launch_exempt_ships=list(exempt),
            special_rules=(["phage"] if "phage_mines" in fresh.special_rules else []))
        gs.add_ordnance(m)
        out.append(m)
    fresh.mark_launched("mines")
    gs.update_ship(fresh)
    gs.add_log(f"{fresh.name} lays {n} mine(s)")
    return out


def reload_ship_ordnance(ship: Ship) -> List[str]:
    """Reload a ship's ordnance (Reload Ordnance order effect).

    Sets ordnance_loaded_torps True if the ship has torpedo weapons;
    sets ordnance_loaded_craft True if it has launch bay weapons.
    Returns log lines describing what was reloaded. Mutates `ship` in place;
    the caller is responsible for persisting via gs.update_ship.
    """
    has_torps = any(w.get("weapon_type") == "torpedo" for w in ship.weapons)
    has_bays = any(w.get("weapon_type") == "launch_bay" for w in ship.weapons)
    has_mines = any(w.get("weapon_type") == "mine_launcher" for w in ship.weapons)
    reloaded = []
    if has_torps and not ship.ordnance_loaded_torps:
        ship.ordnance_loaded_torps = True
        reloaded.append("torpedoes")
    if has_bays and not ship.ordnance_loaded_craft:
        ship.ordnance_loaded_craft = True
        reloaded.append("attack craft")
    if has_mines and not ship.ordnance_loaded_mines:
        ship.ordnance_loaded_mines = True
        reloaded.append("mines")
    if "armageddon_spent" in ship.special_rules:
        # the Planet Killer's Armageddon Gun recharges on Reload Ordnance
        ship.special_rules = [r for r in ship.special_rules if r != "armageddon_spent"]
        reloaded.append("the Armageddon Gun")
    if reloaded:
        return [f"{ship.name}: Reload Ordnance — reloaded {' & '.join(reloaded)}"]
    if has_torps or has_bays or has_mines:
        return [f"{ship.name}: Reload Ordnance — ordnance already loaded"]
    return []



def torpedo_split_error(total: int, first: int, heading1: float,
                        heading2: Optional[float]) -> Optional[str]:
    """Splitting Torpedo Salvos (s.16): a single ship firing strength 7 or more
    may split into two salvos going in different directions, neither with fewer
    than three torpedoes. Returns an error message, or None if allowed.
    first == total means no split."""
    if first == total:
        return None
    if total < 7:
        return f"Only salvos of strength 7 or more can be split (this is {total})."
    if first < 3 or total - first < 3:
        return (f"Each salvo needs at least 3 torpedoes "
                f"(Str {first} + {total - first}).")
    if heading2 is None or abs(signed_angle_diff(heading1, heading2)) < 0.5:
        return "The two salvos must go in different directions."
    return None


def torpedo_launch_strength(ship: Ship, weapon: Dict,
                            dice: Optional[DiceRoller] = None) -> Tuple[int, Optional[int]]:
    """Strength of a salvo launched now: (strength, rolled). A random strength
    (strength_dice, e.g. Ork Torps S D6) is rolled just before launching (owner
    ruling); then it is halved (rounding up) if the ship is crippled, and again
    if it is braced, as for any ordnance (s.15)."""
    rolled = None
    if weapon.get("strength_dice") and dice is not None:
        from .combat import roll_dice_value
        rolled = roll_dice_value(weapon["strength_dice"], dice,
                                 f"{ship.name} {weapon['name']} strength")
        from .ork_clans import reroll_random            # Bad Moons, More Dakka!
        from . import recorder as _r
        rolled = reroll_random(ship, weapon, rolled, dice, _r.current_gs(),
                               f"{ship.name} {weapon['name']} strength")
        rolled = max(0, rolled - weapon.get("penalty", 0))     # space hulk crits
        strength = rolled
    else:
        strength = weapon["strength"]
    if ship.is_crippled:
        strength = ship.crippled_value(strength)
    from .star_forts import under_order
    if under_order(ship, SpecialOrder.BRACE_FOR_IMPACT.value):    # (a basilica: its quadrants')
        strength = (strength + 1) // 2
    if armament_halved(ship):
        strength = (strength + 1) // 2   # Navigate the Storm (sign-off answer 14)
    return strength, rolled


def boarding_ok(weapon: Dict, boarding: bool) -> bool:
    """Boarding torpedoes only from launchers that carry them."""
    return bool(boarding and weapon.get("boarding_torpedoes")
                and weapon.get("torpedo_type", "standard") != "guided")


# Torpedo types a ship can buy or roll for (s.16) that the engine plays.
# Carried in addition to the launcher's own types (owner ruling); the ship
# has the special rule "torpedo_type:<key>".
EXTRA_TORPEDO_TYPES = {
    "short_burn": (OrdnanceType.TORPEDO_SHORT_BURN.value, "Short burn torpedoes (40cm, out of fuel on a 6)"),
    "barrage": (OrdnanceType.TORPEDO_BARRAGE.value, "Barrage bombs (hits stopped by shields)"),
    "guided": (OrdnanceType.TORPEDO_GUIDED_LD.value, "Guided torpedoes (turn 45° on a Leadership test)"),
    "seeking": (OrdnanceType.TORPEDO_SEEKING.value, "Seeking torpedoes (home on the nearest enemy; once per game)"),
    "melta": (OrdnanceType.TORPEDO_MELTA.value, "Melta torpedoes (Fire crit per hit, no damage; once per game)"),
    "vortex": (OrdnanceType.TORPEDO_VORTEX.value, "Vortex torpedoes (1 damage + automatic crit per hit; once per game)"),
    # Ordo Hereticus Inferno Torpedoes: melta torpedoes usable any number of times
    "inferno": (OrdnanceType.TORPEDO_MELTA.value, "Inferno torpedoes (melta: Fire crit per hit, no damage)"),
    # Dark Eldar (Xenos p.5): every Dark Eldar torpedo launcher also carries them
    "leech": (OrdnanceType.TORPEDO_LEECH.value, "Leech torpedoes (Thrusters Damaged crit per hit, no damage)"),
}
ONCE_PER_GAME_TORPEDOES = ("seeking", "melta", "vortex")
# Game-start torpedo rolls (ship rule "torpedo_roll:<table>"), rolled per ship
TORPEDO_ROLL_TABLES = {
    "d3_anointed": ["seeking", "melta", "vortex"],                       # Chaos, Imperial Navy
    "d6_refitted": ["short_burn", "barrage", "guided", "seeking", "melta", "vortex"],  # AdMech, RT, Orks
}


def unused_once_torpedoes(ship) -> List[str]:
    return [k for k in ship_torpedo_types(ship) if k in ONCE_PER_GAME_TORPEDOES
            and k not in (getattr(ship, "once_torps_used", None) or [])]


def roll_torpedo_types(game_state: GameState, dice: DiceRoller,
                       ai_dice: Optional[DiceRoller] = None) -> List[str]:
    """Game start: each ship with a "torpedo_roll:<table>" rule rolls for its
    extra torpedo type (Anointed Munitions D3; Refitted / Looted Torpedoes D6).
    ai_dice rolls for AI-controlled ships."""
    logs = []
    for i, d in enumerate(game_state.ships):
        ai = game_state.ai_spectator or game_state.ai_player == d.get("player")
        roller = ai_dice if (ai and ai_dice is not None) else dice
        rules = list(d.get("special_rules", []))
        rolls = [r for r in rules if r.startswith("torpedo_roll:")]
        for r in rolls:
            table = TORPEDO_ROLL_TABLES.get(r.split(":", 1)[1])
            if not table:
                continue
            if len(table) == 3:
                n = roller.roll_d3(f"{d.get('name')} torpedo type (D3)")
            else:
                n = roller.roll_d6(1, f"{d.get('name')} torpedo type (D6)")[0]
            kind = table[n - 1]
            rules.remove(r)
            rules.append(f"torpedo_type:{kind}")
            logs.append(f"{d.get('name')} rolls {n}: {EXTRA_TORPEDO_TYPES[kind][1]}")
        if rolls:
            game_state.ships[i] = {**d, "special_rules": rules}
    return logs
SHORT_BURN_SPEED = 40


def ship_torpedo_types(ship) -> List[str]:
    return [r.split(":", 1)[1] for r in (getattr(ship, "special_rules", None) or [])
            if r.startswith("torpedo_type:") and r.split(":", 1)[1] in EXTRA_TORPEDO_TYPES]


def torpedo_kind_options(ship, weapon: Dict, hit_and_run: bool = True) -> List[Tuple[str, str]]:
    """(kind, label) loads a launcher may fire: standard, boarding where the
    profile lists it, and any bought or rolled torpedo types. Guided launchers
    (Tau missiles) fire only themselves."""
    if weapon.get("torpedo_type") == "guided":
        return [("standard", "Guided missiles")]
    kinds = [("standard", "Standard torpedoes")]
    if (weapon.get("boarding_torpedoes") and hit_and_run
            and "no_boarding_torps" not in (getattr(ship, "special_rules", None) or [])):
        kinds.append(("boarding", "Boarding torpedoes (1 hit-and-run raid per hit)"))
    used = getattr(ship, "once_torps_used", None) or []
    kinds += [(k, EXTRA_TORPEDO_TYPES[k][1]) for k in ship_torpedo_types(ship)
              if k not in used]
    return kinds


def mark_once_torpedoes_used(ship, kind: str, game_state: GameState) -> None:
    """Seeking, melta and vortex torpedoes: one salvo per ship per game."""
    if kind in ONCE_PER_GAME_TORPEDOES:
        fresh = game_state.get_ship_by_id(ship.id) or ship
        if kind not in fresh.once_torps_used:
            fresh.once_torps_used = list(fresh.once_torps_used) + [kind]
            game_state.update_ship(fresh)
        ship.once_torps_used = fresh.once_torps_used


def torpedo_ordnance_type(weapon: Dict, boarding: bool = False, kind: str = "") -> str:
    if weapon.get("torpedo_type") == "guided":
        return OrdnanceType.TORPEDO_GUIDED.value
    if kind == "boarding":
        boarding = True
    if boarding_ok(weapon, boarding):
        return OrdnanceType.TORPEDO_BOARDING.value
    if kind in EXTRA_TORPEDO_TYPES:
        return EXTRA_TORPEDO_TYPES[kind][0]
    return OrdnanceType.TORPEDO_STANDARD.value


def torpedo_speed_for(weapon: Dict, o_type: str) -> float:
    if o_type == OrdnanceType.TORPEDO_SHORT_BURN.value:
        return SHORT_BURN_SPEED
    return weapon.get("torpedo_speed", TORPEDO_SPEED_DEFAULT)


def torpedo_kind_name(o_type: str) -> str:
    return {OrdnanceType.TORPEDO_GUIDED.value: "guided missiles",
            OrdnanceType.TORPEDO_BOARDING.value: "boarding torpedoes",
            OrdnanceType.TORPEDO_SHORT_BURN.value: "short burn torpedoes",
            OrdnanceType.TORPEDO_BARRAGE.value: "barrage bombs",
            OrdnanceType.TORPEDO_GUIDED_LD.value: "guided torpedoes",
            OrdnanceType.TORPEDO_SEEKING.value: "seeking torpedoes",
            OrdnanceType.TORPEDO_MELTA.value: "melta torpedoes",
            OrdnanceType.TORPEDO_VORTEX.value: "vortex torpedoes"}.get(o_type, "torpedoes")


def short_burn_fuel_checks(game_state: GameState, dice: DiceRoller,
                           player: Optional[int] = None) -> List[str]:
    """After a short burn salvo has moved and made any attacks, roll a D6: on
    a 6 it runs out of fuel and is replaced with a blast marker (s.16)."""
    logs, gone = [], set()
    for o in list(game_state.ordnance):
        if o.get("ordnance_type") != OrdnanceType.TORPEDO_SHORT_BURN.value:
            continue
        if player is not None and o.get("owner_player") != player:
            continue
        roll = dice.roll_d6(1, f"Short burn torpedoes Str {o.get('strength')} fuel (6 = out)")[0]
        if roll == 6:
            gone.add(o["id"])
            game_state.add_blast_marker(BlastMarker(
                id=f"short_burn_{o['id']}", x=o.get("x", 0.0), y=o.get("y", 0.0),
                source="short_burn"))
            logs.append("  Short burn torpedoes run out of fuel (rolled 6): "
                        "replaced with a blast marker")
    if gone:
        game_state.ordnance = [o for o in game_state.ordnance if o["id"] not in gone]
    return logs


TORPEDO_BOMBER_SALVO = 2          # strength per squadron (s.21)


def _torpedo_bomber_flights(game_state: GameState, player: int) -> List[List[OrdnanceMarker]]:
    """Every torpedo bomber squadron of the player in flight (its launch turn
    included), grouped by wave, lead first: what flies together."""
    tbs = [OrdnanceMarker.from_dict(o) for o in game_state.ordnance
           if o.get("owner_player") == player and not o.get("cap_ship_id")
           and o.get("ordnance_type") == OrdnanceType.TORPEDO_BOMBER.value]
    groups, seen = [], set()
    for m in tbs:
        if m.id in seen:
            continue
        g = (sorted((w for w in tbs if w.wave_id == m.wave_id), key=lambda w: w.wave_order)
             if m.wave_id else [m])
        seen |= {w.id for w in g}
        groups.append(g)
    return groups


def torpedo_bomber_groups(game_state: GameState, player: int) -> List[List[OrdnanceMarker]]:
    """The player's torpedo bomber squadrons that may fire now (s.21: at the
    start of any ordnance phase after the turn they were launched), grouped by
    wave (a wave combines its salvos like ships in base contact); a lone
    squadron is its own group. Lead first."""
    tbs = [OrdnanceMarker.from_dict(o) for o in game_state.ordnance
           if o.get("owner_player") == player
           and o.get("ordnance_type") == OrdnanceType.TORPEDO_BOMBER.value
           and o.get("launched_turn", 0) < game_state.turn_number]
    groups, seen = [], set()
    for m in tbs:
        if m.id in seen:
            continue
        if m.wave_id:
            g = sorted((w for w in tbs if w.wave_id == m.wave_id), key=lambda w: w.wave_order)
        else:
            g = [m]
        seen |= {w.id for w in g}
        groups.append(g)
    return groups


@_rec.logged("launch", lambda r, A: (A["game_state"], dict(
    what="torpedo_bombers", craft=list(A["marker_ids"]), heading=A["heading"],
    markers=[r.id] if r is not None else [])))
def fire_torpedo_bombers(game_state: GameState, marker_ids: List[str],
                         heading: float) -> Optional[OrdnanceMarker]:
    """Replace torpedo bomber squadrons (one wave, or a lone squadron) with one
    salvo of strength 2 each, at the lead's position, facing `heading` (any
    direction, s.21). It has limited fuel: removed at the end of this
    ordnance phase (`remove_spent_salvos`). Tiger Sharks fire a Tau missile
    salvo (owner ruling: 20-40cm that phase, no strength loss since it never
    survives to a later phase); other torpedo bombers a standard salvo."""
    ms = [OrdnanceMarker.from_dict(o) for o in game_state.ordnance if o["id"] in marker_ids
          and o.get("ordnance_type") == OrdnanceType.TORPEDO_BOMBER.value]
    if not ms:
        return None
    ms.sort(key=lambda m: m.wave_order)
    lead = ms[0]
    tiger = "tiger_shark" in lead.special_rules
    salvo = OrdnanceMarker(
        id=f"tbsalvo_{lead.id}_{game_state.turn_number}",
        ordnance_type=(OrdnanceType.TORPEDO_GUIDED.value if tiger
                       else OrdnanceType.TORPEDO_STANDARD.value),
        owner_player=lead.owner_player, launched_by=lead.launched_by,
        x=lead.x, y=lead.y, heading=heading,
        strength=TORPEDO_BOMBER_SALVO * len(ms),
        speed=40.0 if tiger else float(TORPEDO_SPEED_DEFAULT),
        launched_turn=game_state.turn_number,
        can_turn=tiger, turn_angle=45 if tiger else 0,
        special_rules=["limited_fuel"] + (["tau_missile"] if tiger else [])
        # Dark Eldar Voidravens launch plasma torpedoes (re-roll misses) under
        # flickerfields (Xenos p.5): the salvo keeps the faction rule
        + (["dark_eldar"] if "dark_eldar" in lead.special_rules else []))
    ids = {m.id for m in ms}
    game_state.ordnance = [o for o in game_state.ordnance if o["id"] not in ids]
    from .waves import tidy_waves
    tidy_waves(game_state)                 # the rest of the wave stays a wave
    game_state.add_ordnance(salvo)
    game_state.add_log(f"{len(ms)} torpedo bomber squadron(s) fire a strength "
                       f"{salvo.strength} {'missile ' if tiger else ''}salvo")
    return salvo


def remove_spent_salvos(game_state: GameState) -> List[str]:
    """End of an ordnance phase: torpedo bomber salvos run out of fuel (s.21)."""
    gone = [o for o in game_state.ordnance if "limited_fuel" in (o.get("special_rules") or [])]
    if gone:
        game_state.ordnance = [o for o in game_state.ordnance
                               if "limited_fuel" not in (o.get("special_rules") or [])]
        game_state.add_log(f"{len(gone)} torpedo bomber salvo(s) run out of fuel")
    return [o["id"] for o in gone]


@_rec.logged("launch", lambda r, A: (A["game_state"], dict(
    ship=A["ship"].id, weapon=_rec.weapon_label(A["ship"], A["weapon"]), what="torpedo",
    heading=A["heading"], boarding=A["boarding"], torp_kind=A["kind"],
    markers=[r.id])) if r is not None else None)
def launch_torpedoes(ship: Ship, weapon: Dict, game_state: GameState,
                     heading: Optional[float] = None,
                     boarding: bool = False,
                     dice: Optional[DiceRoller] = None,
                     kind: str = "") -> OrdnanceMarker:
    """Create a torpedo marker from a ship's launcher.

    `heading` lets the caller aim the salvo (e.g. an AI leading a target).
    It is clamped to ±45° of the ship's heading — the same forward-arc
    constraint the human launch dialog enforces. Defaults to ship heading.
    """
    # Low orbit (s.39): no torpedoes; barrage bombs may be launched (s.16)
    from .low_orbit import launch_forbidden
    if launch_forbidden(ship) and kind != "barrage" and \
            weapon.get("torpedo_type") != "barrage":
        game_state.add_log(f"{ship.name}: torpedoes can't be launched in low orbit")
        return None
    torpedo_type = weapon.get("torpedo_type", "standard")
    if not getattr(game_state, "rule_hit_and_run", True):
        # Owner: no boarding torpedoes while hit-and-run raids are disabled (each
        # hit is a raid, s.16 / s.31): a standard salvo instead
        if boarding or kind == "boarding":
            boarding, kind = False, ("" if kind == "boarding" else kind)
    o_type = torpedo_ordnance_type(weapon, boarding, kind)
    strength, rolled = torpedo_launch_strength(ship, weapon, dice)
    if rolled is not None:
        game_state.add_log(f"{ship.name} {weapon['name']}: rolled "
                           f"{weapon['strength_dice']} = {rolled}")

    if heading is None:
        launch_heading = ship.heading
    elif len(set(weapon.get("arcs") or []) & {"front", "left", "right", "rear"}) == 4:
        launch_heading = heading % 360       # an all-round launcher (Orbital Torpedo Launcher)
    else:
        diff = signed_angle_diff(heading, ship.heading)
        diff = max(-45.0, min(45.0, diff))
        launch_heading = (ship.heading + diff) % 360

    marker = OrdnanceMarker(
        id=f"torp_{ship.id}_{game_state.turn_number}_{game_state.next_serial():06d}",
        ordnance_type=o_type, owner_player=ship.player,
        launched_by=ship.id, x=ship.x, y=ship.y,
        heading=launch_heading, strength=strength,
        speed=torpedo_speed_for(weapon, o_type),
        launched_turn=game_state.turn_number,
        can_turn=(torpedo_type == "guided"),
        turn_angle=45 if torpedo_type == "guided" else 0,
        launch_exempt_ships=compute_torpedo_launch_exempt(ship, game_state),
        # The launcher's raid bonuses go with its boarding torps (s.31)
        special_rules=list(ship.special_rules),
    )
    game_state.add_ordnance(marker)
    ship.mark_launched("torps")
    if kind in ONCE_PER_GAME_TORPEDOES and kind in ship_torpedo_types(ship):
        ship.once_torps_used = list(ship.once_torps_used) + [kind]
    game_state.update_ship(ship)
    game_state.add_log(f"{ship.name} launches {torpedo_kind_name(o_type)} (Str {strength})")
    return marker


# Craft type -> (ordnance type, default speed, resilient save)
CRAFT_STATS = {
    "manta": (OrdnanceType.MANTA.value, 20, 4),
    "barracuda": (OrdnanceType.BARRACUDA.value, 25, 0),
    "fury_fighter": (OrdnanceType.FIGHTER.value, 30, 0),
    "starhawk_bomber": (OrdnanceType.BOMBER.value, 20, 0),
    "shark_assault_boat": (OrdnanceType.ASSAULT_BOAT.value, 30, 0),
    # Generic attack craft (factions whose rules don't name them)
    "fighter": (OrdnanceType.FIGHTER.value, 30, 0),
    "bomber": (OrdnanceType.BOMBER.value, 20, 0),
    "assault_boat": (OrdnanceType.ASSAULT_BOAT.value, 30, 0),
    # Multi-role craft (s.24)
    "thunderhawk": (OrdnanceType.THUNDERHAWK.value, 20, 4),
    "gun_cutter": (OrdnanceType.GUN_CUTTER.value, 20, 4),
    "fighta_bommer": (OrdnanceType.FIGHTA_BOMMER.value, 25, 0),
    # Chaos Stormbird gunships: multi-role fighter / bomber / assault boat, 4+
    # resilient, 20cm, like Thunderhawks (07_chaos.md)
    "stormbird": (OrdnanceType.THUNDERHAWK.value, 20, 4),
    # Torpedo bombers (s.21): bombers against other ordnance, never attack
    # ships; they fire a strength-2 salvo instead. Tiger Sharks (Tau, owner
    # ruling): 4+ resilient, and their salvo is a Tau missile salvo
    "torpedo_bomber": (OrdnanceType.TORPEDO_BOMBER.value, 20, 0),
    "tiger_shark": (OrdnanceType.TORPEDO_BOMBER.value, 20, 4),
    # Eldar (MMS p.4): Darkstar / Nightwing fighters, Eagle / Phoenix bombers,
    # Vampire assault boats (30cm). Stealth against turrets (turret_hit_on) and
    # bombers re-rolling their attacks (_bomber_attack_reroll) come with the
    # launcher's eldar_mms rule; fighters save 4+ against each enemy wave
    # (resilient_save_roll; the 4 here is what the AI's estimates use)
    "eldar_fighter": (OrdnanceType.FIGHTER.value, 30, 4),
    "eldar_bomber": (OrdnanceType.BOMBER.value, 20, 0),
    "vampire_assault_boat": (OrdnanceType.ASSAULT_BOAT.value, 30, 0),
    # Dark Eldar (Xenos p.5): Raptor fighters 4+ resilient (owner ruling
    # 2026-12-03: the Eldar MMS fighter rules, ordnance.mms_fighter), Razorwing bombers,
    # Slavebringer assault boats, Voidraven torpedo bombers (plasma salvos);
    # flickerfields against turrets come with the launcher's dark_eldar rule
    "raptor": (OrdnanceType.FIGHTER.value, 30, 4),
    "razorwing": (OrdnanceType.BOMBER.value, 20, 0),
    "slavebringer": (OrdnanceType.ASSAULT_BOAT.value, 30, 0),
    # Dark Eldar Impaler assault modules (Xenos p.5): resilient 4+, resolved by
    # dark_eldar.resolve_impaler (the marker carries the "impaler" rule)
    "impaler": (OrdnanceType.ASSAULT_BOAT.value, 30, 4),
    "voidraven": (OrdnanceType.TORPEDO_BOMBER.value, 20, 0),
    # Tyranid antibodies (Xenos p.106): slow multi-role fighter + assault boat
    "antibody": (OrdnanceType.GUN_CUTTER.value, 15, 0),
}

# What each attack craft type can act as. Multi-role craft follow the rules of
# every role they have (s.24): Thunderhawks fighter/bomber/assault boat (Space
# Marine rules), Gun-Cutters fighter + assault boat (Inquisition rules),
# Fighta-Bommerz fighter + bomber (Ork rules: "multi-role", D3+1 attacks).
CRAFT_ROLES = {
    OrdnanceType.FIGHTER.value: ("fighter",),
    OrdnanceType.BARRACUDA.value: ("fighter",),
    OrdnanceType.BOMBER.value: ("bomber",),
    OrdnanceType.MANTA.value: ("bomber",),
    OrdnanceType.ASSAULT_BOAT.value: ("assault_boat",),
    OrdnanceType.THUNDERHAWK.value: ("fighter", "bomber", "assault_boat"),
    OrdnanceType.GUN_CUTTER.value: ("fighter", "assault_boat"),
    OrdnanceType.FIGHTA_BOMMER.value: ("fighter", "bomber"),
}
MULTI_ROLE_TYPES = {t for t, r in CRAFT_ROLES.items() if len(r) > 1}
ATTACK_CRAFT_TYPES = set(CRAFT_ROLES) | {OrdnanceType.TORPEDO_BOMBER.value}


def craft_roles(ordnance_type: str) -> Tuple[str, ...]:
    return CRAFT_ROLES.get(ordnance_type, ())


def attacks_ships(ordnance_type: str) -> bool:
    """Attack craft that must attack enemy ships they contact: bombers and
    assault boats, including multi-role craft with either role (s.24)."""
    roles = craft_roles(ordnance_type)
    return "bomber" in roles or "assault_boat" in roles


def craft_stats(craft_type: str, bay_weapons: List[Dict]) -> Tuple[str, float, int]:
    """(ordnance type, speed, resilient save) for a craft type. The carrier's
    profile gives the speed of each craft it carries (booklet data)."""
    o_type, speed, resilient = CRAFT_STATS.get(
        craft_type, (OrdnanceType.FIGHTER.value, 30, 0))
    for w in bay_weapons:
        if craft_type in (w.get("craft_speeds") or {}):
            speed = w["craft_speeds"][craft_type]
            break
    return o_type, speed, resilient


def pilots_save(rules, o_type: str, resilient: int) -> int:
    """Superior Pilots (Xenos crew skill; Kor'O'Mesme's ship): fighters, bombers
    and multi-role craft that act as either gain a 4+ save, or improve one they
    have by 1 (best 2+)."""
    if "superior_pilots" not in (rules or []) or not (
            {"fighter", "bomber"} & set(craft_roles(o_type))):
        return resilient
    return max(2, resilient - 1) if resilient else 4


def bay_launch_capacity(ship: Ship, bay_weapons: List[Dict],
                        dice: Optional[DiceRoller] = None) -> Tuple[int, List[str]]:
    """Squadrons this ship may launch now: one per launch bay (s.18). Random bay
    strengths (strength_dice, e.g. Ork D3+1) are rolled just before launching
    (owner ruling); then halved (rounding up) if crippled, and again if braced
    (s.15). Returns (capacity, log lines)."""
    from .combat import roll_dice_value
    total, log = 0, []
    for w in bay_weapons:
        if w.get("strength_dice") and dice is not None:
            n = roll_dice_value(w["strength_dice"], dice, f"{ship.name} {w['name']}")
            from .ork_clans import reroll_random        # Bad Moons, More Dakka!
            from . import recorder as _r
            n = reroll_random(ship, w, n, dice, _r.current_gs(), f"{ship.name} {w['name']}")
            n = max(0, n - w.get("penalty", 0))                 # space hulk crits
            log.append(f"{ship.name} {w['name']}: rolled {w['strength_dice']} = {n}")
            total += n
        else:
            total += w.get("strength", 0)
    if ship.is_crippled:
        total = ship.crippled_value(total)
    if ship.special_order == SpecialOrder.BRACE_FOR_IMPACT.value:
        total = (total + 1) // 2
    if armament_halved(ship):
        total = (total + 1) // 2         # Navigate the Storm (sign-off answer 14)
    return total, log


def impaler_bays(bays) -> bool:
    """Dark Eldar Impaler bays: a launch pool of their own (Xenos p.5: no more
    Impalers in play than the fleet's Impaler launch capacity)."""
    return bool(bays) and all(w.get("impaler_bay") for w in bays)


def _craft_pool(game_state: GameState, player: int, impaler: bool) -> Tuple[int, int]:
    """(bays, markers in play) of one launch pool: Impalers or everything else.
    A ship disabled under the Eldar Dying Race doesn't count its bays."""
    from .eldar import dying_race_disabled
    bays = sum(w.get("strength", 0) * (2 if "double_launch_limit" in s.special_rules else 1)
               for s in game_state.player_ships(player)
               if not s.is_destroyed and not s.is_disengaged
               and not dying_race_disabled(game_state, s)
               for w in s.weapons if w.get("weapon_type") == "launch_bay"
               and bool(w.get("impaler_bay")) == impaler)
    in_play = sum(1 for o in game_state.ordnance
                  if o.get("owner_player") == player
                  and o.get("ordnance_type") in ATTACK_CRAFT_TYPES
                  and "no_launch_limit" not in (o.get("special_rules") or [])
                  and ("impaler" in (o.get("special_rules") or [])) == impaler)
    # ("no_launch_limit": antibodies of Orbital Defence Spores, Xenos p.117,
    # deployed like orbital mines, launched by no ship)
    return bays, in_play


def fleet_craft_slots(game_state: GameState, player: int, impaler: bool = False) -> int:
    """Attack craft markers the player may still put in play: launch bays
    remaining in the fleet (random bays count their maximum) minus markers
    already in play (s.15). Impalers have their own pool (`impaler`)."""
    bays, in_play = _craft_pool(game_state, player, impaler)
    return max(0, bays - in_play)


def fleet_craft_excess(game_state: GameState, player: int, impaler: Optional[bool] = None) -> int:
    """Attack craft markers in play beyond the fleet's remaining launch bays
    (after critical damage or lost ships). The owner must remove that many the
    next time a new squadron is launched (s.15). Both pools unless one is named."""
    pools = (False, True) if impaler is None else (impaler,)
    total = 0
    for imp in pools:
        bays, in_play = _craft_pool(game_state, player, imp)
        total += max(0, in_play - bays)
    return total


def recall_craft(game_state: GameState, player: int, marker_ids: List[str]) -> int:
    """Remove the player's own attack craft squadrons from play (recalling them
    frees launch capacity, s.15). Returns how many were removed."""
    ids = set(marker_ids)
    keep = [o for o in game_state.ordnance
            if not (o["id"] in ids and o.get("owner_player") == player
                    and o.get("ordnance_type") in ATTACK_CRAFT_TYPES
                    and "no_launch_limit" not in (o.get("special_rules") or []))]
    n = len(game_state.ordnance) - len(keep)
    game_state.ordnance = keep
    if n:
        game_state.add_log(f"Player {player} recalls {n} attack craft squadron(s)")
    return n


def ai_craft_to_recall(game_state: GameState, player: int, n: int) -> List[str]:
    """The AI recalls its oldest squadrons first, keeping combat air patrols."""
    own = [o for o in game_state.ordnance
           if o.get("owner_player") == player and o.get("ordnance_type") in ATTACK_CRAFT_TYPES
           and "no_launch_limit" not in (o.get("special_rules") or [])]
    own.sort(key=lambda o: (bool(o.get("cap_ship_id")), o.get("launched_turn", 0)))
    return [o["id"] for o in own[:n]]


def mr_attack_mode_ai(target: Ship, gs: Optional[GameState] = None, owner: int = 0,
                      rules=None) -> str:
    """AI choice for craft that can attack as bombers or assault boats (s.24):
    whichever is worth more in expected VP (waves.best_attack_mode). Without a
    game state, the old rule: raid ships with 3+ turrets."""
    if gs is None:
        return "assault_boat" if target.effective_turrets >= 3 else "bomber"
    from .waves import best_attack_mode
    return best_attack_mode(target, gs, owner, rules)


def craft_type_allowed(craft_type: str, bay_weapons: List[Dict], game_state) -> bool:
    """Owner: with hit-and-run raids disabled (`rule_hit_and_run` off), assault
    boats can't be launched (s.22: they only make raids). Multi-role craft that
    also act as fighters / bombers (Thunderhawks, Gun-Cutters) still launch;
    only their raid mode is off."""
    if getattr(game_state, "rule_hit_and_run", True):
        return True
    roles = set(craft_roles(craft_stats(craft_type, bay_weapons)[0]))
    return roles != {"assault_boat"}


@_rec.logged("launch", lambda r, A: (A["game_state"], dict(
    ship=A["ship"].id, weapon=_rec.weapon_label(A["ship"], A["weapon"]), what="attack_craft",
    craft=A["craft_type"], count=A["count"], markers=[m.id for m in r or []])))
def launch_attack_craft(ship: Ship, weapon: Dict, craft_type: str,
                        count: int, game_state: GameState) -> List[OrdnanceMarker]:
    """Create attack craft markers from launch bays. Assault boats aren't
    launched while hit-and-run raids are disabled (craft_type_allowed)."""
    from .scenarios import on_standby
    if "pk_recharging" in ship.special_rules:
        game_state.add_log(f"{ship.name} is recharging its Armageddon Gun: no launches")
        return []
    if on_standby(game_state, ship):
        game_state.add_log(f"{ship.name} is on standby: no launches")
        return []
    from .eldar import ghost_move_only
    if ghost_move_only(game_state, ship):
        game_state.add_log(f"{ship.name} (Ghostship) may only move this turn: no launches")
        return []
    if not craft_type_allowed(craft_type, [weapon], game_state):
        game_state.add_log(f"{ship.name}: assault boats can't launch (hit-and-run raids "
                           f"are disabled)")
        return []
    o_type, speed, resilient = craft_stats(craft_type, [weapon])

    markers = []
    taken = {o["id"] for o in game_state.ordnance}
    for i in range(count):
        mid = f"craft_{ship.id}_{craft_type}_{i}_{game_state.turn_number}"
        n = 1
        while mid in taken:                  # several launches of one type in a phase
            mid = f"craft_{ship.id}_{craft_type}_{i}_{game_state.turn_number}_{n}"
            n += 1
        taken.add(mid)
        marker = OrdnanceMarker(
            id=mid,
            ordnance_type=o_type, owner_player=ship.player,
            launched_by=ship.id, x=ship.x, y=ship.y,
            heading=ship.heading, speed=speed,
            launched_turn=game_state.turn_number,
            resilient_save=pilots_save(ship.special_rules, o_type, resilient),
            special_rules=list(ship.special_rules) + (
                ["tiger_shark"] if craft_type == "tiger_shark" else [])
            + (["impaler"] if craft_type == "impaler" else []),
        )
        markers.append(marker)
        game_state.add_ordnance(marker)

    ship.mark_launched("craft")
    game_state.update_ship(ship)
    game_state.add_log(f"{ship.name} launches {count}x {craft_type}")
    return markers


def launch_in_asteroids(gs: GameState, marker_ids, dice: Optional[DiceRoller] = None) -> List[str]:
    """Torpedoes launched inside an asteroid field: a salvo placed in contact
    with a field detonates at once (s.39: torpedoes that strike one detonate),
    before it can reach anything. Attack craft launched there aren't rolled
    for here: they test as they move out of the field on their first move
    (`check_ordnance_vs_phenomena(start=)`), a wave once for the whole wave
    and a lone squadron for itself, as for blast markers (s.25, s.39; owner
    confirmed). `dice` is unused (kept for the callers). Returns the ids
    removed."""
    fields = [p for p in gs.get_phenomena() if p.phenomenon_type == "asteroid_field"]
    ids = set(marker_ids)
    if not fields or not ids:
        return []
    gone = []
    for o in gs.ordnance:
        if o["id"] not in ids:
            continue
        m = OrdnanceMarker.from_dict(o)
        if m.ordnance_type not in _TORP_LIKE or m.ordnance_type == OrdnanceType.MINE_FIELD.value:
            continue
        r = TORP_BODY_HALF_W_CM
        if any(abs(m.x - p.x) <= p.width / 2 + r and abs(m.y - p.y) <= p.height / 2 + r
               for p in fields):
            gone.append(m.id)
            gs.report(f"{m.ordnance_type.replace('_', ' ')} launched inside an asteroid field "
                      f"detonates")
    if gone:
        gs.ordnance = [o for o in gs.ordnance if o["id"] not in set(gone)]
    return gone


def _decoy_real(gs, ship, marker):
    """The real ship behind a decoy's disguise, revealed by the attack
    (src/decoy.py; reading: an ordnance attack reveals it, but only shooting
    by a capital ship meets the decoy's objective)."""
    from .decoy import PERCEIVED, hidden, reveal
    if ship is None:
        return ship
    if PERCEIVED in (ship.special_rules or []):
        ship = gs.get_ship_by_id(ship.id) or ship
    if hidden(ship):
        reveal(gs, ship.id, f"attacked by {marker.ordnance_type.replace('_', ' ')}")
        ship = gs.get_ship_by_id(ship.id) or ship
    return ship


def recorded_craft_targets(gs, player: int) -> None:
    """The AI's attack craft targets for this move (assign_ai_craft_targets) as
    one recorded decision (To do 21): {marker id: target id}; a replay sets
    them from the record."""
    from . import recorder

    def compute():
        assign_ai_craft_targets(gs, player)
        return {o["id"]: o.get("craft_target_id") or "" for o in gs.ordnance
                if o["owner_player"] == player and o["ordnance_type"] in ATTACK_CRAFT_TYPES
                and not o.get("cap_ship_id")}
    targets = recorder.decide(gs, player, "craft_targets", compute, _always=True) or {}
    for i, o in enumerate(gs.ordnance):
        if o["id"] in targets:
            m = OrdnanceMarker.from_dict(o)          # as assign_ai_craft_targets writes it
            m.craft_target_id = targets[o["id"]]
            gs.ordnance[i] = m.to_dict()
