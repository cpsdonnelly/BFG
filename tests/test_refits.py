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


def test_engine_and_xenos_refit_stats():
    d = dict(ship_type="cruiser", speed=20, hits_max=8, hits_remaining=8, special_rules=[],
             weapons=[{"name": "Dorsal Lances", "weapon_type": "lance", "range_cm": 60,
                       "strength": 2, "arcs": ["left", "front", "right"]}])
    d2 = refits.apply(d, "refit:aux_power")
    assert d2["speed"] == 25
    d3 = refits.apply(d, "refit:xenos_emplacement")
    assert [w["strength"] for w in d3["weapons"]] == [3] and d["weapons"][0]["strength"] == 2
    d4 = refits.apply(dict(d, weapons=[]), "refit:xenos_emplacement")
    assert d4["weapons"][0]["range_cm"] == 60 and d4["weapons"][0]["strength"] == 1
    d5 = refits.apply(d, "refit:manoeuvring_thrusters")
    assert "turn_distance_minus5" in d5["special_rules"]
    assert not refits.can_take(d, "refit:rail_torps")             # no torpedoes


def test_refraction_shield_signal_jamming_and_mgdf():
    from src.combat import shooting_distance
    from src.necrons import enemy_contacts
    from src.movement import blast_markers_to_slow
    a = make_ship(id="a", player=1, x=0.0, y=0.0)
    t = make_ship(id="t", player=2, x=30.0, y=0.0, special_rules=["refit:refraction_shield"])
    assert shooting_distance(a, t) == 40.0 and shooting_distance(a, t, teleport=True) == 30.0
    j = make_ship(id="j", player=2, special_order="lock_on",
                  special_rules=["refit:signal_jamming"])
    gs = make_gs([a, j])
    assert not enemy_contacts(gs, gs.get_ship_by_id("a"))
    assert blast_markers_to_slow(make_ship(special_rules=["refit:nav_shields"])) > 100


def test_silent_running_and_extraordinary_repairs():
    from src.disengage import get_disengage_ld_modifiers, attempt_disengage
    from src.end_phase import big_mek_restore
    s = make_ship(id="s", player=1, x=50.0, y=50.0, heading=0.0, leadership=6,
                  special_rules=["refit:silent_running"])
    gs = make_gs([s])
    assert get_disengage_ld_modifiers(gs.get_ship_by_id("s"), gs)["effective_ld"] == 8
    attempt_disengage(gs.get_ship_by_id("s"), DiceStub([12]), gs)
    assert abs(gs.get_ship_by_id("s").x - 60.0) < 1e-9
    r = make_ship(id="r", hits_max=8, hits_remaining=5, special_rules=["refit:extra_repair"])
    gs = make_gs([r])
    dice = DiceStub([1, 2, 3, 4, 6])
    big_mek_restore(gs.get_ship_by_id("r"), dice, gs)
    assert dice._idx == 5 and gs.get_ship_by_id("r").hits_remaining == 6


def test_refit_purchases_where_the_booklet_allows_them():
    from src.ship_catalog import find_ship_class
    from src.booklet_options import ship_option_errors
    mow = find_ship_class("Rogue Trader Man O' War (base Brig)")
    names = {u.name for u in mow.upgrades_available}
    assert "Imperial refit: Targeting Matrix" in names and "Xenos refit: Refraction Shield" in names
    assert "Xenos refit: Gravity Anchor" in names
    assert not [e for e in ship_option_errors(mow, ["Imperial refit: Targeting Matrix",
                                                    "Xenos refit: Refraction Shield"])
                if "refit" in e]
    three = ["Imperial refit: Targeting Matrix", "Xenos refit: Refraction Shield",
             "Imperial refit: Extra Turrets"]
    from src.fortune import fortune_errors           # two, or three by Warrant of Trade
    rows = [{"entry": mow, "upgrades": three + ["Warrant of Trade: Exiled from Power"]}]
    assert any("up to 2 Special Refits" in e for e in fortune_errors(rows, "rt_expedition"))
    cutter = find_ship_class("Xenos Cutter")
    costs = {u.points_cost for u in cutter.upgrades_available if "refit:" in u.name}
    assert max(costs) <= 10
    lunar = find_ship_class("Lunar Cruiser")
    opt = next(u for u in lunar.upgrades_available
               if u.name == "Radical Ordo Xenos: Xenos refit: Signal Jamming Array")
    assert any("Ordo Xenos" in r for r in opt.restrictions)


def test_jink_engines():
    from src.actions import apply_hits
    t = make_ship(id="t", player=2, leadership=8, hits_max=8, shields_max=0,
                  special_rules=["refit:jink_engines"])
    a = make_ship(id="a", player=1, x=t.x + 20.0)
    gs = make_gs([a, t])
    refits.jink_start(gs, DiceStub([7]), 1)               # 7 <= Ld 8: it jinks
    assert f"jink:{gs.turn_number}" in gs.get_ship_by_id("t").special_rules
    dice = DiceStub([6, 2, 1, 1])                         # saves: one 6; then a crit check
    apply_hits(gs, dice, "t", 2, 6, "a")
    assert dice._idx == 3 and gs.get_ship_by_id("t").hits_remaining == 7
    b = gs.get_ship_by_id("t")
    b.special_order = "brace_for_impact"
    gs.update_ship(b)
    assert refits.jink_saves(gs, DiceStub([]), gs.get_ship_by_id("t"), 2, "a") == 0


def test_xenos_cutter_squadron_shares_its_refit():
    from src.ship_catalog import find_ship_class
    from src.fleet_lists import cutter_refit_errors
    c = find_ship_class("Xenos Cutter")
    rows = [{"entry": c, "squadron_id": "a", "upgrades": ["Xenos refit: Extra Turrets"]},
            {"entry": c, "squadron_id": "a", "upgrades": ["Xenos refit: Extra Turrets"]}]
    assert cutter_refit_errors(rows) == []
    rows[1]["upgrades"] = []
    assert cutter_refit_errors(rows)


def test_evasive_jets():
    s = make_ship(id="s", player=2, leadership=8, heading=0.0,
                  special_rules=["refit:evasive_jets"])
    gs = make_gs([s])
    assert refits.evasive_turn(gs, DiceStub([8]), "s", -45.0)
    t = gs.get_ship_by_id("s")
    assert t.heading == 315.0
    from src.scenarios import orders_forbidden
    gs.turn_number += 1
    assert orders_forbidden(gs, gs.get_ship_by_id("s"))
    gs.turn_number += 1
    assert not orders_forbidden(gs, gs.get_ship_by_id("s"))
    assert not refits.evasive_turn(gs, DiceStub([9]), "s", 45.0)      # failed: no turn
    assert gs.get_ship_by_id("s").heading == 315.0
    assert refits.ai_evasive(gs, gs.get_ship_by_id("s")) == 0       # no enemy guns: no turn


def test_gravity_anchor_pivots_toward_the_guns():
    gun = {"name": "Port battery", "weapon_type": "battery", "strength": 6, "range_cm": 45,
           "arcs": ["left"]}
    s = make_ship(id="s", player=1, heading=0.0, x=50.0, y=50.0, weapons=[gun],
                  special_rules=["refit:gravity_anchor"])
    e = make_ship(id="e", player=2, x=50.0 + 20.0 * 0.7071, y=50.0 + 20.0 * 0.7071,
                  points_value=180)
    gs = make_gs([s, e])
    from src.combat import check_weapon_in_arc
    d = refits.ai_anchor(gs, gs.get_ship_by_id("s"))
    refits.anchor_end(gs, 1)
    t = gs.get_ship_by_id("s")
    assert d != 0 and check_weapon_in_arc(t, gun, e.x, e.y)
