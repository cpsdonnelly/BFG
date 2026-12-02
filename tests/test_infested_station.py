"""The Tyranid Infested Space Station (Xenos p.116): an immobile orbital
station (Space Station crits, Ld 7, its Lance Battery as lances), with
genestealers aboard: troops doubled and 2D6 (highest) when boarding, +1 to its
raids and -1 to enemy raids on it; no other Tyranid rule, no biomorphs."""
from tests.conftest import make_ship
from src.ship_catalog import get_ship_class, get_upgrades_for_ship
from src.boarding import troop_rating, _rolls_2d6
from src.hit_and_run import _raid_roll_modifier as raid_modifier


def test_catalog_profile():
    e = get_ship_class("tyranids", "Infested Space Station")
    assert e.playable and not e.unsupported
    assert {"immobile", "space_station_crits", "genestealers"} <= set(e.special_rules)
    assert "tyranid" not in e.special_rules
    assert e.leadership == 7
    assert sorted(w["weapon_type"] for w in e.weapons) == ["battery", "lance"]
    assert get_upgrades_for_ship(e) == []


def test_genestealers_in_boarding_and_raids():
    st = make_ship(id="s", player=2, ship_type="defense", hits_max=10, hits_remaining=10,
                   turrets=4, special_rules=["immobile", "genestealers"])
    assert troop_rating(st, grappled=True) == 20
    assert _rolls_2d6(st)
    other = make_ship(id="o", player=1)
    assert raid_modifier(["genestealers"], other) == 1
    assert raid_modifier([], st) == -1
