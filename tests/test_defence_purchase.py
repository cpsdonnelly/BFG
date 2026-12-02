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
    assert info["points"] == 120 and 0 < info["spent"] <= 120 and info["ids"]
    assert seen[0] == (120, dp.auto_pick(gs, 120) or seen[0][1])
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
