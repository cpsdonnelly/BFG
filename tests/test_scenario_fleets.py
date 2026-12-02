"""Scenario fleets (To do 36, owner): minefields, defence stations and
transports are scenario units unless the fleet's list offers them (the Rogue
Trader convoy ships); each scenario allows its own, and a fleet is checked
against a scenario's points and rules per side."""
import json

from src.ship_catalog import get_ship_class
from src.fleet_model import make_fleet_row, fleet_data, rows_from_fleet_data, fleet_total
from src.scenario_fleets import (fleet_errors, fleet_units, has_scenario_units, unit_kind,
                                 valid_sides, rules_text)

GOTHIC = "data/fleets/owner_gothic_1000.json"


def _with(units, base=GOTHIC):
    d = json.load(open(base))
    extra = fleet_data([make_fleet_row(get_ship_class(f, c)) for f, c in units], d["faction"])
    d["ships"] = d["ships"] + extra["ships"]
    return d


def test_unit_kinds_and_list_ships():
    assert unit_kind("Conventional Transport", (), "", "imperial_navy") == "transport"
    assert unit_kind("Minefield", (), "", "imperial_navy") == "minefield"
    assert unit_kind("Space Station", (), "", "imperial_navy") == "defence"
    assert unit_kind("Infested Space Station", (), "tyranid_hive", "tyranids") == "defence"
    # the Rogue Trader convoy ships are list ships, not scenario units
    assert unit_kind("Rogue Trader Carrack", ("transport:2",), "rt_detachment",
                     "rogue_traders") is None
    assert unit_kind("Rogue Trader Carrack", ("transport:2",), "", "rogue_traders") is None
    # space hulks and hive ships are list ships
    assert unit_kind("Ork Space Hulk", (), "orks_green_tide", "orks") is None
    assert unit_kind("Lunar Class Cruiser", (), "", "imperial_navy") is None


def test_plain_fleets_and_cruiser_clash():
    d = json.load(open(GOTHIC))
    assert not has_scenario_units(d)
    assert valid_sides(d, "confrontation") == ["attacker", "defender"]
    assert valid_sides(d, "cruiser_clash") == []
    assert any("attacker's 750pts" in e for e in fleet_errors(d, "navigate_storm", "attacker"))


def test_convoy_for_navigate_the_storm_only():
    d = _with([("support_assets", "Conventional Transport")] * 10)
    assert [k for _, k in fleet_units(d)] == ["transport"] * 10
    assert fleet_errors(d, "navigate_storm", "defender") == []
    errs = fleet_errors(d, "confrontation", "defender")
    assert errs == ["Conventional Transport (x10): a transport isn't allowed for the defender "
                    "in this scenario."]


def test_planet_strike_extra_points_make_a_fleet_invalid_elsewhere():
    # 1000pts of ships plus a 150pt station: Planet Strike's extra 20% (200pts)
    # pays for it; Cruiser Clash and Confrontation refuse it
    d = _with([("support_assets", "Space Station")])
    assert fleet_errors(d, "planet_strike", "defender", 1000) == []
    assert fleet_errors(d, "planet_strike", "attacker", 1000)
    assert fleet_errors(d, "confrontation", "defender", 1000)
    assert fleet_errors(d, "cruiser_clash", "defender", 1000)
    two = _with([("support_assets", "Space Station")] * 2)
    assert any("against the defender's 1000pts" in e
               for e in fleet_errors(two, "planet_strike", "defender", 1000))


def test_limited_unit_counts():
    d = json.load(open(GOTHIC))
    d["ships"] = [s for s in d["ships"] if s["ship_type"] != "escort"]
    mines = _with([("support_assets", "Minefield")] * 5, base=GOTHIC)
    assert any("At most 4 Minefield" in e for e in fleet_errors(mines, "pelucidar", "defender",
                                                                1000))


def test_rows_round_trip_prices():
    d = json.load(open(GOTHIC))
    assert fleet_total(rows_from_fleet_data(d)) == sum(s["points_value"] for s in d["ships"])


def test_rules_text():
    t = rules_text("planet_strike", 1000)
    assert "200pts extra on planetary defences" in t and "no ground facilities" in t
