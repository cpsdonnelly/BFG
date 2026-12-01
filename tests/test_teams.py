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
