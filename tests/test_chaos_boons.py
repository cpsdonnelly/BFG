"""God-fleet boons: Warp Beasts, Strands of Fortune, the Berzerker Tide."""
from tests.conftest import make_ship, make_gs, DiceStub
from src import chaos_boons as cb


def test_warp_beasts_once_past_shields_and_reactive_hulls():
    s = make_ship(id="s", player=1, x=50.0, y=50.0, special_rules=["warp_beasts", "mark:tzeentch"])
    t = make_ship(id="t", player=2, x=60.0, y=50.0, shields_max=4, hits_max=8, points_value=180)
    gs = make_gs([s, t])
    dice = DiceStub([3, 1, 1, 1])                 # D6 = 3; 3 crit checks
    cb.shooting_start(gs, 1, dice)
    assert gs.get_ship_by_id("t").hits_remaining == 5 and dice._idx == 4
    assert not cb.beasts_ready(gs.get_ship_by_id("s"))
    n = make_ship(id="n", player=2, x=60.0, y=50.0, shields_max=4, hits_max=8,
                  special_rules=["necron", "reactive_hull:4"])
    gs = make_gs([make_ship(id="s", player=1, x=50.0, y=50.0, special_rules=["warp_beasts"]), n])
    dice = DiceStub([2, 1, 1])                    # no reactive hull save rolled
    cb.loose_beasts(gs, dice, "s", "n")
    assert gs.get_ship_by_id("n").hits_remaining == 6 and dice._idx == 3


def test_strands_turn_a_failed_re_roll_into_a_pass():
    s = make_ship(id="s", player=1, special_rules=["strands_of_fortune"])
    gs = make_gs([s])
    out = cb.strands_rescue(gs, gs.get_ship_by_id("s"), {"passed": False})
    assert out["passed"] and cb.STRANDS_USED in gs.get_ship_by_id("s").special_rules
    assert not cb.strands_rescue(gs, gs.get_ship_by_id("s"), {"passed": False})["passed"]


def test_berzerker_tide_after_a_won_boarding_action():
    a = make_ship(id="a", player=1, special_rules=["mark:khorne", "berzerker_tide"])
    t = make_ship(id="t", player=2, hits_max=8)
    gs = make_gs([a, t])
    dice = DiceStub([3, 7, 7])                    # D3 = 2; two criticals (7: Fire)
    cb.tide_crits(gs, dice, [gs.get_ship_by_id("a")], gs.get_ship_by_id("t"), True)
    assert dice._idx == 3 and len(gs.get_ship_by_id("t").critical_damage) == 2
    from src.scenarios import orders_forbidden
    assert orders_forbidden(gs, gs.get_ship_by_id("a"))


def test_fleet_load_gives_the_khorne_fleet_its_tide():
    from src.fleet_loader import fleet_to_ships
    from src.ship_catalog import find_ship_class
    d = find_ship_class("Carnage Cruiser").to_ship_dict(name="c", player=1,
                                                        upgrades=["Mark of Khorne"])
    s = fleet_to_ships({"ships": [d], "fleet_list": "chaos_khorne"}, 1)[0]
    assert "berzerker_tide" in s.special_rules


def test_berzerker_tide_extra_attack_craft_then_no_reload():
    bay = {"name": "Launch Bays", "weapon_type": "launch_bay", "strength": 2,
           "craft_types": ["fighter", "bomber"]}
    a = make_ship(id="a", player=1, x=50.0, y=50.0, weapons=[bay],
                  special_rules=["mark:khorne", "berzerker_tide"])
    t = make_ship(id="t", player=2, x=65.0, y=50.0)
    gs = make_gs([a, t])
    from src.ordnance import launch_attack_craft, fleet_craft_slots
    launch_attack_craft(gs.get_ship_by_id("a"), bay, "bomber", 2, gs)
    assert fleet_craft_slots(gs, 1) == 0
    dice = DiceStub([5])                          # D3 = 3
    cb.tide_launch(gs, dice, 1)
    extra = [o for o in gs.ordnance if "tide_extra" in o["special_rules"]]
    assert dice._idx == 1 and len(extra) == 3 and len(gs.ordnance) == 5
    assert all(o["ordnance_type"] == "bomber" for o in extra)
    assert fleet_craft_slots(gs, 1) == 0          # extras outside the launch limit
    cb.tide_launch(gs, DiceStub([]), 1)           # once a launch
    assert len(gs.ordnance) == 5
    from src.turn_controller import TurnController
    tc = TurnController.__new__(TurnController)
    tc.gs = gs
    gs.turn_number += 2                           # its next turn (IGOUGO)
    tc.apply_passed_order(gs.get_ship_by_id("a"), "reload_ordnance")
    assert not gs.get_ship_by_id("a").ordnance_loaded_craft
    gs.turn_number += 2
    tc.apply_passed_order(gs.get_ship_by_id("a"), "reload_ordnance")
    assert gs.get_ship_by_id("a").ordnance_loaded_craft


def test_berzerker_tide_craft_need_an_enemy_within_20cm():
    bay = {"name": "Launch Bays", "weapon_type": "launch_bay", "strength": 2,
           "craft_types": ["fighter"]}
    a = make_ship(id="a", player=1, x=50.0, y=50.0, weapons=[bay],
                  special_rules=["mark:khorne", "berzerker_tide"])
    gs = make_gs([a, make_ship(id="t", player=2, x=100.0, y=50.0)])
    from src.ordnance import launch_attack_craft
    launch_attack_craft(gs.get_ship_by_id("a"), bay, "fighter", 1, gs)
    assert cb.tide_launchers(gs, 1) == []
