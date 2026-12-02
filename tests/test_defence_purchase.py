"""Planetary defences bought at deployment (owner ruling C3 (c)): Surprise
Attack, Planetary Assault and Exterminatus roll the defender's D6 x 10 per
500pts (or part) at the scenario's start and spend it on planetary defences,
placed in the planet's gravity well."""
import math

from tests.conftest import make_ship, make_gs, DiceStub
from src.models import Phenomenon
from src import defence_purchase as dp
from src.scenarios import fixed_placements


def _gs(mode="surprise_attack", pts=1000):
    att = make_ship(id="a", player=1, points_value=900)
    dfn = make_ship(id="d", player=2, points_value=pts, faction="imperial_navy_gothic")
    gs = make_gs([att, dfn])
    gs.scenario_mode, gs.scenario_attacker = mode, 1
    gs.add_phenomenon(Phenomenon(id="scenario_planet", phenomenon_type="planet_medium",
                                 x=60.0, y=60.0, width=10.0, height=10.0, radius=5.0))
    return gs


def test_roll_is_d6_x10_per_500_or_part():
    gs = _gs(pts=1001)                         # three portions of 500
    dice = DiceStub([4, 6, 2])
    assert dp.roll_points(gs, dice) == 120
    assert dice._idx == 3


def test_run_buys_until_done_and_places_in_the_well():
    gs = _gs()
    dice = DiceStub([6, 6])                    # 120pts
    seen = []

    def choose(options, best, left):
        seen.append((left, best))
        return best
    dp.run(gs, dice, choose)
    assert dice._idx == 2
    info = gs.scenario_state[dp.KEY]
    assert info["points"] == 120 and info["spent"] == 120 and info["ids"]
    assert seen[0][0] == 120 and seen[0][1]
    pl = next(p for p in gs.get_phenomena() if p.id == "scenario_planet")
    for sid, (x, y, _h) in fixed_placements(gs).items():
        assert sid in info["ids"]
        assert math.hypot(x - pl.x, y - pl.y) <= pl.gravity_well_radius


def test_done_buys_nothing_and_other_scenarios_skip():
    gs = _gs()
    dp.run(gs, DiceStub([3, 3]), lambda o, b, l: None)
    assert gs.scenario_state[dp.KEY]["ids"] == []
    gs2 = _gs(mode="confrontation")
    dp.run(gs2, DiceStub([]), lambda o, b, l: b)
    assert dp.KEY not in (gs2.scenario_state or {})


def test_auto_spends_the_most_reachable_points_in_a_random_mix():
    # owner: random valid defences, using up as much of the points as possible.
    # Imperial choices cost 5 (orbital mine), 30 (three platforms), 40
    # (minefield), 90 (dock), 150 (station), 400 (Blackstone): 100pts are spent in full
    mixes = set()
    for seed in range(12):
        gs = _gs()
        gs.game_seed = seed
        st = dict(gs.scenario_state or {})
        st[dp.KEY] = {"points": 100, "spent": 0, "ids": []}
        gs.scenario_state = st
        while True:
            left = 100 - gs.scenario_state[dp.KEY]["spent"]
            pick = dp.auto_pick(gs, left)
            if pick is None or dp.buy(gs, pick) is None:
                break
        assert gs.scenario_state[dp.KEY]["spent"] == 100
        mixes.add(tuple(sorted(s.ship_class for s in gs.get_ships()
                               if s.id in gs.scenario_state[dp.KEY]["ids"])))
    assert len(mixes) > 1


def test_auto_is_the_same_for_the_same_game():
    picks = []
    for _ in range(2):
        gs = _gs()
        gs.game_seed = 7
        picks.append(dp.auto_pick(gs, 120))
    assert picks[0] == picks[1]


def test_support_limits_on_bought_defences():
    # 06_support-assets.md Limits: 0-2 Minefields (Pelucidar: 4), Blackstones of
    # one type, an Activated one per full 750pts of other ships
    from src.scenario_fleets import support_limit_errors
    assert support_limit_errors(["Minefield"] * 2, 1000) == []
    assert support_limit_errors(["Minefield"] * 3, 1000)
    assert support_limit_errors(["Minefield"] * 4, 1000, "pelucidar") == []
    assert support_limit_errors(["Blackstone Fortress", "Activated Blackstone Fortress"], 2000)
    assert support_limit_errors(["Activated Blackstone Fortress"], 700)
    gs = _gs()
    for _ in range(2):
        st = dict(gs.scenario_state or {})
        st[dp.KEY] = {"points": 500, "spent": 0, "ids": list((st.get(dp.KEY) or {}).get("ids", []))}
        gs.scenario_state = st
        assert dp.buy(gs, "Minefield")
    assert "Minefield" not in [e.ship_class for e in dp.choices(gs, 500)]
