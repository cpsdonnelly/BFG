"""The commander's VPs are scored once (booklet update 63, A3: "a commander's
cost must not be scored twice if the ship is later crippled or destroyed"):
commander killed, the opponent scores the commander's cost and the ship the
rest of its points; destroyed, the whole ship once."""
from tests.conftest import make_ship, make_gs
from src.victory_points import calculate_victory_points

CMD = "Vice Admiral (Ld 8)"            # 50pts on a 180pt Lunar


def _lunar(**kw):
    base = dict(id="l", player=1, ship_class="Lunar Class Cruiser", points_value=230,
                upgrades=[CMD], hits_max=8, hits_remaining=8,
                critical_damage=[{"crit_type": "bridge_smashed"}])
    base.update(kw)
    return make_ship(**base)


def test_commander_killed_then_crippled_scores_the_cost_once():
    s = _lunar(hits_remaining=4)
    vp = calculate_victory_points(make_gs([s]))[2]
    assert vp["total"] == 50 + 180 // 4


def test_commander_killed_then_destroyed_scores_the_ship_once():
    s = _lunar(hits_remaining=0, status="destroyed")
    assert calculate_victory_points(make_gs([s]))[2]["total"] == 230


def test_commander_killed_ship_unharmed_otherwise():
    s = _lunar()
    assert calculate_victory_points(make_gs([s]))[2]["total"] == 50
