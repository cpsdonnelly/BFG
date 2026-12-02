"""The Tormentor's Webway Portal (Xenos p.12): Dark Eldar reserves at 50% of
their cost with a Tormentor in the fleet, one per three of the matching type
(s.4), counted against the list's limits; they start off the table and, from
game turn 2, after the fleet moves, arrive on a 5+ at the edge nearest the
Tormentor, one unit at a time, without their mimic engines."""
from tests.conftest import make_ship, make_gs, DiceStub
from src.ship_catalog import get_ship_class
from src.fleet_model import make_fleet_row, list_catalog, validate_fleet, fleet_data
from src.fleet_lists import WEBWAY
from src.fleet_loader import fleet_to_ships
from src.dark_eldar import webway_arrivals, webway_units

DE = "dark_eldar_raiders"


def _row(cls, key=DE, cost=None):
    e = get_ship_class("dark_eldar", cls)
    return make_fleet_row(e, list_key=key, base_cost=cost)


def test_catalog_offers_half_price_webway_reserves_options_too():
    # owner ruling: refits and upgrades change the ship's cost, so they are
    # halved too (an odd total rounds up, reading)
    web = {e.ship_class: cost for e, key, cost, _n in list_catalog(DE)
           if e is not None and key == WEBWAY + DE}
    assert web["Torture Class Cruiser"] == 230                 # the full price; the row halves
    row = _row("Torture Class Cruiser", WEBWAY + DE, 230)
    assert row["points"] == 115
    e = row["entry"]
    paid = next(u for u in e.upgrades_available if u.points_cost and u.points_cost % 2)
    row = make_fleet_row(e, upgrades=[paid.name], list_key=WEBWAY + DE, base_cost=230)
    assert row["points"] == -(-(230 + paid.points_cost) // 2)
    data = fleet_data([row], "dark_eldar", DE)
    assert data["ships"][0]["points_value"] == row["points"] == data["total_points"]


def test_one_per_three_and_a_tormentor_needed():
    ships = [_row("Torture Class Cruiser")] * 3 + [_row("Corsair Class Frigate")] * 9
    web1 = _row("Torture Class Cruiser", WEBWAY + DE, 230)
    tor = _row("Tormentor Class Spire", "")
    errs = validate_fleet(ships + [web1], DE, "", 10 ** 6)
    assert any("Tormentor" in e for e in errs)
    errs = validate_fleet(ships + [web1, tor], DE, "", 10 ** 6)
    assert not any("Webway" in e for e in errs)
    errs = validate_fleet(ships + [web1, web1, tor], DE, "", 10 ** 6)
    assert any("Webway reserves: 2 cruisers, at most one per 3" in e for e in errs)


def test_loaded_off_the_table_and_arrive_on_a_five_plus():
    rows = [_row("Torture Class Cruiser", WEBWAY + DE, 230)]
    ships = fleet_to_ships(fleet_data(rows, "dark_eldar", DE), 2)
    assert ships[0].status == "reserve" and "webway_reserve" in ships[0].special_rules
    tor = make_ship(id="t", player=2, x=100.0, y=60.0, special_rules=["tormentor_crits"])
    foe = make_ship(id="f", player=1, x=10.0, y=60.0)
    gs = make_gs([tor, foe] + ships)
    gs.active_player = 2
    gs.turn_number = 2                                # game turn 1: not yet
    assert webway_arrivals(gs, DiceStub([]), 2) is None
    gs.turn_number = 3                                # game turn 2
    dice = DiceStub([4])
    assert webway_arrivals(gs, dice, 2) is None and dice._idx == 1
    dice = DiceStub([5])
    assert webway_arrivals(gs, dice, 2) and dice._idx == 1
    s = gs.get_ship_by_id(ships[0].id)
    assert s.status == "active" and s.x > 100.0                 # the right edge, nearest
    assert "mimic_revealed" in s.special_rules and not webway_units(gs, 2)
