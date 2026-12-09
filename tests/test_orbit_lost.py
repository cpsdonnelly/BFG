"""Space Station Critical Hits, Orbit Lost (Appendix 3, Rulebook p.62)."""
from src.models import Phenomenon
from src.star_forts import orbit_lost
from tests.conftest import DiceStub, make_gs, make_ship


def _gs(x=60.0, crit=True):
    st = make_ship(id="st", name="Station", player=1, x=x, y=50.0,
                   critical_damage=[{"crit_type": "orbit_lost", "name": "Orbit Lost"}] if crit else [])
    gs = make_gs([st])
    gs.add_phenomenon(Phenomenon(id="pl", phenomenon_type="planet_medium", x=40.0, y=50.0,
                                 radius=10.0))
    return gs


def test_station_falls_d6_towards_the_planet():
    gs = _gs()
    dice = DiceStub([4])
    orbit_lost(gs, 1, dice)
    s = gs.get_ship_by_id("st")
    assert abs(s.x - 56.0) < 1e-9 and s.y == 50.0 and not s.is_destroyed
    assert dice._idx == 1


def test_station_hitting_the_marker_is_destroyed():
    gs = _gs(x=55.0)                       # 3.4cm between the base (1.6cm) and the planet
    dice = DiceStub([4])
    orbit_lost(gs, 1, dice)
    s = gs.get_ship_by_id("st")
    assert s.is_destroyed and abs(s.x - 51.6) < 1e-9
    assert dice._idx == 1


def test_no_fall_without_the_crit_or_for_the_other_player():
    gs = _gs(crit=False)
    dice = DiceStub([6])
    orbit_lost(gs, 1, dice)
    gs2 = _gs()
    orbit_lost(gs2, 2, dice)
    assert gs.get_ship_by_id("st").x == 60.0 and gs2.get_ship_by_id("st").x == 60.0
    assert dice._idx == 0
