"""Inquisitors, the Ordos and their upgrades (src/inquisition.py)."""
from tests.conftest import make_ship, make_gs, DiceStub
from src.ship_catalog import find_ship_class
from src import inquisition as inq


def _row(name, ups, key="navy_gothic"):
    return {"entry": find_ship_class(name), "upgrades": list(ups), "list": key}


def test_options_offered_on_imperial_capital_ships():
    names = {u.name for u in find_ship_class("Lunar Cruiser").upgrades_available}
    assert "Inquisitor (Ordo Xenos, Ld 9)" in names and "Ordo Xenos: hellfire sentry guns" in names
    d = find_ship_class("Lunar Cruiser").to_ship_dict(
        name="l", player=1, upgrades=["Inquisitor Lord (Ordo Malleus, Ld 10)",
                                      "Ordo Malleus: Grey Knight Paladins"])
    assert d["leadership"] == 10 and "hg_pick2_plus2" in d["special_rules"]


def test_fleet_checks_ordos():
    from src.booklet_options import ship_option_errors
    e = find_ship_class("Lunar Cruiser")
    assert ship_option_errors(e, ["Ordo Xenos: hellfire sentry guns"])        # needs one aboard
    rows = [_row("Lunar Cruiser", ["Inquisitor (Ordo Xenos, Ld 9)",
                                   "Ordo Hereticus: Battle Sister detachment"])]
    errs = inq.fleet_errors(rows, ["inq_detachment"])
    assert any("more than one Ordo" in x for x in errs)
    assert any("needs an Ordo Hereticus Inquisitor" in x for x in errs)
    ok = [_row("Lunar Cruiser", ["Inquisitor (Ordo Xenos, Ld 9)",
                                 "Ordo Xenos: Deathwatch kill-team"])]
    assert inq.fleet_errors(ok, ["inq_detachment"]) == []


def test_teleport_honour_guards_and_crew():
    from src.hit_and_run import teleport_raid_rolls, teleport_range, _raid_roll_modifier
    from src.boarding import _crew_damage_bonus
    s = make_ship(special_rules=["hg_pick1_plus2", "teleport_assault"])
    dice = DiceStub([2, 5])
    assert teleport_raid_rolls(s, dice, "t") == [5] and dice._idx == 2
    assert teleport_range(s) == 20
    t = make_ship(id="t", player=2)
    assert _raid_roll_modifier(["hg_pick1_plus2", "space_marine_crew", "teleport_attack"], t) == 2
    assert _crew_damage_bonus(make_ship(special_rules=["battle_sisters"])) == 1
    assert _crew_damage_bonus(make_ship(special_rules=["battle_sisters", "celestians"])) == 2
    assert inq.teleport_reroll(["celestians"]) and not inq.teleport_reroll(
        ["celestians", "battle_sisters"])


def test_retinue_forces_a_raid_re_roll():
    from src.hit_and_run import resolve_raids
    t = make_ship(id="t", player=2, special_rules=["inq_retinue"])
    gs = make_gs([t])
    dice = DiceStub([5, 1])                       # a working 5, re-rolled to a 1: no effect
    s = resolve_raids(1, gs.get_ship_by_id("t"), False, dice, gs)
    assert dice._idx == 2 and s["failures"] == 1


def test_gun_cutter_swap_with_an_inquisitor_aboard():
    from src.ship_catalog import find_ship_class
    e = find_ship_class("Dictator Cruiser")
    opt = next(u for u in e.upgrades_available if u.name == "Inquisitor: gun-cutters")
    assert opt.points_cost == 0 and any(r.startswith("requires_any:") for r in opt.restrictions)
    d = e.to_ship_dict(name="x", player=1,
                       upgrades=["Inquisitor (Ordo Xenos, Ld 9)", "Inquisitor: gun-cutters"])
    bays = [w for w in d["weapons"] if w.get("weapon_type") == "launch_bay"]
    assert [(w["strength"], w["craft_types"]) for w in bays] == [(1, ["gun_cutter"])] * 2
