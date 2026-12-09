"""The Planet Killer's Armageddon Gun (To do 5)."""
from tests.conftest import make_ship, make_gs, DiceStub, make_phenomenon
from src.combat import resolve_armageddon_gun, armageddon_ready
from src.ordnance import reload_ship_ordnance

GUN = {"name": "Armageddon Gun", "weapon_type": "armageddon_gun", "range_cm": 90,
       "strength": 0, "arcs": ["front"]}


def _scene():
    pk = make_ship(id="pk", player=1, x=0.0, y=0.0, heading=0.0, hits_max=14,
                   hits_remaining=14, weapons=[dict(GUN)])
    a = make_ship(id="a", player=2, x=40.0, y=0.0, shields_max=0, hits_max=8,
                  points_value=180)                                             # under the hole
    b = make_ship(id="b", player=2, x=60.0, y=3.5, shields_max=0, hits_max=8)   # template edge
    c = make_ship(id="c", player=2, x=60.0, y=20.0, shields_max=0, hits_max=8)  # missed
    return make_gs([pk, a, b, c])


def test_sweep_hits_along_the_track_then_needs_reloading():
    gs = _scene()
    dice = DiceStub([4] + [1] * 10)              # D6 hits on a; crit checks fail
    res = resolve_armageddon_gun(gs.get_ship_by_id("pk"), gs, dice)
    assert res["hits"] == {"a": 4, "b": 1}
    assert gs.get_ship_by_id("a").hits_remaining == 4
    pk = gs.get_ship_by_id("pk")
    assert armageddon_ready(pk) and "Reload" in armageddon_ready(pk)
    reload_ship_ordnance(pk)
    assert armageddon_ready(pk) is None


def test_blocked_by_an_asteroid_field():
    gs = _scene()
    gs.phenomena = [make_phenomenon("asteroid_field", x=25.0, y=0.0, width=6.0, height=6.0).to_dict()]
    res = resolve_armageddon_gun(gs.get_ship_by_id("pk"), gs, DiceStub([3]))
    assert res["blocked"] and not res["hits"] and len(gs.blast_markers) == 3


def test_ai_fires_only_when_worth_it():
    from src.ai_player import AIPlayer
    from src.turn_controller import TurnController
    gs = _scene()
    ai = AIPlayer(1, TurnController(gs, DiceStub([])), gs, DiceStub([]))
    assert ai._armageddon_value(gs.get_ship_by_id("pk")) > 0
    gs2 = make_gs([make_ship(id="pk", player=1, x=0.0, y=0.0, weapons=[dict(GUN)]),
                   make_ship(id="f", player=1, x=40.0, y=0.0, points_value=200)])
    ai2 = AIPlayer(1, TurnController(gs2, DiceStub([])), gs2, DiceStub([]))
    assert ai2._armageddon_value(gs2.get_ship_by_id("pk")) <= 0


def test_recharging_doubles_risk_the_gun():
    from src.movement import do_command_check
    gs = _scene()
    pk = gs.get_ship_by_id("pk")
    pk.special_rules = ["armageddon_spent"]
    pk.leadership = 8
    gs.update_ship(pk)
    # a double 3 passes, and the gun may fire only once more
    dice = DiceStub([3, 3])
    pk = gs.get_ship_by_id("pk")
    assert do_command_check(pk, "reload_ordnance", dice, gs=gs)["passed"] and dice._idx == 2
    pk = gs.get_ship_by_id("pk")
    assert "armageddon_last" in pk.special_rules
    reload_ship_ordnance(pk)
    gs.update_ship(pk)
    resolve_armageddon_gun(gs.get_ship_by_id("pk"), gs, DiceStub([4] + [1] * 10))
    pk = gs.get_ship_by_id("pk")
    assert "armageddon_broken" in pk.special_rules and "shut down" in armageddon_ready(pk)
    # a double 6: malfunction and a critical hit (its 2D6 total: 7)
    gs = _scene()
    pk = gs.get_ship_by_id("pk")
    pk.special_rules = ["armageddon_spent"]
    pk.leadership = 8
    gs.update_ship(pk)
    dice = DiceStub([6, 6, 7])
    pk = gs.get_ship_by_id("pk")
    assert not do_command_check(pk, "reload_ordnance", dice, gs=gs)["passed"]
    pk = gs.get_ship_by_id("pk")
    assert "armageddon_broken" in pk.special_rules and pk.critical_damage and dice._idx == 3
    # torpedoes alone: no risk, the usual 2D6
    pk.special_rules = []
    dice = DiceStub([6, 6])
    do_command_check(pk, "reload_ordnance", dice, gs=gs)
    assert "armageddon_broken" in gs.get_ship_by_id("pk").special_rules


def test_planet_killer_exterminates_from_low_orbit():
    from src import low_orbit, planet_scenarios as ps
    from src.combat import resolve_armageddon_gun, armageddon_path
    pk = make_ship(id="pk", player=1, ship_class="The Planet Killer", heading=90.0,
                   x=60.0, y=low_orbit.planet_edge_y() - 50.0,
                   special_rules=["in_low_orbit", "exterminator", "exterminator:4"])
    gs = make_gs([pk])
    gs.scenario_mode = "exterminatus"
    x0, y0, x1, y1, _b = armageddon_path(gs.get_ship_by_id("pk"), gs)
    assert abs((y1 - y0) - 60.0) < 0.6                     # 60cm on the low orbit table
    resolve_armageddon_gun(gs.get_ship_by_id("pk"), gs, DiceStub([]))
    assert gs.scenario_state.get("planet_destroyed")
    far = make_ship(id="pk", player=1, ship_class="The Planet Killer", heading=90.0,
                    x=60.0, y=low_orbit.planet_edge_y() - 59.0 - 60.0 - pk.base_radius,
                    special_rules=["in_low_orbit", "exterminator"])
    gs2 = make_gs([far])
    gs2.scenario_mode = "exterminatus"
    assert not ps.armageddon_exterminates(gs2, gs2.get_ship_by_id("pk"),
                                          armageddon_path(gs2.get_ship_by_id("pk"), gs2))


def test_planet_killer_crippled_loses_exterminatus():
    from src import planet_scenarios as ps
    pk = make_ship(id="pk", player=1, ship_class="The Planet Killer", hits_max=14,
                   hits_remaining=7, special_rules=["exterminator"])
    gs = make_gs([pk, make_ship(id="d", player=2)])
    gs.scenario_mode = "exterminatus"
    gs.scenario_attacker = 1
    assert ps.planet_killer_out(gs)


def test_planet_killer_nominated_whole():
    from src import planet_scenarios as ps
    from src.ship_catalog import find_ship_class
    from src.models import Ship
    d = find_ship_class("The Planet Killer").to_ship_dict(name="PK", player=1)
    d.update(id="pk")
    gs = make_gs([Ship(**{k: v for k, v in d.items() if k in Ship.__dataclass_fields__})])
    gs.scenario_attacker = 1
    n = len(gs.get_ship_by_id("pk").weapons)
    assert ps.nominate_exterminators(gs) == ["pk"]
    assert len(gs.get_ship_by_id("pk").weapons) == n       # prow weapons kept
