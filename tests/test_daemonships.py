"""Chaos daemonships (07_chaos.md; src/daemonships.py)."""
from tests.conftest import make_ship, make_gs, DiceStub
from src import daemonships as ds


def _ds(**kw):
    base = dict(id="d", player=1, x=60.0, y=60.0, leadership=8, hits_max=8, hits_remaining=8,
                special_rules=["daemonship", "ds_warp"], status="reserve",
                weapons=[{"name": "Gun", "weapon_type": "battery", "range_cm": 30,
                          "strength": 6, "arcs": ["front", "left", "right"]}])
    base.update(kw)
    return make_ship(**base)


def test_fleet_load_starts_it_in_the_warp():
    from src.fleet_loader import fleet_to_ships
    from src.ship_catalog import find_ship_class
    d = find_ship_class("Carnage Cruiser").to_ship_dict(name="c", player=1,
                                                        upgrades=["Daemonship"])
    s = fleet_to_ships({"ships": [d]}, 1)[0]
    assert s.status == "reserve" and "ds_warp" in s.special_rules


def test_translation_arrives_spectral_near_a_capital_ship():
    foe = make_ship(id="f", player=2, x=100.0, y=60.0)
    gs = make_gs([_ds(), foe])
    assert not ds.translate(gs, DiceStub([1]), "d", "f", 90.0, 60.0, 0.0)   # 1: stays
    assert ds.translate(gs, DiceStub([4]), "d", "f", 90.0, 60.0, 0.0)
    d = gs.get_ship_by_id("d")
    assert d.status == "active" and ds.spectral(d) and (d.x, d.y) == (90.0, 60.0)
    # never a target, never harmed, no fire, no orders, -1 Ld nearby
    from src.star_forts import hidden_from
    from src.combat import apply_damage
    from src.scenarios import cannot_attack, orders_forbidden
    from src.movement import command_check_ld
    assert hidden_from(d, 100.0, 60.0)
    apply_damage(d, 3, DiceStub([]), gs, ignores_shields=True)
    assert gs.get_ship_by_id("d").hits_remaining == 8
    assert cannot_attack(gs, d) and orders_forbidden(gs, d)
    f = gs.get_ship_by_id("f")
    f.leadership = 8
    assert command_check_ld(f, "lock_on", gs)["needed"] == 7


def test_materialise_haunt_and_regain_hits():
    foe = make_ship(id="f", player=2, x=100.0, y=60.0)
    gs = make_gs([_ds(), foe])
    ds.translate(gs, DiceStub([4]), "d", "f", 80.0, 60.0, 0.0)
    gs.turn_number = 3
    dice = DiceStub([10])                                  # failed Ld test (8)
    assert ds.materialise(gs, dice, "d")
    d = gs.get_ship_by_id("d")
    assert not ds.spectral(d) and "half_armament" in d.special_rules
    from src.scenarios import orders_forbidden
    assert orders_forbidden(gs, d)
    ds.turn_end(gs)
    assert "half_armament" not in gs.get_ship_by_id("d").special_rules
    d = gs.get_ship_by_id("d")
    d.hits_remaining = 4                                   # crippled
    gs.update_ship(d)
    ds.turn_end(gs)
    assert ds.haunt(gs, "d")
    d = gs.get_ship_by_id("d")
    assert d.is_disengaged and ds.haunting(d) and "ds_crippled" in d.special_rules
    gs.turn_number = 7                                     # two full turns haunting (IGOUGO)
    dice = DiceStub([4, 3])                                # arrives; D6 3 + 1 full turn = 4
    assert ds.translate(gs, dice, "d", "f", 80.0, 60.0, 0.0)
    d = gs.get_ship_by_id("d")
    assert dice._idx == 2 and d.hits_remaining == 5 and d.damage_crippled   # crippled for VP


def test_ai_choices_and_upgrade_limits():
    from src.ship_catalog import find_ship_class
    from src.fleet_model import make_fleet_row
    from src.fleet_model import validate_fleet
    foe = make_ship(id="f", player=2, x=100.0, y=60.0, ship_type="cruiser", points_value=180)
    gs = make_gs([_ds(), foe])
    near, x, y, h = ds.ai_arrival(gs, gs.get_ship_by_id("d"))
    assert near == "f" and abs(((x - 100.0) ** 2 + (y - 60.0) ** 2) ** 0.5 - 12.0) < 1e-6
    e = find_ship_class("Carnage Cruiser")
    rows = [make_fleet_row(e, upgrades=["Daemonship"], list_key="chaos_black_crusade",
                           base_cost=180) for _ in range(2)]
    errs = validate_fleet(rows, "chaos_black_crusade", "", 1500)
    assert any("Daemonships: 2" in x for x in errs)
