"""Imperial Ship / Weapon Refits and Rath's Pride of Bakka (src/refits.py)."""
from tests.conftest import make_ship, make_gs, DiceStub
from src import refits


def _rath(**kw):
    base = dict(id="r", player=1, ship_type="battleship", hits_max=12, hits_remaining=12,
                speed=15, shields_max=4, turrets=6, leadership=10,
                special_rules=["pride_of_bakka"],
                weapons=[{"name": "Prow torps", "weapon_type": "torpedo", "strength": 9}])
    base.update(kw)
    return make_ship(**base)


def test_pride_of_bakka_rolls_a_ship_and_a_weapon_refit():
    gs = make_gs([_rath()])
    dice = DiceStub([4, 1, 2])        # Reinforced Hull; Extra Turrets at 6 re-rolled; Auto-loaders
    logs = refits.pride_of_bakka(gs, dice)
    s = gs.get_ship_by_id("r")
    assert dice._idx == 3 and len(logs) == 2
    assert s.hits_max == 15 and s.hits_remaining == 15 and s.speed == 10
    assert "refit:auto_loaders" in s.special_rules and s.turrets == 6
    assert "pride_of_bakka" not in s.special_rules


def test_refit_effects_on_command_checks():
    from src.movement import command_check_ld
    s = make_ship(special_rules=["refit:auto_loaders", "refit:fire_control",
                                 "refit:logic_engines"], leadership=7)
    gs = make_gs([s])
    s = gs.get_ship_by_id(s.id)
    assert command_check_ld(s, "reload_ordnance", gs, False, True)["needed"] == 8
    assert command_check_ld(s, "lock_on", gs, False, False)["needed"] == 8
    assert command_check_ld(s, "burn_retros", gs, False, True)["needed"] == 7   # no -1


def test_motion_tracking_and_turbo_weapons():
    from src.combat import effective_battery_firepower, lance_strength
    s = make_ship(special_rules=["refit:motion_tracking"], special_order="all_ahead_full")
    t = make_ship(id="t", player=2, x=s.x + 20.0)
    assert effective_battery_firepower(s, {"strength": 6, "weapon_type": "battery"}, t) == 5
    assert lance_strength(s, t, {"strength": 2}, 2) == 2
    s.special_order = "none"
    assert effective_battery_firepower(s, {"strength": 6, "weapon_type": "battery"}, t) == 6


def test_superior_damage_control_extra_die():
    from src.end_phase import _extra_dice
    assert _extra_dice(make_ship(special_rules=["refit:damage_control"])) == 1


def test_rath_fleet_checks():
    from src.fleet_lists import named_commander_errors
    from src.ship_catalog import find_ship_class
    emp, lunar = find_ship_class("Emperor Battleship"), find_ship_class("Lunar Cruiser")
    rows = [{"entry": lunar, "upgrades": ["Lord Admiral Rath (Ld 10)"]},
            {"entry": emp, "upgrades": []}]
    errs = named_commander_errors(rows, 1000)
    assert any("1500+" in e for e in errs) and any("battleship" in e for e in errs)
    rows = [{"entry": emp, "upgrades": ["Lord Admiral Rath (Ld 10)"]}]
    assert named_commander_errors(rows, 1500) == []


def test_kor_o_mesme_superior_pilots():
    from src.ordnance import pilots_save, launch_attack_craft
    assert pilots_save(["superior_pilots"], "fighter", 0) == 4
    assert pilots_save(["superior_pilots"], "bomber", 4) == 3
    assert pilots_save(["superior_pilots"], "assault_boat", 0) == 0
    assert pilots_save([], "fighter", 0) == 0
    bay = {"name": "Launch Bays", "weapon_type": "launch_bay", "strength": 2,
           "craft_types": ["fighter"]}
    s = make_ship(id="m", weapons=[bay], special_rules=["superior_pilots"])
    gs = make_gs([s])
    launch_attack_craft(gs.get_ship_by_id("m"), bay, "fighter", 1, gs)
    assert gs.ordnance[0]["resilient_save"] == 4


def test_named_flagships():
    from src.ship_catalog import find_ship_class
    from src.fleet_lists import named_commander_errors
    emp, cust = find_ship_class("Emperor Battleship"), find_ship_class("Custodian Battleship")
    names = {u.name for u in emp.upgrades_available}
    assert "The Dominus Astra" in names
    opt = next(u for u in cust.upgrades_available if u.name == "The Se'arle O'Mesme")
    assert opt.points_cost == 70
    d = cust.to_ship_dict(name="S", player=1, upgrades=["The Se'arle O'Mesme"])
    bays = [w for w in d["weapons"] if w.get("weapon_type") == "launch_bay"]
    assert all("tiger_shark" in w["craft_types"] and "manta" in w["craft_types"] for w in bays)
    rows = [{"entry": emp, "upgrades": ["The Dominus Astra"]}]
    assert any("led by Lord Admiral Rath" in e for e in named_commander_errors(rows, 2000))
    rows = [{"entry": emp, "upgrades": ["The Dominus Astra"]},
            {"entry": emp, "upgrades": ["Lord Admiral Rath (Ld 10)"]}]
    assert any("embarked" in e for e in named_commander_errors(rows, 2000))
    rows = [{"entry": emp, "upgrades": ["The Dominus Astra", "Lord Admiral Rath (Ld 10)"]}]
    assert named_commander_errors(rows, 2000) == []
