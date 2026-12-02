"""Each side's points limit in the booklet scenarios (owner: fleets with
different limits, e.g. Navigate the Storm 750 / 1000, Pelucidar 1500 against
an Ork fleet that arrives during the game); random fleets at the side's limit,
no fleet for a side whose forces arrive."""
from tests.conftest import make_ship, make_gs
from src.scenario_forces import (ARRIVES, FLEET_NONE, FLEET_RANDOM, choice_errors,
                                 fleet_points_warnings, points_warnings, resolve_choices,
                                 side_limits, unequal)


def test_limits_from_the_forces_paragraphs():
    assert side_limits("navigate_storm", 1500)["attacker"] == 750
    assert side_limits("navigate_storm", 1500)["defender"] == 1000
    assert side_limits("pelucidar")["attacker"] == ARRIVES
    assert side_limits("pelucidar")["defender"] == 1500
    assert side_limits("chance_encounter", 1000)["attacker"] == 1250
    assert side_limits("raiders", 1500)["attacker"] == 750
    assert side_limits("daemon_blockade", 1000)["defender"] == 900
    assert side_limits("macharia")["defender"] == 2000
    lim = side_limits("confrontation", 1200)
    assert lim["attacker"] == lim["defender"] == 1200 and not unequal("confrontation", 1200)
    assert unequal("navigate_storm")


def test_points_warnings():
    assert points_warnings("navigate_storm", 1000, 1, {1: 760, 2: 1000}) == [
        "Player 1 (attacker): 760pts is over the scenario's 750pts."]
    assert points_warnings("navigate_storm", 1000, 2, {1: 1000, 2: 750}) == []
    w = points_warnings("pelucidar", 1000, 1, {1: 500, 2: 1500})
    assert len(w) == 1 and "arrive during the game" in w[0]


def test_fleet_points_warnings_from_the_ships():
    a = make_ship(id="a", player=1, points_value=800)
    d = make_ship(id="d", player=2, points_value=900)
    gs = make_gs([a, d])
    gs.scenario_mode, gs.points_limit, gs.scenario_attacker = "navigate_storm", 1000, 1
    assert fleet_points_warnings(gs) == [
        "Player 1 (attacker): 800pts is over the scenario's 750pts."]


def test_random_and_no_fleet_choices():
    built = []

    def make(pts):
        built.append(pts)
        return f"random_{pts}.json"
    out = resolve_choices("navigate_storm", 1000, 2, {1: FLEET_RANDOM, 2: FLEET_RANDOM}, make)
    assert out == {1: "random_1000.json", 2: "random_750.json"} and built == [1000, 750]
    out = resolve_choices("pelucidar", 1000, 1, {1: "orks.json", 2: FLEET_RANDOM}, make)
    assert out == {1: None, 2: "random_1500.json"}       # the Orks arrive in game
    assert resolve_choices("standard", 800, 1, {1: "a.json", 2: FLEET_RANDOM}, make)[2] \
        == "random_800.json"
    assert choice_errors("pelucidar", 1000, 1, {1: FLEET_NONE, 2: "x.json"}) == []
    assert choice_errors("navigate_storm", 1000, 1, {1: FLEET_NONE, 2: "x.json"})
    assert choice_errors("navigate_storm", 1000, None, {1: FLEET_RANDOM, 2: "x.json"})
    assert choice_errors("confrontation", 1000, None, {1: FLEET_RANDOM, 2: "x.json"}) == []
