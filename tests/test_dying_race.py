"""Eldar optional rule: Dying Race (MMS p.5, bfgxr/rules/09_eldar.md)."""
from tests.conftest import make_ship, make_gs, DiceStub


def _eldar(**kw):
    base = dict(id="el", player=2, x=80.0, y=60.0, hits_max=6, points_value=200,
                special_rules=["eldar_mms"],
                weapons=[{"name": "Launch Bays", "weapon_type": "launch_bay", "strength": 2,
                          "craft_types": ["eldar_fighter"]}])
    base.update(kw)
    return make_ship(**base)


def _gs(rule=True, **kw):
    gs = make_gs([_eldar(**kw), _eldar(id="esc", ship_type="escort", hits_max=1, weapons=[]),
                  make_ship(id="foe", player=1, x=60.0, y=60.0)])
    gs.rule_dying_race = rule
    from src.eldar import dying_race_start
    dying_race_start(gs)
    return gs


def test_capital_ships_gain_two_hits_once():
    from src.eldar import dying_race_start
    gs = _gs()
    el = gs.get_ship_by_id("el")
    assert (el.hits_max, el.hits_remaining) == (8, 8)
    assert gs.get_ship_by_id("esc").hits_max == 1           # escorts unchanged
    dying_race_start(gs)
    assert gs.get_ship_by_id("el").hits_max == 8            # once only
    off = _gs(rule=False)
    assert off.get_ship_by_id("el").hits_max == 6


def test_a_disabled_ship_only_braces_and_tries_to_leave():
    from src.eldar import dying_race_disabled, dying_race_turn_start
    from src.scenarios import cannot_attack
    from src.turn_controller import TurnController
    from src.ordnance import fleet_craft_slots
    from src.disengage import forced_disengage_tests
    gs = _gs()
    el = gs.get_ship_by_id("el")
    assert fleet_craft_slots(gs, 2) == 2 and not dying_race_disabled(gs, el)
    el.hits_remaining = 2
    gs.update_ship(el)
    el = gs.get_ship_by_id("el")
    assert dying_race_disabled(gs, el) and cannot_attack(gs, el)
    assert fleet_craft_slots(gs, 2) == 0                    # its bays leave the limit
    gs.active_player = 2
    tc = TurnController(gs, DiceStub([]))
    assert "Brace" in tc.issue_special_order(el, "lock_on")["error"]
    dying_race_turn_start(gs, 2)
    assert gs.get_ship_by_id("el").must_flee
    dice = DiceStub([4])                                    # its forced disengage test passes
    forced_disengage_tests(gs, dice, 2)
    assert gs.get_ship_by_id("el").is_disengaged and dice._idx == 1


def test_victory_points():
    from src.victory_points import calculate_victory_points
    gs = _gs()
    el = gs.get_ship_by_id("el")
    el.hits_remaining = 2
    gs.update_ship(el)
    assert calculate_victory_points(gs)[1]["destroyed"] == 200     # disabled: 100%
    el = gs.get_ship_by_id("el")
    el.hits_remaining, el.status = 0, "destroyed"
    gs.update_ship(el)
    assert calculate_victory_points(gs)[1]["destroyed"] == 300     # destroyed: +50%


def test_ai_values_the_disabling_hits_as_the_ship():
    from src.ai_hazards import hits_vp, ship_value, ship_threat_vp
    gs = _gs()
    el = gs.get_ship_by_id("el")                            # 8 hits: 6 disable it
    v = ship_value(el, gs) + ship_threat_vp(el, gs)
    assert abs(hits_vp(el, gs, 6) - v) < 1e-6
    assert hits_vp(el, gs, 8) > hits_vp(el, gs, 6)          # the kill adds half again


def test_a_disabled_ships_player_may_head_for_the_nearest_phenomenon():
    from src.eldar import dying_race_turn_start, flee_target
    from src.models import Phenomenon
    from src.movement import MoveCommand, validate_movement
    from src.disengage import flee_move_errors
    gs = _gs(hits_remaining=0)                          # +2 at the start: 2 hits, disabled
    gs.add_phenomenon(Phenomenon(id="gas", phenomenon_type="gas_dust_cloud", x=80.0, y=90.0,
                                 width=10.0, height=10.0))
    asked = []
    gs.flee_target_hook = lambda s, ph: asked.append(ph.id) or ph.id
    dying_race_turn_start(gs, 2)
    el = gs.get_ship_by_id("el")
    assert asked == ["gas"] and el.must_flee and flee_target(gs, el).id == "gas"
    el.heading = 90.0                                   # facing the cloud (+y)
    toward = validate_movement(el, [MoveCommand("forward", el.speed)], "")
    assert not flee_move_errors(el, toward, gs)
    el.heading = 270.0                                  # away from it
    away = validate_movement(el, [MoveCommand("forward", el.speed)], "")
    assert flee_move_errors(el, away, gs)
