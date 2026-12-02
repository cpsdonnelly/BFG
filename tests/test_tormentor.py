"""The Dark Eldar Tormentor Spire (Xenos pp.11-12): an immobile high orbit
defence, Ld 8, its own crit table, Night Shields (+10cm for enemy shooting and
teleports), a Polarization Field (no solar flares, no blast marker hits),
Solar Collector Scarred halving every weapon, and its start-of-turn crits."""
from tests.conftest import make_ship, make_gs, DiceStub
from src.ship_catalog import get_ship_class
from src.tables import crit_table_for, TORMENTOR_CRITICAL_HITS
from src.combat import (check_weapon_in_range, shooting_distance, effective_battery_firepower)
from src.models import Phenomenon, armament_halved
from src.dark_eldar import tormentor_turn_start, polarization_field, spectral_or_polarized

RULES = ["dark_eldar", "shadowfield", "tormentor_crits", "night_shields",
         "polarization_field", "immobile"]


def _tor(**kw):
    base = dict(id="t", player=2, ship_type="defense", x=50.0, y=50.0, hits_max=10,
                hits_remaining=10, leadership=8, special_rules=list(RULES))
    base.update(kw)
    return make_ship(**base)


def test_catalog_entry():
    e = get_ship_class("dark_eldar", "Tormentor Class Spire")
    assert e.playable and not e.unsupported and e.leadership == 8
    assert {"immobile", "tormentor_crits", "night_shields", "polarization_field",
            "torpedo_type:leech"} <= set(e.special_rules)
    kinds = sorted((w["weapon_type"], w.get("strength")) for w in e.weapons)
    assert kinds == [("battery", 12), ("lance", 3), ("launch_bay", 2), ("launch_bay", 4),
                     ("torpedo", 4)]
    assert crit_table_for(make_ship(special_rules=RULES)) is TORMENTOR_CRITICAL_HITS


def test_night_shields_add_10cm_for_enemies_only():
    tor = _tor()
    lunar = make_ship(id="l", player=1, x=50.0, y=25.0)          # 25cm away
    friend = make_ship(id="f", player=2, x=50.0, y=25.0)
    gun = {"name": "Batteries", "weapon_type": "battery", "range_cm": 30, "strength": 6}
    assert shooting_distance(lunar, tor) == 35.0
    assert shooting_distance(friend, tor) == 25.0
    assert not check_weapon_in_range(lunar, gun, tor.x, tor.y, tor)
    assert check_weapon_in_range(lunar, gun, tor.x, tor.y)        # no target given: plain range


def test_solar_collector_halves_every_weapon():
    gun = {"name": "Weapons Battery", "weapon_type": "battery", "range_cm": 45, "strength": 12}
    tor = _tor(critical_damage=[{"crit_type": "solar_collector"}], weapons=[gun])
    assert armament_halved(tor)
    assert effective_battery_firepower(tor, gun) == 6


def test_superstructure_and_polarization_offline_at_turn_start():
    crits = [{"crit_type": "tormentor_superstructure"}, {"crit_type": "polarization_offline"}]
    tor = _tor(critical_damage=crits)
    gs = make_gs([tor])
    gs.add_phenomenon(Phenomenon(id="p", phenomenon_type="asteroid_field", x=50.0, y=80.0,
                                 width=10.0, height=10.0))
    dice = DiceStub([1, 2])                   # the D6 (a 1), the damage's crit roll
    tormentor_turn_start(gs, dice, 2)
    assert dice._idx == 2
    t = gs.get_ship_by_id("t")
    assert t.hits_remaining == 9                          # a 1: one point of damage
    assert abs(t.y - 55.0) < 1e-6 and t.x == 50.0        # drifts 5cm towards the field
    assert not polarization_field(t) and not spectral_or_polarized(t)
    assert polarization_field(_tor()) and spectral_or_polarized(_tor())


def test_solar_flare_skips_a_polarized_tormentor():
    from src.celestial import _solar_flare
    tor = _tor(shields_max=0)
    gs = make_gs([tor])
    _solar_flare(gs, DiceStub([]))
    assert gs.get_blast_markers() == [] and gs.get_ship_by_id("t").hits_remaining == 10
