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


def _docking_gs(**ship_kw):
    tor = _tor(x=50.0, y=50.0)
    base = dict(id="c", player=2, x=50.0 + tor.base_radius * 2, y=50.0, leadership=8,
                special_rules=["dark_eldar", "shadowfield"])
    base.update(ship_kw)
    cru = make_ship(**base)
    foe = make_ship(id="f", player=1, x=110.0, y=110.0)
    gs = make_gs([tor, cru, foe])
    gs.active_player, gs.turn_number = 2, 3
    return gs


def test_dock_and_undock_by_leadership_test():
    from src.dark_eldar import dock_step, docked_to
    from src.scenarios import on_standby
    gs = _docking_gs()
    dice = DiceStub([7])                              # 2D6 = 7 against Ld 8: passed
    dock_step(gs, dice, 2, lambda g, s, st, docking: True)
    assert dice._idx == 1
    c = gs.get_ship_by_id("c")
    assert docked_to(c) == "t" and on_standby(gs, c)   # held: no moving, attacks, launches
    assert f"tdock_used:{gs.turn_number}" in gs.get_ship_by_id("t").special_rules
    dice = DiceStub([11])                             # undocking failed
    dock_step(gs, dice, 2, lambda g, s, st, docking: True)
    assert docked_to(gs.get_ship_by_id("c")) == "t"
    dice = DiceStub([5])
    dock_step(gs, dice, 2, lambda g, s, st, docking: True)
    assert docked_to(gs.get_ship_by_id("c")) is None


def test_docked_all_turn_repairs_and_reloads():
    from src.dark_eldar import dock_repair_dice, dock_reloads, DOCK_RULE
    from src.end_phase import get_repair_info
    gs = _docking_gs(special_rules=["dark_eldar", "shadowfield", DOCK_RULE + "t"],
                     hits_remaining=4, ordnance_loaded_torps=False,
                     weapons=[{"name": "Torps", "weapon_type": "torpedo", "strength": 4,
                               "range_cm": 30, "arcs": ["front"]}],
                     critical_damage=[{"crit_type": "fire", "repairable": True,
                                       "description": "Fire!"}])
    c = gs.get_ship_by_id("c")
    assert dock_repair_dice(gs, c) == 2
    dice = DiceStub([1, 1, 1, 1, 1, 6])              # 4 hits + 2 docked dice
    info = get_repair_info(c, dice, gs)
    assert info["num_dice"] == 6 and info["sixes"] == 1 and dice._idx == 6
    dock_reloads(gs, 2)
    assert gs.get_ship_by_id("c").ordnance_loaded_torps
    # the station: +2 only in a turn no ship was docked with it
    t = gs.get_ship_by_id("t")
    assert dock_repair_dice(gs, t) == 2
    t.special_rules = list(t.special_rules) + [f"tdock_used:{gs.turn_number}"]
    assert dock_repair_dice(gs, t) == 0


def test_ai_docks_a_damaged_ship_far_from_the_enemy():
    from src.dark_eldar import ai_dock_wanted
    gs = _docking_gs(hits_max=8, hits_remaining=5, points_value=180, critical_damage=[
        {"crit_type": "fire", "repairable": True, "description": "Fire!"}])
    c, t = gs.get_ship_by_id("c"), gs.get_ship_by_id("t")
    assert ai_dock_wanted(gs, c, t, True)            # no guns: nothing given up


def test_hidden_base_battlezones():
    from src.dark_eldar import hidden_base_errors
    gs = make_gs([_tor()])
    assert hidden_base_errors(gs) == []                      # unknown battlezone
    gs.battlezone = 3
    assert "Inner Biosphere" in hidden_base_errors(gs)[0]
    gs.battlezone = 4
    assert hidden_base_errors(gs) == []
    gs.battlezone, gs.scenario_mode = 0, "planet_strike"   # the Primary Biosphere
    assert hidden_base_errors(gs) == []


def test_ai_estimates_respect_night_shields():
    # owner: a 30cm lance 25cm away counts as 35cm: no shot, in the AI's
    # estimates as in the game
    from src.ai_hazards import _mount_bears
    from src.lookahead_ai import SimShip, _expected_weapon_hits
    lance = {"name": "Lance", "weapon_type": "lance", "range_cm": 30, "strength": 2,
             "arcs": ["front", "left", "right", "rear"]}
    tor = _tor(x=25.0, y=0.0)
    lunar = make_ship(id="l", player=1, x=0.0, y=0.0, heading=0.0, speed=0, weapons=[lance])
    assert not _mount_bears(lunar, lance, tor)
    plain = make_ship(id="p", player=2, x=25.0, y=0.0)
    assert _mount_bears(lunar, lance, plain)
    assert _expected_weapon_hits(SimShip.from_ship(lunar), lance, SimShip.from_ship(tor)) == 0.0
    assert _expected_weapon_hits(SimShip.from_ship(lunar), lance, SimShip.from_ship(plain)) > 0.0
