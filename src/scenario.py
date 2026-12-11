"""BFG:XR scenario / game-end rules.

Pure game logic — no Tkinter. The game panel calls these and renders
dialogs from the returned results.
"""
import math
from typing import Optional

from .models import Ship
from .game_state import GameState
from .victory_points import calculate_victory_points

ARTEFACT_PICKUP_RADIUS_CM = 5.0


def ships_alive(gs: GameState, player: int) -> bool:
    """Ships still on the table, or reinforcements still to come."""
    return any(
        s for s in gs.get_ships()
        if s.player == player and not s.is_destroyed
        and (not s.is_disengaged or s.status == "reserve")
    )


def vp_winner(gs: GameState) -> Optional[int]:
    """Player with the higher VP total, or None on a tie."""
    vp = calculate_victory_points(gs)
    p1, p2 = vp[1]["total"], vp[2]["total"]
    if p1 > p2:
        return 1
    if p2 > p1:
        return 2
    return None


def check_game_over(gs: GameState) -> Optional[dict]:
    """
    Check all game-end conditions (turn limit, fleet destruction, scenario
    objectives). Returns {'winner': int|None, 'reason': str, 'detail': str}
    if the game is over, else None.
    """
    from .scenarios import is_booklet_scenario, winner_at_end
    booklet = is_booklet_scenario(gs)
    # Turn limit
    if gs.turn_limit and gs.turn_number > gs.turn_limit:
        return {"winner": winner_at_end(gs, vp_winner), "reason": "turn_limit", "detail": ""}

    # All ships gone: a booklet scenario that ends "when one fleet disengages or
    # is destroyed" is won on its own victory conditions (VP, objective points)
    # (the narrative Convoy has its own end; Pelucidar ends only when the
    # Imperial fleet is gone, even with no Ork ship on the table)
    gone_check = {"convoy_narrative": (), "gauntlet": (), "gauntlet_running": (), "pelucidar": (3 - gs.scenario_attacker,)}
    for p in gone_check.get(gs.scenario_mode, (1, 2)):
        if not ships_alive(gs, p):
            if booklet:
                return {"winner": winner_at_end(gs, vp_winner), "reason": "no_ships",
                        "detail": f"player {p}'s fleet is gone"}
            # owner (open question 1): victory points and win conditions
            # matter more than elimination; the generic mode's own condition
            # (kill the admiral, the objective ship, the artefact) first, else
            # the most VP (holding the field counts, s.38)
            ended = check_scenario_end(gs)
            if ended:
                return ended
            return {"winner": vp_winner(gs), "reason": "no_ships",
                    "detail": f"player {p}'s fleet is gone"}

    return check_scenario_end(gs)


def _end_kill_admiral(gs: GameState) -> Optional[dict]:
    from .teams import is_admiral
    for ship in gs.get_ships():
        if not is_admiral(gs, ship):
            continue                # a team: only the leader's admiral (owner)
        if ship.is_flagship and ship.is_destroyed:
            return {"winner": 3 - ship.player,
                    "reason": "admiral_killed", "detail": ship.name}
        # Owner ruling: a flagship that disengages counts as the admiral lost
        if ship.is_flagship and ship.status == "disengaged":
            return {"winner": 3 - ship.player, "reason": "admiral_killed",
                    "detail": f"{ship.name} (disengaged)"}
        # Owner rulings: a Bridge Smashed (or Dark Eldar Commanders Slain)
        # critical hit kills the admiral too
        from .scenarios import admiral_killed_by_crit
        if ship.is_flagship and admiral_killed_by_crit(ship):
            return {"winner": 3 - ship.player, "reason": "admiral_killed",
                    "detail": f"{ship.name} (command crew killed)"}
    return None


def _end_objective_ship(gs: GameState) -> Optional[dict]:
    if gs.objective_ship_id:
        target = gs.get_ship_by_id(gs.objective_ship_id)
        if target and target.is_destroyed:
            return {"winner": gs.scenario_attacker,
                    "reason": "objective_destroyed", "detail": target.name}
    return None


def _end_capture_artefact(gs: GameState) -> Optional[dict]:
    if gs.artefact_carrier_id:
        carrier = gs.get_ship_by_id(gs.artefact_carrier_id)
        if carrier:
            if carrier.is_disengaged and gs.artefact_owner == gs.scenario_attacker:
                return {"winner": gs.scenario_attacker,
                        "reason": "artefact_escaped", "detail": ""}
            if carrier.is_destroyed:
                return {"winner": 3 - gs.scenario_attacker,
                        "reason": "artefact_lost", "detail": ""}
    return None


# scenario_mode -> its win-condition check (same return contract as check_game_over)
SCENARIO_END_CHECKS = {
    "kill_admiral": _end_kill_admiral,
    "destroy_ship": _end_objective_ship,
    "protect_ship": _end_objective_ship,
    "capture_artefact": _end_capture_artefact,
}


def check_scenario_end(gs: GameState) -> Optional[dict]:
    """Scenario-specific win conditions. Same return contract as check_game_over."""
    from .scenarios import is_booklet_scenario, check_end
    if is_booklet_scenario(gs):
        return check_end(gs)
    check = SCENARIO_END_CHECKS.get(gs.scenario_mode)
    return check(gs) if check else None


def check_artefact_pickup(gs: GameState) -> Optional[Ship]:
    """
    After movement: if an attacker ship reached the uncarried artefact token,
    mark it as the carrier and return the ship. Otherwise return None.
    """
    if gs.scenario_mode != "capture_artefact":
        return None
    if gs.artefact_token_pos is None or gs.artefact_carrier_id is not None:
        return None

    tx, ty = gs.artefact_token_pos
    for ship in gs.get_ships():
        if ship.is_destroyed or ship.is_disengaged:
            continue
        if ship.player == gs.scenario_attacker:
            dist = math.sqrt((ship.x - tx) ** 2 + (ship.y - ty) ** 2)
            if dist <= ARTEFACT_PICKUP_RADIUS_CM:
                gs.artefact_carrier_id = ship.id
                gs.artefact_owner = ship.player
                gs.artefact_token_pos = None
                gs.add_log(f"[ARTEFACT] {ship.name} picks up the artefact!")
                return ship
    return None
