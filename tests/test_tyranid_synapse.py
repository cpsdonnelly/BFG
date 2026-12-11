"""Tyranids, slice 2b (CLAUDE.md To do 19): synaptic control, Instinctive
Behaviour, Brace on the nearest synapse creature, the shooting rule and the
Vanguard fleet's Leadership."""
from tests.conftest import make_ship, make_gs, DiceStub
from src.models import Phenomenon
from src.turn_controller import TurnController
from src import tyranids as ty
from src.movement import do_command_check


def _hive(**kw):
    base = dict(id="hive", player=1, x=60.0, y=20.0, heading=90.0, leadership=8, hits_max=10,
                special_rules=["tyranid", "synapse:8:45", "spore_cloud"])
    base.update(kw)
    return make_ship(**base)


def _drone(i, **kw):
    base = dict(id=f"d{i}", player=1, x=60.0 + i * 5, y=30.0, heading=90.0, leadership=7,
                ship_type="escort", hits_max=1, special_rules=["tyranid"])
    base.update(kw)
    return make_ship(**base)


def _gs(ships):
    gs = make_gs(ships)
    gs.active_player = 1
    gs.current_phase = "movement"
    return gs


def test_synaptic_control_chain_ends_on_a_failure():
    enemy = make_ship(id="e", player=2, x=60.0, y=110.0)
    gs = _gs([_hive(), _drone(1), _drone(2), enemy])
    tc = TurnController(gs, DiceStub([7, 9]))     # first passes, second fails
    ty.start_turn(gs, tc, tc.dice, 1)
    assert tc.dice._idx == 2
    st = gs.tyranid_state["1"]
    assert len(st["controlled"]) == 1 and st["failed"] == ["hive"]
    free = [i for i in ("d1", "d2") if i not in st["controlled"]][0]
    assert st["instinct"][free]["action"] in ("aaf", "drift", "close")


def test_instinct_chart():
    gs = _gs([_drone(1, x=60.0, y=30.0, heading=90.0), make_ship(id="e", player=2, x=60.0, y=40.0)])
    d = gs.get_ship_by_id("d1")
    assert ty.instinct(gs, d)["action"] == "board"            # in front, under 15cm
    gs = _gs([_drone(1, heading=90.0), make_ship(id="e", player=2, x=60.0, y=110.0)])
    assert ty.instinct(gs, gs.get_ship_by_id("d1"))["order"] == "all_ahead_full"
    gs = _gs([_drone(1, heading=90.0), make_ship(id="e", player=2, x=60.0, y=5.0)])
    assert ty.instinct(gs, gs.get_ship_by_id("d1"))["order"] == "come_to_new_heading"
    gun = {"name": "Pyro", "weapon_type": "battery", "strength": 4, "range_cm": 30,
           "arcs": ["front"], "pyro_acid": True}
    gs = _gs([_drone(1, heading=90.0, weapons=[gun]), make_ship(id="e", player=2, x=60.0, y=55.0)])
    assert ty.instinct(gs, gs.get_ship_by_id("d1"))["order"] == "lock_on"
    gs = _gs([_drone(1, heading=90.0), make_ship(id="e", player=2, x=120.0, y=30.0)])
    gs.add_phenomenon(Phenomenon(id="ast", phenomenon_type="asteroid_field", x=60.0, y=45.0,
                                 width=10.0, height=10.0))
    assert ty.instinct(gs, gs.get_ship_by_id("d1"))["order"] == "burn_retros"


def test_orders_auto_or_denied_and_brace_on_synapse_ld():
    enemy = make_ship(id="e", player=2, x=60.0, y=110.0)
    gs = _gs([_hive(), _drone(1), enemy])
    tc = TurnController(gs, DiceStub([12]))       # the hive fails to control the drone
    ty.start_turn(gs, tc, tc.dice, 1, choose=lambda c, cs: gs.get_ship_by_id("d1"))
    d = gs.get_ship_by_id("d1")
    assert d.special_order == "all_ahead_full"             # instinct order, no check
    assert tc.issue_special_order(d, "lock_on").get("error")
    assert tc.issue_special_order(gs.get_ship_by_id("hive"), "lock_on").get("error")
    assert ty.brace_ld(gs, d) == 8
    far = _drone(9, x=5.0, y=5.0)
    gs.add_ship(far)
    assert ty.brace_ld(gs, gs.get_ship_by_id("d9")) == 7
    assert do_command_check(gs.get_ship_by_id("d1"), "brace_for_impact", DiceStub([8]),
                            gs=gs)["passed"]


def test_controlled_unit_takes_any_order_without_a_check():
    enemy = make_ship(id="e", player=2, x=60.0, y=110.0)
    gs = _gs([_hive(), _drone(1), enemy])
    tc = TurnController(gs, DiceStub([2, 2]))     # the hive controls itself, then the drone
    ty.start_turn(gs, tc, tc.dice, 1)
    res = tc.issue_special_order(gs.get_ship_by_id("d1"), "burn_retros")
    assert res["success"] and tc.dice._idx == 2


def test_shooting_closest_or_highlighted():
    att = _drone(1, x=60.0, y=30.0)
    near = make_ship(id="n", player=2, x=60.0, y=45.0)
    far = make_ship(id="f", player=2, x=60.0, y=55.0)
    gs = _gs([att, near, far])
    assert ty.shooting_target_error(gs, att, far, [near, far])
    assert not ty.shooting_target_error(gs, att, near, [near, far])
    gs.add_ship(_drone(2, x=62.0, y=60.0, special_rules=["tyranid", "pheromone_sprayers"]))
    assert not ty.shooting_target_error(gs, att, far, [near, far])


def test_instinct_moves_and_errors():
    gs = _gs([_drone(1, heading=90.0, speed=15), make_ship(id="e", player=2, x=150.0, y=30.0)])
    tc = TurnController(gs, DiceStub([]))
    ty.assign_instinct(gs, tc, 1)
    d = gs.get_ship_by_id("d1")
    assert ty.instinct_of(gs, d)["action"] == "drift"
    cmds = ty.instinct_commands(gs, d, "", 0)
    assert cmds[0].action == "forward" and abs(cmds[0].value - 7.5) < 1e-9


def test_vanguard_leadership():
    a = _drone(1, squadron_id="sq", special_rules=["tyranid"])
    b = _drone(2, squadron_id="sq", special_rules=["tyranid"])
    k = _drone(3, squadron_id="sq", ship_class="Kraken", special_rules=["tyranid"])
    gs = _gs([a, b, k])
    assert ty.vanguard_fleet(gs, 1)
    assert ty.unit_ld(gs, gs.get_ship_by_id("d1")) == 6         # 4 counted, min 6


def test_instinct_board_declares_boarding_in_contact():
    # the chart's "move into base contact with the nearest enemy and board it":
    # in contact after its move, the boarding action is declared (boarding on)
    from tests.conftest import make_ship, make_gs, DiceStub
    import src.tyranids as ty2
    t = make_ship(id="t", player=2, x=0.0, y=0.0, special_rules=["tyranid"])
    e = make_ship(id="e", player=1, x=3.0, y=0.0)
    gs = make_gs([t, e])
    gs.rule_boarding = True
    st = ty2._state(gs, 2)
    st["instinct"] = {"t": {"action": "board", "order": "", "target": "e"}}
    ty2._save(gs, 2, st)
    ty2.contact_attacks(gs, DiceStub([]), "t")
    assert gs.get_ship_by_id("t").boarding_target_id == "e"
    gs.rule_boarding = False                       # an optional rule switched off
    t2 = make_ship(id="t", player=2, x=0.0, y=0.0, special_rules=["tyranid"])
    gs2 = make_gs([t2, e])
    st = ty2._state(gs2, 2)
    st["instinct"] = {"t": {"action": "board", "order": "", "target": "e"}}
    ty2._save(gs2, 2, st)
    ty2.contact_attacks(gs2, DiceStub([]), "t")
    assert not gs2.get_ship_by_id("t").boarding_target_id


def test_move_score_values_next_turn_instinct_at_candidate_end():
    from src.ai_player import AIPlayer

    enemy = make_ship(id="e", player=2, x=60.0, y=50.0, heading=270.0)
    drone = _drone(1, x=60.0, y=30.0, heading=90.0)
    gs = _gs([drone, enemy])
    tc = TurnController(gs, DiceStub([]))
    ty.assign_instinct(gs, tc, 1)

    ai = AIPlayer(1, None, gs, None, "normal")
    d = gs.get_ship_by_id("d1")
    e = gs.get_ship_by_id("e")
    future = ty.instinct
    candidate = make_ship(id="d1-future", player=1, x=60.0, y=45.0,
                          heading=90.0, speed=15, special_rules=["tyranid"])
    assert future(gs, candidate)["action"] == "board"

    term = ai._tyranid_instinct_next_turn(d, 60.0, 45.0, 90.0, e)
    assert isinstance(term, float) and term >= 0.0
    assert ai._tyranid_instinct_next_turn(d, 60.0, 45.0, 90.0, e) == term

    hive = _hive()
    gs2 = _gs([hive, enemy])
    ai2 = AIPlayer(1, None, gs2, None, "normal")
    assert ai2._tyranid_instinct_next_turn(
        gs2.get_ship_by_id("hive"), 60.0, 45.0, 90.0, enemy) == 0.0


def test_ai_controls_the_unit_whose_instinct_costs_most_first():
    # one bio-ship in range of its prey (instinct: Lock On, what it would do
    # anyway) gains little from control; one 45cm off (instinct: drift at half
    # speed) gains more; the gain is never negative
    from tests.conftest import make_ship, make_gs
    from src.ai_player import synapse_control_gain
    import src.tyranids as ty2
    guns = [{"name": "Pyro-acid", "weapon_type": "battery", "range_cm": 30, "strength": 6,
             "arcs": ["front"], "pyro_acid": True}]
    near = make_ship(id="a", player=2, x=30.0, y=60.0, heading=90.0, speed=15,
                     turn_angle=45, special_rules=["tyranid"], weapons=guns)
    far = make_ship(id="b", player=2, x=90.0, y=40.0, heading=90.0, speed=15,
                    turn_angle=45, special_rules=["tyranid"], weapons=guns)
    foe1 = make_ship(id="e1", player=1, x=30.0, y=82.0, heading=0.0, points_value=200,
                     hits_max=8, hits_remaining=8)
    foe2 = make_ship(id="e2", player=1, x=90.0, y=85.0, heading=0.0, points_value=200,
                     hits_max=8, hits_remaining=8)
    gs = make_gs([near, far, foe1, foe2])
    assert ty2.instinct(gs, gs.get_ship_by_id("a"))["action"] == "lock_on"
    assert ty2.instinct(gs, gs.get_ship_by_id("b"))["action"] in ("drift", "close")
    ga = synapse_control_gain(gs, [gs.get_ship_by_id("a")])
    gb = synapse_control_gain(gs, [gs.get_ship_by_id("b")])
    assert ga >= 0.0 and gb > ga
    pick = ty2.default_control_order(gs, None, [gs.get_ship_by_id("a"), gs.get_ship_by_id("b")])
    assert pick.id == "b"
