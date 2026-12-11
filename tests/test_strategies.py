"""Strategy candidates for every ship (owner, To do 34): flanks, the range
band, kiting, closing, screening, the edge; first moves towards them are
searched and the plan followed in the sim (src/strategies.py, lookahead_ai)."""
import math

from tests.conftest import make_ship, make_gs, make_gunship, DiceStub
from src.strategies import Strategy, plan_waypoint, strategies_for, head_for_move, PLAN_TURNS

GUN = {"name": "Batteries", "weapon_type": "battery", "range_cm": 30, "strength": 6,
       "arcs": ["left", "front", "right"]}


def _ai(ships, player=1, difficulty="normal"):
    from src.lookahead_ai import LookaheadAI
    from src.turn_controller import TurnController
    gs = make_gs(ships)
    dice = DiceStub([])
    return LookaheadAI(player, TurnController(gs, dice), gs, dice, difficulty=difficulty), gs


def test_flank_waypoint_sits_in_the_targets_rear_arc_and_tracks_it():
    t = make_ship(id="t", player=2, x=50.0, y=50.0, heading=0.0)
    me = make_ship(id="m", player=1, x=0.0, y=50.0)
    plan = Strategy("flank_left", "rel_heading", "t", 180.0 + 45.0, 20.0)
    wx, wy = plan_waypoint(plan, me, [t, me])
    assert wx < t.x                                  # behind it (it faces +x)
    assert t.get_arc_for_bearing(math.degrees(math.atan2(wy - t.y, wx - t.x)) % 360) == "rear"
    t.x, t.heading = 80.0, 90.0                      # it moves and turns: the point follows
    wx2, wy2 = plan_waypoint(plan, me, [t, me])
    assert wy2 < t.y and abs(wx2 - t.x) < 20.0


def test_every_ship_gets_flanks_and_its_band():
    me = make_ship(id="m", player=1, x=0.0, y=0.0, weapons=[dict(GUN)], points_value=150)
    foe = make_ship(id="f", player=2, x=60.0, y=0.0, heading=180.0, weapons=[dict(GUN)],
                    points_value=150)
    ai, gs = _ai([me, foe])
    names = {s.name for s in strategies_for(ai, gs.get_ship_by_id("m"), gs.get_ship_by_id("f"))}
    assert {"flank_left", "flank_right"} <= names
    cr = make_ship(id="c", player=1, x=5.0, y=5.0, hits_max=8, hits_remaining=3,
                   weapons=[dict(GUN)])
    ai2, gs2 = _ai([cr, foe])
    assert "to_edge" in {s.name for s in strategies_for(ai2, gs2.get_ship_by_id("c"),
                                                        gs2.get_ship_by_id("f"))}


def test_strategy_first_moves_are_legal_and_head_for_the_waypoint():
    me = make_ship(id="m", player=1, x=0.0, y=0.0, heading=0.0, weapons=[dict(GUN)],
                   points_value=150)
    foe = make_ship(id="f", player=2, x=60.0, y=0.0, heading=180.0, weapons=[dict(GUN)],
                    points_value=150)
    ai, gs = _ai([me, foe])
    moves = ai._strategy_moves(gs.get_ship_by_id("m"), gs.get_ship_by_id("f"), "", 0)
    assert moves
    valid = ai._candidate_validator(gs.get_ship_by_id("m"), "", 0)
    for (turn, dist, at, src), strat in moves:
        assert valid(turn, dist, at) and src == "strategy:" + strat.name
    left = next(c for c, s in moves if s.name == "flank_left")
    right = next(c for c, s in moves if s.name == "flank_right")
    assert left[0] * right[0] < 0                     # they turn opposite ways


def test_the_sim_follows_a_plan_for_its_turns():
    from src.lookahead_ai import SimState, _generate_best_moves, _simulate_turn
    me = make_ship(id="m", player=1, x=0.0, y=0.0, heading=0.0, speed=25, weapons=[dict(GUN)],
                   points_value=150)
    foe = make_ship(id="f", player=2, x=60.0, y=0.0, heading=180.0, weapons=[dict(GUN)],
                    points_value=150)
    ai, gs = _ai([me, foe])
    st = SimState.from_gs(gs)
    plan = Strategy("flank_left", "rel_heading", "f", 180.0 + 45.0, 20.0)
    st.plans["m"] = [plan, plan.turns]
    moves = _generate_best_moves(st, 1, ai)
    sm = next(s for s in st.ships if s.id == "m")
    wx, wy = plan_waypoint(plan, sm, st.ships)
    assert moves["m"] == head_for_move(sm, wx, wy, sm.speed, sm.turn_angle, 10.0)
    nxt = _simulate_turn(st, 1, moves, {})
    assert "m" in nxt.plans and nxt.plans["m"][1] == plan.turns - 1
    nxt_moves = _generate_best_moves(nxt, 1, ai)
    nxt = _simulate_turn(nxt, 1, nxt_moves, {})
    assert "m" not in nxt.plans                       # followed for its turns, then dropped


def test_the_search_tries_every_strategy_and_judges_them_over_the_same_horizon():
    me = make_ship(id="m", player=1, x=0.0, y=40.0, heading=0.0, speed=25, weapons=[dict(GUN)],
                   points_value=150)
    foe = make_ship(id="f", player=2, x=50.0, y=40.0, heading=180.0, weapons=[dict(GUN)],
                    points_value=150)
    ai, gs = _ai([me, foe, make_gunship(player=1, x=-150.0, y=-150.0),
                  make_gunship(player=2, x=150.0, y=150.0)])
    gs.table_width = gs.table_height = 200.0
    ai._plan_move_toward(gs.get_ship_by_id("m"), gs.get_ship_by_id("f"), "", 0)
    assert ai.DEPTH >= PLAN_TURNS and ai._base_depth == 1
    assert ai.beam(0) == 4 and ai.beam(1) == 1        # the strategy's extra turn: one line


def test_long_range_strategies_can_follow_three_turns():
    me = make_ship(id="m", player=1, x=0.0, y=40.0, heading=0.0, speed=25,
                   weapons=[dict(GUN)], points_value=150)
    foe = make_ship(id="f", player=2, x=50.0, y=40.0, heading=180.0,
                    weapons=[dict(GUN)], points_value=150)
    ai, gs = _ai([me, foe])
    plans = strategies_for(ai, gs.get_ship_by_id("m"), gs.get_ship_by_id("f"))
    flank = next(p for p in plans if p.name == "flank_left")
    assert flank.turns == 3


def test_easy_ai_tries_strategy_first_moves():
    from src.ai_player import AIPlayer
    from src.turn_controller import TurnController
    me = make_ship(id="m", player=1, x=0.0, y=40.0, heading=0.0, speed=25,
                   weapons=[dict(GUN)], points_value=150)
    foe = make_ship(id="f", player=2, x=50.0, y=40.0, heading=180.0,
                    weapons=[dict(GUN)], points_value=150)
    gs = make_gs([me, foe])
    dice = DiceStub([])
    ai = AIPlayer(1, TurnController(gs, dice), gs, dice)
    ai.difficulty = "easy"
    ai._move_candidates = lambda ship, enemy, order, bonus: []
    ai._orbit_candidates = lambda ship, order, bonus: []
    plan = Strategy("flank_left", "rel_heading", "f", 225.0, 20.0)
    ai._strategy_moves = lambda ship, enemy, order, bonus: [
        ((45.0, 20.0, 10.0, "strategy:flank_left"), plan)
    ]
    ai._move_score = lambda ship, enemy, order, turn, dist, at: 7.0
    ai._candidate_validator = lambda ship, order, bonus: lambda td, dist, at: True
    ai._refine_move = lambda ship, enemy, order, bonus, cand, score, valid: (cand, score)
    cmds = ai._plan_move_toward(gs.get_ship_by_id("m"), gs.get_ship_by_id("f"), "", 0)
    assert cmds
    assert ai._last_move_source == "strategy:flank_left"


def test_strategy_plan_is_carried_to_the_next_turn():
    me = make_ship(id="m", player=1, x=0.0, y=40.0, heading=0.0, speed=25,
                   weapons=[dict(GUN)], points_value=150)
    foe = make_ship(id="f", player=2, x=50.0, y=40.0, heading=180.0,
                    weapons=[dict(GUN)], points_value=150)
    ai, gs = _ai([me, foe], difficulty="normal")
    plan = Strategy("flank_left", "rel_heading", "f", 225.0, 20.0)
    gs.__dict__["_strategy_plans"] = {"ship:m": (plan, gs.turn_number + 1)}
    ship = gs.get_ship_by_id("m")
    enemy = gs.get_ship_by_id("f")
    carried = ai._carried_strategy_move(ship, enemy, "", 0)
    assert carried and carried[0][1].name == "flank_left"
    gs.turn_number += 3
    assert ai._carried_strategy(ship) is None


def test_squadron_generates_one_heading_and_shares_it():
    me0 = make_ship(id="m0", player=1, x=0.0, y=40.0, heading=0.0, speed=25,
                    squadron_id="sq", weapons=[dict(GUN)], points_value=150)
    me1 = make_ship(id="m1", player=1, x=5.0, y=40.0, heading=0.0, speed=25,
                    squadron_id="sq", weapons=[dict(GUN)], points_value=150)
    foe = make_ship(id="f", player=2, x=50.0, y=40.0, heading=180.0,
                    weapons=[dict(GUN)], points_value=150)
    ai, gs = _ai([me0, me1, foe], difficulty="normal")
    lead = gs.get_ship_by_id("m0")
    mate = gs.get_ship_by_id("m1")
    enemy = gs.get_ship_by_id("f")
    assert ai._strategy_moves(lead, enemy, "", 0)
    assert ai._strategy_moves(mate, enemy, "", 0) == []


def test_carried_strategy_persists_on_game_state_across_ai_instances():
    me = make_ship(id="m", player=1, x=0.0, y=40.0, heading=0.0,
                   weapons=[dict(GUN)], points_value=150)
    foe = make_ship(id="f", player=2, x=50.0, y=40.0, heading=180.0,
                    weapons=[dict(GUN)], points_value=150)
    ai, gs = _ai([me, foe], difficulty="normal")
    plan = Strategy("flank_left", "rel_heading", "f", 225.0, 20.0)
    ai._remember_strategy(gs.get_ship_by_id("m"), plan)
    from src.ai_player import AIPlayer
    from src.turn_controller import TurnController
    new_ai = AIPlayer(1, TurnController(gs, DiceStub([])), gs, DiceStub([]))
    assert new_ai._carried_strategy(gs.get_ship_by_id("m")) is plan


def test_refined_strategy_source_still_remembers_the_strategy():
    from src.ai_player import AIPlayer
    from src.turn_controller import TurnController
    me = make_ship(id="m", player=1, x=0.0, y=40.0, heading=0.0, speed=25,
                   weapons=[dict(GUN)], points_value=150)
    foe = make_ship(id="f", player=2, x=50.0, y=40.0, heading=180.0,
                    weapons=[dict(GUN)], points_value=150)
    gs = make_gs([me, foe])
    dice = DiceStub([])
    ai = AIPlayer(1, TurnController(gs, dice), gs, dice)
    ai.difficulty = "normal"
    ship = gs.get_ship_by_id("m")
    enemy = gs.get_ship_by_id("f")
    plan = Strategy("flank_left", "rel_heading", "f", 225.0, 20.0)
    ai._move_candidates = lambda ship, enemy, order, bonus: [
        (45.0, 20.0, 10.0, "strategy:flank_left")
    ]
    ai._orbit_candidates = lambda ship, order, bonus: []
    ai._strategy_moves = lambda ship, enemy, order, bonus: [
        ((45.0, 20.0, 10.0, "strategy:flank_left"), plan)
    ]
    ai._carried_strategy_move = lambda ship, enemy, order, bonus: []
    ai._move_score = lambda ship, enemy, order, turn, dist, at: 7.0
    ai._refine_move = lambda ship, enemy, order, bonus, cand, score, valid: (
        (45.0, 22.0, 10.0, "refined"), 8.0)
    ai._candidate_validator = lambda ship, order, bonus: lambda td, dist, at: True
    ai._with_orbit_turns = lambda ship, enemy, order, bonus, cmds, score: cmds
    ai._plan_move_toward(ship, enemy, "", 0)
    assert ai._strategy_key(ship) in gs.__dict__["_strategy_plans"]
