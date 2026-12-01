"""Team play (To do 22), engine slice: seats, each member's own commander and
re-roll pool, team fleets loaded with unique ids, squadrons never across
members, the team leader, AI per seat."""
import json
import os

from src.game_state import GameState
from src.fleet_loader import load_fleet_file
from src.teams import (make_teams, load_team_fleets, is_team_game, seat_ids, leader,
                       flagship_for, is_ai, points_split, seat_scope, seat_ships)
from src.turn_controller import TurnController
from src.squadrons import squadron_errors
from tests.conftest import DiceStub

GOTHIC = "data/fleets/owner_gothic_1000.json"
BAKKA = "data/fleets/owner_bakka_1000.json"
TAU = "data/fleets/owner_tau_merchant_1000.json"


def _team_gs(ai1=None, ai2=None):
    gs = GameState()
    gs.teams = make_teams([{"fleet": GOTHIC, "ai": ai1}, {"fleet": BAKKA, "ai": ai2}],
                          [{"fleet": TAU}])
    for sh in load_team_fleets(gs, load_fleet_file):
        gs.add_ship(sh)
    return gs


def test_team_fleets_load_with_their_seats():
    gs = _team_gs()
    assert is_team_game(gs) and seat_ids(gs, 1) == ["1a", "1b"]
    ships = gs.get_ships()
    ids = [s.id for s in ships]
    assert len(ids) == len(set(ids))                       # unique across the team
    one = [s for s in ships if s.player == 1]
    assert {s.controller for s in one} == {"1a", "1b"}
    n_gothic = len(json.load(open(GOTHIC))["ships"])
    assert len(seat_ships(gs, 1, "1a")) == n_gothic
    # each member's squadrons keep their own names
    sq = {s.squadron_id for s in one if s.squadron_id}
    assert all(":" in q for q in sq)
    # an ordinary game is unchanged
    plain = GameState()
    assert not is_team_game(plain) and seat_ids(plain, 1) == [""]


def test_each_member_has_their_own_commander_and_rerolls():
    gs = _team_gs()
    flags = [s for s in gs.get_ships() if s.player == 1 and s.is_flagship]
    assert {s.controller for s in flags} == {"1a", "1b"}
    a_ship = next(s for s in seat_ships(gs, 1, "1a") if not s.is_flagship)
    b_ship = next(s for s in seat_ships(gs, 1, "1b") if not s.is_flagship)
    assert flagship_for(gs, 1, a_ship).controller == "1a"
    assert flagship_for(gs, 1, b_ship).controller == "1b"
    tc = TurnController(gs, DiceStub([]))
    fa, fb = flagship_for(gs, 1, a_ship), flagship_for(gs, 1, b_ship)
    a0, b0 = fa.rerolls_remaining, fb.rerolls_remaining
    assert a0 > 0 and b0 > 0
    assert tc.get_fleet_rerolls(1, a_ship) == a0
    assert tc.use_fleet_reroll(1, a_ship)
    assert gs.get_ship_by_id(fa.id).rerolls_remaining == a0 - 1   # A's own pool
    assert gs.get_ship_by_id(fb.id).rerolls_remaining == b0       # B's untouched


def test_squadrons_never_mix_team_members():
    gs = _team_gs()
    a = next(s for s in seat_ships(gs, 1, "1a") if s.ship_type == "escort")
    b = next(s for s in seat_ships(gs, 1, "1b") if s.ship_type == "escort")
    errs = squadron_errors([a, b], "x")
    assert any("different players on a team" in e for e in errs)


def test_seat_scope_limits_the_players_ships():
    gs = _team_gs()
    with seat_scope(gs, "1b"):
        assert {s.controller for s in gs.player_ships(1)} == {"1b"}
    assert {s.controller for s in gs.player_ships(1)} == {"1a", "1b"}


def test_team_leader_and_ai_seats():
    gs = _team_gs(ai1=False, ai2=True)
    flags = {s.controller: s for s in gs.get_ships() if s.player == 1 and s.is_flagship}
    for sid, ld in (("1a", 7), ("1b", 9)):
        f = flags[sid]
        f.leadership = ld
        gs.update_ship(f)
    assert leader(gs, 1) == "1b"                      # the highest commander's Ld
    gs.teams["1"]["leader"] = "1a"
    assert leader(gs, 1) == "1a"                      # nominated
    a_ship = seat_ships(gs, 1, "1a")[0]
    b_ship = seat_ships(gs, 1, "1b")[0]
    assert not is_ai(gs, 1, a_ship) and is_ai(gs, 1, b_ship)


def test_points_split_equally_by_default():
    assert points_split(1500, 2) == [750, 750]
    assert points_split(1000, 3) == [334, 333, 333]
    assert points_split(1500, 2, [2, 1]) == [1000, 500]


def test_ordinary_game_flagship_unchanged():
    from tests.conftest import make_ship, make_gs
    f = make_ship(id="f", player=1, is_flagship=True, rerolls_remaining=2)
    s = make_ship(id="s", player=1)
    gs = make_gs([f, s])
    tc = TurnController(gs, DiceStub([]))
    assert tc.get_flagship(1).id == "f" and tc.get_fleet_rerolls(1, gs.get_ship_by_id("s")) == 2
    assert os.path.exists(GOTHIC)


def test_a_mixed_team_ai_plays_its_members_then_the_humans_theirs(tmp_path):
    """The game flow with a mixed team (To do 22): in the team's phase the AI
    plays its member's ships, then hands the phase to the human member, whose
    choices list only their own ships; ending the phase gives every ship back."""
    from src.dice import DiceRoller, DiceSource, set_source
    from src.headless_game import HeadlessGame
    from src.models import Ship
    from src.ship_catalog import find_ship_class
    set_source(DiceSource(5, record=True))
    gs = GameState(game_name="teams", game_seed=5)
    gs.table_width, gs.table_height = 120.0, 90.0
    gs.dice_mode = "auto"
    gs.turn_limit = 4
    gs.teams = make_teams([{"fleet": "", "ai": True}, {"fleet": "", "ai": False}],
                          [{"fleet": "", "ai": True}])
    spec = ((1, "1a", "Lunar Class Cruiser", 40.0, 30.0), (1, "1b", "Lunar Class Cruiser", 40.0, 60.0),
            (2, "2a", "Murder Class Cruiser", 80.0, 45.0))
    for p, seat, n, x, y in spec:
        d = find_ship_class(n).to_ship_dict(n, p, ship_id=f"{seat}_s1")
        d.update(x=x, y=y, heading=0.0 if p == 1 else 180.0, leadership=8, controller=seat)
        gs.add_ship(Ship.from_dict(d))
    tc = TurnController(gs, DiceRoller(mode="auto"), save_dir=str(tmp_path / "s"))
    game = HeadlessGame(tc)
    gs.ai_spectator = False                    # the team seats decide who is the AI
    game._begin_turn1()
    game.root.run(lambda: gs.active_player == 1 and gs.current_phase == "movement"
                  and not game._is_ai_turn(), 120)
    assert gs.active_player == 1 and gs.current_phase == "movement"
    assert not game._is_ai_turn()              # the human member's part of the phase
    assert "1a_s1" in tc.ships_moved           # the AI member moved its ship
    assert [s.id for s in tc.get_unmoved_ships()] == ["1b_s1"]   # only the human's
    # the human moves (here: marked) and ends the phase; every ship counts again
    tc.mark_ship_moved("1b_s1")
    game._end_phase()
    assert {s.id for s in gs.player_ships(1)} == {"1a_s1", "1b_s1"}


def test_only_the_team_leaders_admiral_counts():
    """Owner: in Kill the Admiral, Chance Encounter and Rescue only the team
    leader's flagship is the admiral."""
    from src.teams import is_admiral
    from src.scenario import check_scenario_end
    gs = _team_gs()
    gs.teams["1"]["leader"] = "1b"
    flags = {s.controller: s for s in gs.get_ships() if s.player == 1 and s.is_flagship}
    assert is_admiral(gs, flags["1b"]) and not is_admiral(gs, flags["1a"])
    gs.scenario_mode = "kill_admiral"
    a = flags["1a"]
    a.status, a.hits_remaining = "destroyed", 0
    gs.update_ship(a)
    assert check_scenario_end(gs) is None          # a member's admiral: the game goes on
    b = gs.get_ship_by_id(flags["1b"].id)
    b.status, b.hits_remaining = "destroyed", 0
    gs.update_ship(b)
    assert check_scenario_end(gs)["winner"] == 2   # the leader's: it ends
