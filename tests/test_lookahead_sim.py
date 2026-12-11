"""Expert AI search (lookahead_ai): its deterministic sim and leaf evaluation
use the normal AI's expected-VP terms (CLAUDE.md To do 1)."""
from tests.conftest import make_ship, make_gs
from src.models import Ship
from src.lookahead_ai import (SimState, SimShip, _apply_expected_combat, _expected_weapon_hits,
                              _evaluate, _simulate_turn)

GUNS = [{"name": "Port Battery", "weapon_type": "battery", "range_cm": 30, "strength": 6,
         "arcs": ["left"]},
        {"name": "Starboard Battery", "weapon_type": "battery", "range_cm": 30, "strength": 6,
         "arcs": ["right"]}]
LANCE = {"name": "Prow Lance", "weapon_type": "lance", "range_cm": 30, "strength": 2,
         "arcs": ["front"]}
TORP = {"name": "Prow Torpedoes", "weapon_type": "torpedo", "range_cm": 30, "strength": 6,
        "arcs": ["front"], "torpedo_speed": 30}


def _state(ships, gs_kw=None):
    gs = make_gs(ships)
    for k, v in (gs_kw or {}).items():
        setattr(gs, k, v)
    return SimState.from_gs(gs)


def test_lances_hit_on_4_whatever_the_armour():
    a = SimShip.from_ship(make_ship(id="a", player=1, x=0.0, y=0.0, heading=0.0,
                                    weapons=[dict(LANCE)]))
    t = SimShip.from_ship(make_ship(id="t", player=2, x=20.0, y=0.0, armor_prow="6+",
                                    armor_side="6+"))
    assert _expected_weapon_hits(a, LANCE, t) == 1.0


def test_sim_shooting_focuses_without_overkill():
    """The first ship finishes the 1-hit enemy; the next goes for the other."""
    ours = [make_ship(id=f"o{i}", player=1, x=20.0, y=10.0 * i, heading=90.0,
                      weapons=[dict(w) for w in GUNS]) for i in range(2)]
    # unshielded: FP6 is about one expected hit on the real table (To do 30)
    dying = make_ship(id="dying", player=2, x=40.0, y=0.0, hits_remaining=1, shields_max=0,
                      points_value=200, armor_side="5+", armor_prow="5+")
    fresh = make_ship(id="fresh", player=2, x=40.0, y=10.0, shields_max=0, points_value=200,
                      armor_side="5+", armor_prow="5+")
    st = _state(ours + [dying, fresh])
    scored = _apply_expected_combat(st, 1)
    by = {s.id: s for s in st.ships}
    assert by["dying"].is_destroyed
    assert by["fresh"].hits_remaining < by["fresh"].hits_max      # the second ship moved on
    # the kill adds its 200 VP less what crippling it already scored (25% + 0.2 a hit)
    assert 110 < scored < 200


def test_sim_torpedoes_fire_once_and_ignore_shields():
    me = make_ship(id="me", player=1, x=0.0, y=0.0, heading=0.0, weapons=[dict(TORP)])
    me.ordnance_loaded_torps = True
    t = make_ship(id="t", player=2, x=25.0, y=0.0, shields_max=4, turrets=0,
                  armor_prow="4+", armor_side="4+", points_value=100)
    st = _state([me, t])
    _apply_expected_combat(st, 1)
    by = {s.id: s for s in st.ships}
    assert abs(by["t"].hits_remaining - (8 - 6 * 0.5)) < 1e-9     # 4 shields untouched
    assert by["t"].shields_remaining == 4 and not by["me"].torps_loaded


def test_sim_explosion_hits_ships_close_by():
    """A capital ship killed in the sim may blow up (s.34): nearby ships take
    the expected blast."""
    killer = make_ship(id="k", player=1, x=0.0, y=0.0, heading=90.0, weapons=[dict(w) for w in GUNS])
    victim = make_ship(id="v", player=2, x=20.0, y=0.0, hits_remaining=1, shields_max=0,
                       points_value=150)
    neighbour = make_ship(id="n", player=2, x=26.0, y=0.0, shields_max=0, points_value=150)
    st = _state([killer, victim, neighbour])
    _apply_expected_combat(st, 1)
    by = {s.id: s for s in st.ships}
    assert by["v"].is_destroyed and by["n"].hits_remaining < by["n"].hits_max


def test_sim_uses_the_real_table_and_resets_shields():
    me = make_ship(id="me", player=1, x=170.0, y=50.0, heading=0.0, speed=20)
    st = _state([me, make_ship(id="t", player=2, x=10.0, y=10.0)],
                {"table_width": 180.0, "table_height": 120.0})
    st.ships[0].shields_remaining = 0
    nxt = _simulate_turn(st, 1, {"me": (0.0, 20.0)}, {})
    me2 = next(s for s in nxt.ships if s.id == "me")
    assert me2.x == 180.0 and me2.shields_remaining == me2.shields_max


def test_leaf_values_staying_out_of_the_enemy_guns():
    """Same VP banked, but in one state our ship sits on an enemy broadside:
    next turn's expected swing makes that worse."""
    enemy = make_ship(id="e", player=2, x=40.0, y=40.0, heading=0.0,
                      weapons=[dict(w) for w in GUNS], points_value=150)
    safe = make_ship(id="me", player=1, x=0.0, y=0.0, heading=0.0, points_value=150)
    exposed = make_ship(id="me", player=1, x=40.0, y=55.0, heading=0.0, points_value=150)
    assert _evaluate(_state([safe, enemy]), 1) > _evaluate(_state([exposed, enemy]), 1)


def test_win_score_gambles_when_behind_and_plays_safe_when_ahead():
    """Owner (To do 2): with a turn limit the expert AI scores the chance of
    winning. Behind, more fighting to come (wider spread) is worth more;
    ahead, less is."""
    from src.lookahead_ai import win_score
    behind_quiet = win_score(-100.0, 10.0, 150.0, 1, 1000.0)
    behind_brawl = win_score(-100.0, 200.0, 150.0, 1, 1000.0)
    ahead_quiet = win_score(100.0, 10.0, 150.0, 1, 1000.0)
    ahead_brawl = win_score(100.0, 200.0, 150.0, 1, 1000.0)
    assert behind_brawl > behind_quiet and ahead_quiet > ahead_brawl
    # more VP is always better, even when the result is all but settled
    assert win_score(900.0, 0.0, 150.0, 0, 1000.0) > win_score(800.0, 0.0, 150.0, 0, 1000.0)


def _brawl_states(behind: bool):
    """Our gunship and theirs, alike; a crippled 400pt ship far away puts one
    side 100 VP behind. Last turn of the game. "brawl": the two gunships
    broadside to broadside at 20cm; "quiet": out of range of each other."""
    def scene(close):
        a = make_ship(id="a", player=1, x=50.0, y=50.0, heading=0.0, shields_max=1,
                      weapons=[dict(w) for w in GUNS], points_value=150)
        b = make_ship(id="b", player=2, x=50.0, y=70.0 if close else 115.0, heading=0.0,
                      shields_max=1, weapons=[dict(w) for w in GUNS], points_value=150)
        hurt = make_ship(id="h", player=1 if behind else 2, x=170.0, y=5.0, heading=0.0,
                         hits_remaining=4, points_value=400)
        return _state([a, b, hurt], {"turn_number": 5, "turn_limit": 5,
                                     "table_width": 180.0, "table_height": 120.0})
    return scene(True), scene(False)


def test_expert_leaf_takes_the_brawl_only_when_behind_at_the_end():
    brawl, quiet = _brawl_states(behind=True)
    assert _evaluate(brawl, 1) > _evaluate(quiet, 1)
    brawl, quiet = _brawl_states(behind=False)
    assert _evaluate(quiet, 1) > _evaluate(brawl, 1)
    # without a turn limit the leaf stays expected VP (the two are about even)
    brawl, quiet = _brawl_states(behind=True)
    brawl.turn_limit = quiet.turn_limit = None
    assert abs(_evaluate(brawl, 1) - _evaluate(quiet, 1)) < 0.02


def test_expert_root_moves_pay_the_path_hazards(monkeypatch):
    """To do 11 b: the expert search's sim has no terrain or ordnance, so each
    root move pays the normal AI's path-hazard cost. Closing on a harmless
    target, the expert's best move with nothing in the way clips an asteroid
    field placed there; with the field on the table it picks a move clear of
    it (and without the cost it would not)."""
    from tests.conftest import make_phenomenon, DiceStub
    from src.ai_hazards import move_hazard_vp
    import src.lookahead_ai as lookahead_ai
    from src.lookahead_ai import LookaheadAI
    from src.turn_controller import TurnController
    monkeypatch.setattr(lookahead_ai, "_minimax", lambda *args, **kwargs: 0.0)
    field = None

    def scene(with_field, cost=True):
        nonlocal field
        me = make_ship(id="me", player=1, x=40.0, y=60.0, heading=0.0, speed=20,
                       weapons=[dict(w) for w in GUNS], points_value=180, turrets=0)
        foe = make_ship(id="foe", player=2, x=100.0, y=60.0, heading=180.0, speed=0,
                        weapons=[], points_value=180)
        gs = make_gs([me, foe])
        gs.table_width, gs.table_height = 180.0, 120.0
        if with_field:
            gs.phenomena = [field.to_dict()]
        dice = DiceStub([])
        ai = LookaheadAI(1, TurnController(gs, dice), gs, dice)
        ai.difficulty = "expert"
        ai.DEPTH = 2
        ai.ROOT_MOVES = 999          # every candidate: the ordering (which counts
        #                              hazards) mustn't filter the moves here
        ai._vp_to_score = lambda st: 1.0
        if not cost:
            ai._vp_to_score = lambda st: 0.0
            # the root ordering (normal move score) sees hazards too; blind it
            ai._position_penalty = lambda *a, **k: 0.0
        ship = gs.get_ship_by_id("me")
        cmds = ai._plan_move_toward(ship, gs.get_ship_by_id("foe"), "", 0)
        return ai, ship, cmds

    def risk(ai, ship, cmds):
        nonlocal field
        from src.movement import validate_movement
        gs = make_gs([ship])
        gs.phenomena = [field.to_dict()]
        res = validate_movement(ship, cmds, "", table_width=180.0, table_height=120.0)
        path = list(res.path)
        return move_hazard_vp(ship, path[-1], path, gs, "")["vp"]
    # the field goes where its best move ends without one, so that move clips it
    from src.movement import validate_movement
    ai0, ship0, cmds0 = scene(False)
    end = validate_movement(ship0, cmds0, "", table_width=180.0, table_height=120.0).path[-1]
    field = make_phenomenon("asteroid_field", x=end[0], y=end[1], width=4.0, height=4.0)
    assert risk(ai0, ship0, cmds0) > 0           # its best move would clip the field
    without_cost = risk(*scene(True, cost=False))
    with_cost = risk(*scene(True))
    assert without_cost > 0 and with_cost == 0.0


def test_search_work_counts_candidate_ship_moves():
    from src.lookahead_ai import LookaheadAI, _WORK, _generate_best_moves
    from src.turn_controller import TurnController
    from tests.conftest import DiceStub

    foe = make_ship(id="foe", player=2, x=100.0, y=60.0, speed=0, weapons=[])

    def work_for(ours):
        gs = make_gs(ours + [foe])
        dice = DiceStub([])
        ai = LookaheadAI(1, TurnController(gs, dice), gs, dice)
        _WORK.count = 0
        _generate_best_moves(SimState.from_gs(gs), 1, ai)
        return _WORK.count

    one = make_ship(id="one", player=1, x=40.0, y=60.0, weapons=[])
    two = make_ship(id="two", player=1, x=40.0, y=80.0, weapons=[])
    assert work_for([one]) > 0
    assert work_for([one, two]) > work_for([one])


def test_search_decisions_do_not_consult_wall_clock(monkeypatch):
    import src.lookahead_ai as lookahead_ai
    from src.lookahead_ai import LookaheadAI
    from src.turn_controller import TurnController
    from tests.conftest import DiceStub

    monkeypatch.delenv("BFG_SEARCH_STATS", raising=False)
    monkeypatch.setattr(lookahead_ai.time, "monotonic",
                        lambda: (_ for _ in ()).throw(AssertionError("clock consulted")))
    ours = make_ship(id="ours", player=1, x=40.0, y=60.0, weapons=[])
    foe = make_ship(id="foe", player=2, x=100.0, y=60.0, speed=0, weapons=[])
    gs = make_gs([ours, foe])
    dice = DiceStub([])
    ai = LookaheadAI(1, TurnController(gs, dice), gs, dice, difficulty="normal")
    ai.ROOT_MOVES = 2

    assert ai._plan_move_toward(gs.get_ship_by_id("ours"), gs.get_ship_by_id("foe"), "", 0)


def test_expert_values_its_own_ordnance_in_flight():
    """To do 2: our salvo in flight is part of the expert's search. It hits an
    enemy that stays in its path (both ordnance phases of the turn), misses one
    that moves out of it, and the leaf counts it while it is still flying."""
    from src.models import OrdnanceMarker
    from src.lookahead_ai import _ordnance_swing
    us = make_ship(id="u", player=1, x=0.0, y=60.0, heading=0.0, points_value=200)
    foe = make_ship(id="f", player=2, x=50.0, y=0.0, heading=90.0, speed=20,
                    points_value=200, hits_max=8, armor_side="5+", armor_prow="6+")
    gs = make_gs([us, foe])
    salvo = OrdnanceMarker(id="t1", ordnance_type="torpedo_standard", owner_player=1,
                           launched_by="u", x=10.0, y=0.0, heading=0.0, strength=6, speed=30)
    gs.add_ordnance(salvo)
    st = SimState.from_gs(gs, ord_player=1)
    assert len(st.ordnance) == 1 and not SimState.from_gs(gs).ordnance
    assert _ordnance_swing(st, 1) > 0
    assert _evaluate(st, 1) > _evaluate(SimState.from_gs(gs), 1)
    stays = _simulate_turn(st, 1, {}, {"f": (0.0, 1)})
    assert next(s for s in stays.ships if s.id == "f").hits_remaining < 8 and not stays.ordnance
    dodges = _simulate_turn(st, 1, {}, {"f": (0.0, 20)})
    assert next(s for s in dodges.ships if s.id == "f").hits_remaining == 8
    # the enemy's ordnance isn't simulated (the root's hazard cost counts it)
    assert not SimState.from_gs(gs, ord_player=2).ordnance


def test_search_depth_by_difficulty():
    """Owner: easy looks 0 turns ahead (no search), normal 1, hard 3, expert 5,
    master 10 or to the end of the game, whichever is shorter."""
    from src.lookahead_ai import DEPTH_FOR
    assert DEPTH_FOR["easy"] == 0
    from src.lookahead_ai import LookaheadAI
    from src.turn_controller import TurnController
    from tests.conftest import DiceStub
    gs = make_gs([make_ship(id="a", player=1), make_ship(id="b", player=2)])
    tc = TurnController(gs, DiceStub([]))
    depth = {d: LookaheadAI(1, tc, gs, DiceStub([]), d)._depth_now()
             for d in ("normal", "hard", "expert", "master")}
    assert depth == {"normal": 1, "hard": 3, "expert": 5, "master": 10}
    gs.turn_limit, gs.turn_number = 6, 3            # four turns left, counting this one
    assert LookaheadAI(1, tc, gs, DiceStub([]), "master")._depth_now() == 4
    assert LookaheadAI(1, tc, gs, DiceStub([]), "expert")._depth_now() == 4


def test_easy_plays_for_expected_vp_and_very_easy_takes_shortcuts():
    """Owner: easy is the normal AI's expected-VP play without the lookahead;
    very easy makes the simplifications (the closest valid target, owner...)."""
    from src.ai_player import AIPlayer
    from src.lookahead_ai import DEPTH_FOR
    from src.turn_controller import TurnController
    from tests.conftest import DiceStub
    assert DEPTH_FOR["easy"] == DEPTH_FOR["very_easy"] == 0
    gun = {"name": "Port", "weapon_type": "battery", "range_cm": 30, "strength": 8,
           "arcs": ["left"]}
    me = make_ship(id="me", player=1, x=0.0, y=0.0, heading=0.0, weapons=[dict(gun)])
    weak = make_ship(id="w", player=2, x=0.0, y=20.0, hits_remaining=1, shields_max=0,
                     points_value=200)
    fresh = make_ship(id="f", player=2, x=10.0, y=22.0, points_value=200)
    gs = make_gs([me, weak, fresh])
    picks = {}
    for d in ("easy", "very_easy"):
        dice = DiceStub([2])                      # target priority tests pass (2D6 = 2)
        ai = AIPlayer(1, TurnController(gs, dice), gs, dice, d)
        ai._committed = {}
        seen = set()
        for i in range(20):
            gs.rng_counter = i
            ai._committed = {}                       # a fresh phase each time
            t = ai._pick_target(gs.get_ship_by_id("me"), gun, [gs.get_ship_by_id("w"), gs.get_ship_by_id("f")])
            seen.add(t.id if t else None)
        picks[d] = seen
    assert picks["easy"] == {"w"}                  # always the kill worth most
    assert picks["very_easy"] == {"w"}             # the closest valid target
    # ... even when a farther target is worth more
    gs.update_ship(make_ship(id="w", player=2, x=0.0, y=20.0, points_value=50))
    gs.update_ship(make_ship(id="f", player=2, x=10.0, y=22.0, hits_remaining=1,
                             shields_max=0, points_value=300))
    ai = AIPlayer(1, TurnController(gs, DiceStub([])), gs, DiceStub([]), "very_easy")
    assert ai._pick_target(gs.get_ship_by_id("me"), gun,
                           [gs.get_ship_by_id("w"), gs.get_ship_by_id("f")]).id == "w"
