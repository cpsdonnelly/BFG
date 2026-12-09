"""BFG:XR Disengagement - Voluntary and involuntary disengagement"""
import math
from typing import Dict, List, Optional
from .models import Ship
from .game_state import GameState
from . import recorder as _rec
from .dice import DiceRoller


def check_off_table(ship: Ship, table_width: float, table_height: float) -> bool:
    """Check if a ship has moved off the table edge (involuntary disengage)."""
    from .low_orbit import off_bounds
    return off_bounds(ship, table_width, table_height)


def process_involuntary_disengage(ship: Ship, gs: GameState, dice: DiceRoller = None):
    """Handle a ship that has moved off the table edge.

    Core rules s.8 (Maneuvering Squadrons): if it was an escort in a squadron,
    the rest of the squadron must immediately, and in later turns, attempt to
    disengage. The immediate test is taken right away (owner ruling); without
    dice the squadron is only flagged and tests at the end of the phase.
    """
    ship.is_disengaged = True
    ship.status = "disengaged"
    gs.update_ship(ship)
    gs.report(f"{ship.name} has moved off the table and DISENGAGED!")

    if ship.ship_type != "escort" or not ship.squadron_id:
        return
    rest = [s for s in gs.get_ships()
            if s.squadron_id == ship.squadron_id and s.player == ship.player
            and s.id != ship.id and not s.is_destroyed and not s.is_disengaged]
    if not rest:
        return
    for s in rest:
        s.must_disengage = True
        gs.update_ship(s)
    gs.report(f"  Squadron {ship.squadron_id} lost {ship.name} off the table: "
               f"the rest of the squadron must attempt to disengage")
    if dice is not None:
        squadron_disengage_test(rest, dice, gs, forced=True)


def squadron_disengage_test(ships: List[Ship], dice: DiceRoller, gs: GameState,
                            forced: bool = False) -> Dict:
    """One disengage test for an escort squadron (s.8, s.37).

    Owner ruling: the Leadership modifiers are those of the best-placed member
    (the highest resulting Leadership). Pass: the whole squadron disengages.
    Fail: none of it may fire, launch ordnance or use special orders (except
    Brace) for the rest of the turn. `forced` (a member left the table,
    Forced Disengagement, Demiurg mercenaries): under Siren's Summon a forced
    test fails with its normal result (sign-off answer 50); a voluntary one
    is just blocked.
    """
    ships = [gs.get_ship_by_id(s.id) for s in ships]
    ships = [s for s in ships if s and not s.is_destroyed and not s.is_disengaged]
    if not ships:
        return {"success": False, "roll": 0, "needed": 0, "modifiers": [], "ships": []}

    blocked = _ftl_blocked(ships[0], gs)
    if blocked:
        return {"success": False, "roll": 0, "needed": 0, "modifiers": [blocked],
                "blocked": True, "ships": [s.id for s in ships]}
    if all("necron" in s.special_rules for s in ships):
        # Without a Trace (Xenos p.40): the squadron vanishes, no test
        for s in ships:
            s.is_disengaged, s.status = True, "disengaged"
            s.must_disengage_tested_turn = gs.turn_number
            gs.update_ship(s)
        gs.report(f"Squadron {ships[0].squadron_id} phases out (Without a Trace)")
        return {"success": True, "roll": 0, "needed": 0, "modifiers": ["Without a Trace"],
                "ships": [s.id for s in ships]}

    # Siren's Summon: a member within 15cm of it can't take the test, so the
    # best-placed member is chosen among the others; none left, the test fails
    from .movement import sirens_summon
    able = [s for s in ships if not sirens_summon(s, gs)]
    if not able:
        for s in ships:
            s.must_disengage_tested_turn = gs.turn_number
            if forced:
                s.disengage_failed_this_turn = True
                s.has_fired = True
            gs.update_ship(s)
        if forced:
            gs.report(f"Squadron {ships[0].squadron_id} fails its forced disengage test "
                       f"(Siren's Summon)")
            return {"success": False, "roll": 0, "needed": 0,
                    "modifiers": ["Siren's Summon: forced test fails"],
                    "ships": [s.id for s in ships]}
        gs.report(f"Squadron {ships[0].squadron_id} can't take a disengage test "
                   f"(Siren's Summon)")
        return {"success": False, "roll": 0, "needed": 0, "blocked": True,
                "modifiers": ["Siren's Summon: no Leadership tests"],
                "ships": [s.id for s in ships]}
    from .chaos_undivided import before_test as _undivided
    _undivided(gs, max(able, key=lambda s: (s.leadership, s.id)), "disengage")
    able = [gs.get_ship_by_id(s.id) or s for s in able]
    best_ship, best = max(((s, get_disengage_ld_modifiers(s, gs)) for s in able),
                          key=lambda pair: pair[1]["effective_ld"])
    ld = best["effective_ld"]
    roll = dice.roll_2d6(
        f"Squadron {best_ship.squadron_id} disengage check "
        f"(need <= {ld}, from {best_ship.name}'s position)")
    passed = roll <= ld

    for s in ships:
        s.must_disengage_tested_turn = gs.turn_number
        if passed:
            s.is_disengaged = True
            s.status = "disengaged"
        else:
            s.disengage_failed_this_turn = True
            s.has_fired = True
        gs.update_ship(s)
    names = ", ".join(s.name for s in ships)
    gs.report(f"Squadron {best_ship.squadron_id} ({names}) disengage "
               f"{'PASSED' if passed else 'FAILED'} (rolled {roll} vs Ld {ld})")
    return {"success": passed, "roll": roll, "needed": ld,
            "modifiers": best["modifiers"], "ships": [s.id for s in ships]}


def mercenary_must_disengage(ship: Ship, gs: GameState) -> bool:
    """Demiurg Mercenaries (Xenos p.91-94): unless its fleet is all Demiurg, a
    crippled Demiurg ship attempts to disengage every turn (with Ork vessels
    in the opposing fleet, only at 2 or fewer hits remaining)."""
    if "demiurg_commerce" not in ship.special_rules:
        return False
    ships = gs.get_ships()
    if all("demiurg_commerce" in s.special_rules for s in ships if s.player == ship.player):
        return False
    if any(s.player != ship.player and s.faction == "orks" for s in ships):
        return 0 < ship.hits_remaining <= 2
    return ship.is_crippled


def flees_crippled(ship: Ship) -> bool:
    """Fra'al Battlecruiser: "Must attempt to disengage each turn once crippled
    (+1Ld while doing so)"."""
    return "flees_crippled" in (ship.special_rules or []) and ship.is_crippled


def still_forced(gs: GameState, ship: Ship) -> bool:
    """Whether what forces the ship off the table still holds: Leadership 1 or
    less, Demiurg mercenaries, Dying Race disabled, a crippled Fra'al, or an
    escort squadron that must keep trying (s.37)."""
    from .eldar import dying_race_disabled
    return (ship.leadership <= 1 or mercenary_must_disengage(ship, gs)
            or dying_race_disabled(gs, ship) or flees_crippled(ship)
            or bool(getattr(ship, "must_disengage", False)))


def refresh_must_flee(gs: GameState, player: int) -> None:
    """Start of the player's turn: a ship that failed a forced disengage test
    flees only while what forced it still holds. "Any ship or squadron that
    ... is reduced to Leadership 1 or less must attempt to disengage or move
    off of the closest table edge" (s.37): a radiation burst lasts a turn, so
    once its Leadership is back the ship fights on (To do 37: a burst sent
    whole fleets off the table for the rest of the game)."""
    for s in gs.get_ships():
        if s.player != player or not s.must_flee or s.is_destroyed or s.is_disengaged:
            continue
        if not still_forced(gs, s):
            s.must_flee = False
            gs.update_ship(s)
            gs.add_log(f"{s.name} no longer has to flee (its Leadership is back)")


def forced_disengage_tests(gs: GameState, dice: DiceRoller, player: int) -> List[Dict]:
    """End of a player's movement phase (s.8, s.37): escort squadrons that must
    disengage, ships or squadrons at Leadership 1 or less (Forced
    Disengagement) and Demiurg mercenaries take their test, unless they
    already tested this turn. A ship that fails heads for the nearest table
    edge next turn (`must_flee`)."""
    squadrons: Dict[str, List[Ship]] = {}
    singles: List[Ship] = []
    for s in gs.get_ships():
        if (s.player != player or s.is_destroyed or s.is_disengaged
                or s.must_disengage_tested_turn == gs.turn_number):
            continue
        from .eldar import dying_race_disabled
        forced = (s.leadership <= 1 or mercenary_must_disengage(s, gs)
                  or dying_race_disabled(gs, s) or flees_crippled(s))
        if s.must_disengage or (forced and s.ship_type == "escort" and s.squadron_id):
            squadrons.setdefault(s.squadron_id, []).append(s)
        elif forced:
            singles.append(s)
    results = []
    for members in squadrons.values():
        mates = [m for m in gs.get_ships() if m.squadron_id == members[0].squadron_id
                 and m.player == player and not m.is_destroyed and not m.is_disengaged]
        results.append(squadron_disengage_test(mates, dice, gs, forced=True))
    for s in singles:
        gs.report(f"{s.name} must attempt to disengage"
                   + (" (Demiurg mercenaries)" if mercenary_must_disengage(s, gs)
                      else " (crippled Fra'al)" if flees_crippled(s)
                      else " (disabled, Dying Race)" if dying_race_disabled(gs, s)
                      else " (Leadership 1 or less)"))
        results.append(attempt_disengage(s, dice, gs, forced=True))
        fresh = gs.get_ship_by_id(s.id)
        fresh.must_disengage_tested_turn = gs.turn_number
        gs.update_ship(fresh)
    for r in results:
        if not r.get("success") and not r.get("blocked"):
            for sid in r.get("ships") or []:
                fresh = gs.get_ship_by_id(sid)
                fresh.must_flee = True
                gs.update_ship(fresh)
    return results


def _ftl_blocked(ship: Ship, gs: GameState) -> Optional[str]:
    """Reason a ship can't disengage yet in an FTL-charging scenario, or None.
    Booklet scenarios too (scenarios.disengage_forbidden: Ambush, Rescue)."""
    if "immobile" in ship.special_rules:
        return "immobile defences can't disengage"
    from .scenarios import disengage_forbidden
    why = disengage_forbidden(gs, ship)
    if why:
        return why
    if gs.ftl_available_turn and gs.turn_number < gs.ftl_available_turn:
        reason = f"FTL not charged until turn {gs.ftl_available_turn}"
        if gs.scenario_mode == "capture_artefact" and gs.artefact_submode == "carrier_escape":
            if ship.player == gs.scenario_attacker:
                return reason
        elif gs.scenario_mode != "capture_artefact":
            return reason
    return None


def get_disengage_ld_modifiers(ship: Ship, gs: GameState) -> Dict:
    """
    Calculate Ld modifiers for voluntary disengagement.
    Returns dict with modifier breakdown and final Ld.
    """
    from .subplots import leadership as _sp_ld
    base_ld = _sp_ld(gs, ship)       # Fleet Experience / Blood Bond
    modifiers = []
    total_mod = 0

    blast_markers = gs.get_blast_markers()
    phenomena = gs.get_phenomena()
    all_ships = gs.get_ships()
    all_ordnance = gs.get_ordnance()

    # Each blast marker within 5cm: +1 Ld (makes it easier to disengage)
    blast_count = 0
    for bm in blast_markers:
        dist = math.sqrt((bm.x - ship.x)**2 + (bm.y - ship.y)**2)
        if dist <= 5:
            blast_count += 1
    if blast_count > 0:
        total_mod += blast_count
        modifiers.append(f"+{blast_count} Ld (blast markers within 5cm)")

    # Celestial phenomena within 15cm: +3 Ld (anywhere during a radiation
    # burst or solar flare, s.37 / s.40)
    from .celestial import radiation_active, flare_now
    if radiation_active(gs) or flare_now(gs):
        total_mod += 3
        modifiers.append("+3 Ld (radiation burst / solar flare)")
        phenomena = []
    for p in phenomena:
        # Measured to the phenomenon's edge: a planet's circle, else its rectangle
        if "planet" in p.phenomenon_type and p.radius > 0:
            dist = max(0.0, math.hypot(p.x - ship.x, p.y - ship.y) - p.radius)
        else:
            dx = max(0.0, abs(ship.x - p.x) - p.width / 2)
            dy = max(0.0, abs(ship.y - p.y) - p.height / 2)
            dist = math.hypot(dx, dy)
        if dist <= 15:
            total_mod += 3
            modifiers.append("+3 Ld (celestial phenomena within 15cm)")
            break  # only count once

    # Each enemy ship within 15cm: -1 Ld
    enemy_count = 0
    for s in all_ships:
        if s.player != ship.player and not s.is_destroyed and not s.is_disengaged:
            dist = ship.distance_to(s)
            if dist <= 15:
                enemy_count += 1
    # Each enemy ordnance within 15cm: -1 Ld
    for o in all_ordnance:
        if o.owner_player != ship.player:
            dist = math.sqrt((o.x - ship.x)**2 + (o.y - ship.y)**2)
            if dist <= 15:
                enemy_count += 1
    if enemy_count > 0:
        total_mod -= enemy_count
        modifiers.append(f"-{enemy_count} Ld (enemies/ordnance within 15cm)")

    from .daemonships import ld_aura
    if ld_aura(gs, ship):
        total_mod -= 1
        modifiers.append("-1 Ld (spectral daemonship within 15cm)")

    if flees_crippled(ship):
        total_mod += 1
        modifiers.append("+1 Ld (crippled Fra'al disengaging)")
    if "refit:silent_running" in ship.special_rules:
        total_mod += 2
        modifiers.append("+2 Ld (Silent Running)")

    from .movement import slaanesh_penalty
    if slaanesh_penalty(ship, gs):
        total_mod -= 1
        modifiers.append("-1 Ld (Mark of Slaanesh within 15cm)")

    effective_ld = min(10, max(0, base_ld + total_mod))   # Ld 1 or less always fails
    if "auto_ld_tests" in ship.special_rules:
        effective_ld = 12        # Activated Blackstone: passes automatically (2D6 <= 12)

    return {
        "base_ld": base_ld,
        "modifiers": modifiers,
        "total_modifier": total_mod,
        "effective_ld": effective_ld,
    }


@_rec.logged("disengage", lambda r, A: (A["gs"], dict(
    ship=A["ship"].id, forced=A["forced"], passed=r.get("success"))))
def attempt_disengage(ship: Ship, dice: DiceRoller, gs: GameState,
                      forced: bool = False) -> Dict:
    """
    Attempt voluntary disengagement at end of movement phase.
    Returns dict with success status and details.
    In carrier_escape scenario, the escaping player cannot disengage until ftl_available_turn.
    """
    blocked = _ftl_blocked(ship, gs)
    if blocked:
        return {"success": False, "roll": 0, "needed": 0,
                "modifiers": [blocked], "blocked": True}

    # An escort squadron tests once, together (s.37)
    if ship.ship_type == "escort" and ship.squadron_id:
        mates = [s for s in gs.get_ships() if s.squadron_id == ship.squadron_id
                 and s.player == ship.player and not s.is_destroyed and not s.is_disengaged]
        if len(mates) > 1:
            return squadron_disengage_test(mates, dice, gs, forced=forced)

    if "necron" in ship.special_rules:
        # Without a Trace (Xenos p.40): no Leadership check, the vessel vanishes
        ship.is_disengaged = True
        ship.status = "disengaged"
        gs.update_ship(ship)
        gs.report(f"{ship.name} phases out (Without a Trace)")
        return {"success": True, "roll": 0, "needed": 0,
                "modifiers": ["Without a Trace"], "ships": [ship.id]}
    from .movement import sirens_summon
    if sirens_summon(ship, gs) and forced:
        # Sign-off answer 50: a forced test fails with its normal result
        ship.disengage_failed_this_turn = True
        ship.has_fired = True
        gs.update_ship(ship)
        gs.report(f"{ship.name} fails its forced disengage test (Siren's Summon)")
        return {"success": False, "roll": 0, "needed": 0,
                "modifiers": ["Siren's Summon: forced test fails"], "ships": [ship.id]}
    if sirens_summon(ship, gs):
        gs.report(f"{ship.name} can't take a disengage test (Siren's Summon)")
        return {"success": False, "roll": 0, "needed": 0, "blocked": True,
                "modifiers": ["Siren's Summon: no Leadership tests"], "ships": [ship.id]}

    if "auto_ld_tests" not in ship.special_rules:
        from .chaos_undivided import before_test as _undivided
        _undivided(gs, ship, "disengage")
    ld_info = get_disengage_ld_modifiers(ship, gs)
    ld = ld_info["effective_ld"]

    if "auto_ld_tests" in ship.special_rules:
        # Activated Blackstone Fortress: every other Leadership test passes
        roll, passed = 0, True
        ld_info = dict(ld_info, modifiers=list(ld_info["modifiers"]) + ["automatic pass"])
    else:
        roll = dice.roll_2d6(
            f"{ship.name} disengage check (need <= {ld})")
        passed = roll <= ld

    result = {
        "success": passed,
        "roll": roll,
        "needed": ld,
        "modifiers": ld_info["modifiers"],
        "ships": [ship.id],
    }

    if passed:
        ship.is_disengaged = True
        ship.status = "disengaged"
        gs.update_ship(ship)
        gs.report(
            f"{ship.name} DISENGAGED successfully "
            f"(rolled {roll} vs Ld {ld})")
    else:
        # Failed: cannot fire, launch ordnance, or use special orders
        # (except Brace) for rest of turn
        ship.disengage_failed_this_turn = True
        ship.has_fired = True  # prevent firing
        if ship.squadron_id and ship.ship_type != "escort":
            # A capital ship that fails falls out of its squadron for good (s.37)
            gs.report(f"{ship.name} falls out of squadron {ship.squadron_id}")
            ship.squadron_id = ""
        if "refit:silent_running" in ship.special_rules:
            # Silent Running (Xenos refit): "if it fails the leadership test, it
            # may move directly forward exactly 10cm (ignoring blast markers and
            # celestial phenomena)". Reading: always taken (judgement, To do 33)
            rad = math.radians(ship.heading)
            ship.x += 10.0 * math.cos(rad)
            ship.y += 10.0 * math.sin(rad)
            gs.report(f"{ship.name} runs silent: 10cm directly forward")
        gs.update_ship(ship)
        gs.report(
            f"{ship.name} disengage FAILED (rolled {roll} vs Ld {ld}). "
            f"No firing or orders this turn!")

    return result


def _edge_dist(x: float, y: float, gs) -> float:
    return min(x, y, gs.table_width - x, gs.table_height - y)


def flee_move_errors(ship, result, gs, order: str = "", aaf_bonus: int = 0,
                     tolerance: float = 2.0):
    """A ship that failed a forced disengage test (`must_flee`, s.37: "must
    attempt to disengage or move off of the closest table edge (if
    possible)") moves as fast as possible towards the nearest table edge.
    Errors for a human's move that doesn't: shorter than its full speed, or
    ending more than `tolerance` cm further from the nearest edge than the
    best simple move (straight, or one turn of up to its turn angle after the
    turning distance) would. Disengaging instead is done with its own button."""
    from .movement import (get_effective_speed, validate_movement, MoveCommand,
                           turn_distance)
    if not getattr(ship, "must_flee", False):
        # Tyranid Instinctive Behaviour restricts a move the same way
        # (move-dialog checks share this function)
        from .tyranids import instinct_move_errors
        return instinct_move_errors(gs, ship, result, order, aaf_bonus, tolerance)
    # a disabled Dying Race ship may head for the phenomenon its player chose
    from .eldar import flee_target, phenomenon_distance
    ph = flee_target(gs, ship)
    if ph is not None:
        goal = f"the {ph.phenomenon_type.replace('_', ' ')} it chose"

        def dist(x, y):
            return phenomenon_distance(ph, x, y)
    else:
        goal = "the nearest table edge"

        def dist(x, y):
            return _edge_dist(x, y, gs)
    _, max_spd = get_effective_speed(ship, order, aaf_bonus)
    left = max(0.0, max_spd - (ship.distance_moved_this_turn or 0.0))
    errs = []
    if result.total_distance < left - 0.05:
        errs.append(f"{ship.name} must move its full {left:g}cm towards {goal} (or try "
                    f"to disengage).")
    td = min(turn_distance(ship, order), left)
    best = None
    cands = [[MoveCommand("forward", left)]]
    for turn in ("turn_left", "turn_right"):
        for ang in (ship.turn_angle, ship.turn_angle / 2):
            cmds = ([MoveCommand("forward", td)] if td else []) + [MoveCommand(turn, ang)]
            if left - td > 0:
                cmds.append(MoveCommand("forward", left - td))
            cands.append(cmds)
    for cmds in cands:
        r = validate_movement(ship, cmds, special_order=order, aaf_bonus=aaf_bonus,
                              blast_markers=gs.get_blast_markers(),
                              table_width=gs.table_width, table_height=gs.table_height,
                              distance_already_moved=ship.distance_moved_this_turn or 0.0)
        if r.valid:
            d = dist(r.final_x, r.final_y)
            best = d if best is None else min(best, d)
    if best is not None and dist(result.final_x, result.final_y) > best + tolerance:
        errs.append(f"{ship.name} must move as fast as possible towards {goal} (a move "
                    f"ending {best:.1f}cm from it is possible).")
    return errs
