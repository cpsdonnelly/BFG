"""Ramilies Star Fort / Fortress-Monastery quadrants (src/star_forts.py)."""
from tests.conftest import make_ship, make_gs, DiceStub
from src.ship_catalog import find_ship_class
from src.models import Ship, BlastMarker
from src import star_forts as sf


def _fort(name="Ramilies Star Fort", upgrades=(), **kw):
    d = find_ship_class(name).to_ship_dict(name="Fort", player=1, ship_id="F",
                                            upgrades=list(upgrades))
    d.update(dict(x=60.0, y=60.0, heading=0.0, leadership=8), **kw)
    return Ship.from_dict(d)


def _split(*others, **kw):
    gs = make_gs([_fort(**kw)] + list(others))
    sf.expand(gs)
    return gs


def test_split_into_four_quadrants_and_the_basilica():
    gs = _split()
    quads, bas = sf.parts(gs, "F")
    assert len(quads) == 4 and sf.is_basilica(bas)
    assert sorted(round(q.heading) for q in quads) == [0, 90, 180, 270]
    q = gs.get_ship_by_id("F~front")
    assert (q.hits_max, q.shields_max, q.turrets, q.leadership) == (12, 4, 4, 8)
    assert {w["name"] for w in q.weapons} == {"Macrobatteries", "Lances", "Launch Bays"}
    assert {w["name"] for w in bas.weapons} == {"Macrobatteries", "Torps"}
    assert sum(s.points_value for s in quads) == 875 and bas.points_value == 0
    sf.expand(gs)                                     # only once
    assert len(gs.ships) == 5


def test_attacks_hit_the_quadrant_facing_the_attacker():
    gs = _split()
    front, left = gs.get_ship_by_id("F~front"), gs.get_ship_by_id("F~left")
    assert not sf.hidden_from(front, 100.0, 62.0) and sf.hidden_from(left, 100.0, 62.0)
    assert not sf.hidden_from(left, 61.0, 100.0)
    assert sf.hidden_from(gs.get_ship_by_id("F"), 100.0, 60.0)     # the basilica
    # the AI's targets
    from tests.test_ai_move_candidates import _ai
    att = make_ship(id="a", player=2, x=100.0, y=60.0, heading=180.0,
                    weapons=[{"name": "Gun", "weapon_type": "battery", "range_cm": 60,
                              "strength": 6, "arcs": ["front"]}])
    ai, gs2 = _ai([_fort(), att])
    sf.expand(gs2)
    enemies = [s for s in gs2.get_ships() if s.player == 1]
    valid = ai._valid_targets(gs2.get_ship_by_id("a"), att.weapons[0], enemies)
    assert [v.id for v in valid] == ["F~front"]


def test_blast_markers_count_on_their_side_and_the_neighbours():
    from src.geometry import current_shields
    gs = _split()
    gs.add_blast_marker(BlastMarker(id="b", x=64.0, y=60.0))     # on the front edge
    bms = gs.get_blast_markers()
    assert current_shields(gs.get_ship_by_id("F~front"), bms) == 3
    assert current_shields(gs.get_ship_by_id("F~left"), bms) == 3
    assert current_shields(gs.get_ship_by_id("F~rear"), bms) == 4


def test_basilica_breached_hits_every_quadrant_and_loses_its_weapons():
    from src.combat import roll_critical_hit
    gs = _split()
    q = gs.get_ship_by_id("F~front")
    dice = DiceStub([11, 2])                           # 11, then the D3 (2): +2 all round
    roll_critical_hit(q, dice, gs)
    gs.update_ship(q)
    assert dice._idx == 2 and gs.get_ship_by_id("F~front").hits_remaining == 10
    assert all(gs.get_ship_by_id(f"F~{s}").hits_remaining == 10 for s in sf.SIDES)
    assert gs.get_ship_by_id("F").weapons == []


def test_last_quadrant_lost_destroys_the_station():
    from src.combat import resolve_catastrophic
    gs = _split()
    for side in ("front", "left", "rear"):
        q = gs.get_ship_by_id(f"F~{side}")
        q.status, q.hits_remaining = "destroyed", 0
        gs.update_ship(q)
    last = gs.get_ship_by_id("F~right")
    last.hits_remaining = 0
    gs.update_ship(last)
    dice = DiceStub([3])                               # Structural Collapse
    resolve_catastrophic(gs.get_ship_by_id("F~right"), dice, gs)
    assert dice._idx == 1 and gs.get_ship_by_id("F").status == "destroyed"
    assert any(p.id == "F_collapse" and p.width == 15.0 for p in gs.get_phenomena())


def test_rotation_massed_turrets_and_basilica_damage():
    from src.ordnance import get_massed_turret_bonus
    from src.combat import apply_damage
    gs = _split(upgrades=[sf.ROTATE_CW])
    sf.rotate(gs, 1)
    assert round(gs.get_ship_by_id("F~front").heading) == 315
    assert round(gs.get_ship_by_id("F").heading) == 315
    q = gs.get_ship_by_id("F~front")
    assert get_massed_turret_bonus(q, gs.get_ships()) == 2           # its two neighbours
    dice = DiceStub([1] * 8)                           # 4 hits on 4 shields: no crit checks
    apply_damage(gs.get_ship_by_id("F"), 4, dice, gs, ignores_shields=True, rolled_to_hit=False)
    assert sum(12 - gs.get_ship_by_id(f"F~{s}").hits_remaining for s in sf.SIDES) == 4


def test_only_a_space_hulk_boards_it_and_teleports_hit_the_facing_quadrant():
    from src.hit_and_run import check_teleport_eligibility
    a = make_ship(id="a", player=2, x=66.0, y=60.0)
    gs = _split(a)
    gs.rule_hit_and_run = True
    front, rear = gs.get_ship_by_id("F~front"), gs.get_ship_by_id("F~rear")
    assert sf.boarding_forbidden(a, front)
    assert not check_teleport_eligibility(gs.get_ship_by_id("a"), rear, gs)[0]


def test_area_damage_falls_only_on_the_quadrant_facing_it():
    from src.combat import apply_damage
    gs = _split()
    for side in sf.SIDES:
        q = gs.get_ship_by_id(f"F~{side}")
        apply_damage(q, 1, DiceStub([]), gs, ignores_shields=True, rolled_to_hit=False,
                     origin=(80.0, 60.0), no_crits=True)
    assert [12 - gs.get_ship_by_id(f"F~{s}").hits_remaining for s in sf.SIDES] == [1, 0, 0, 0]


def test_station_re_rolls_for_its_own_parts_or_the_fleet_with_the_commander():
    from src.turn_controller import TurnController
    gs = _split()                                     # Ramilies: one free re-roll
    assert gs.get_ship_by_id("F").own_rerolls == 1
    quads, _b = sf.parts(gs, "F")
    assert len(quads) == 4 and all(q.own_rerolls == 0 for q in quads)
    tc = TurnController.__new__(TurnController)
    tc.gs = gs
    assert tc._own_reroll_holder(quads[0]).id == "F"
    assert _split(upgrades=["Station: 2 re-rolls"]).get_ship_by_id("F").own_rerolls == 3
    fm = _split(name="Fortress-Monastery", upgrades=["Station: 1 re-roll"])
    assert fm.get_ship_by_id("F").own_rerolls == 1
    led = _split(upgrades=["Station: 1 re-roll"], is_flagship=True, rerolls_remaining=1)
    b = led.get_ship_by_id("F")
    assert b.own_rerolls == 0 and b.rerolls_remaining == 1 + 2    # joined the commander's


def test_docking_halt_burn_retros_pier_dice_and_reload():
    from tests.conftest import make_ship
    from src.optional_rules import set_ship_source
    from src.movement import get_effective_speed, command_check_ld
    from src.end_phase import _dock_bonus
    import math
    probe = _fort()
    r = probe.base_radius
    sr = make_ship().base_radius
    d = r + sr                                    # in base contact
    a = math.radians(45.0)                        # the front / left pier
    pier = make_ship(id="p", player=1, x=60.0 + d * math.cos(a), y=60.0 + d * math.sin(a),
                     ordnance_loaded_torps=False,
                     weapons=[{"name": "Torps", "weapon_type": "torpedo", "strength": 6}])
    side = make_ship(id="s", player=1, x=60.0 + d, y=60.0)           # front, no pier
    gs = _split(pier, side)
    set_ship_source(gs.get_ships)
    gs.active_player = 1
    s = gs.get_ship_by_id("s")
    assert sf.dock_station(s, gs.get_ships()).id == "F"
    assert get_effective_speed(s, "")[0] == 0
    assert command_check_ld(s, "burn_retros", gs)["auto"] == "pass"
    assert _dock_bonus(gs.get_ship_by_id("p"), gs) == 4 and _dock_bonus(s, gs) == 0
    sf.pier_reloads(gs, 1)
    assert not gs.get_ship_by_id("p").ordnance_loaded_torps
    sf.pier_reloads(gs, 1)                        # the second turn docked: reloaded
    assert gs.get_ship_by_id("p").ordnance_loaded_torps
    rot = _split(make_ship(id="s", player=1, x=60.0 + d, y=60.0),
                 upgrades=[sf.ROTATE_CW])
    assert sf.dock_station(rot.get_ship_by_id("s"), rot.get_ships()) is None


def test_basilica_under_every_quadrants_orders():
    from src.optional_rules import set_ship_source
    from src.combat import effective_battery_firepower
    from src.scenarios import orders_forbidden
    from src.turn_controller import TurnController
    gs = _split()
    set_ship_source(gs.get_ships)
    quads, bas = sf.parts(gs, "F")
    assert orders_forbidden(gs, bas)
    w = next(w for w in bas.weapons if w.get("weapon_type") == "battery")
    full = effective_battery_firepower(bas, w)
    q = gs.get_ship_by_id(quads[0].id)
    q.special_order = "brace_for_impact"
    gs.update_ship(q)
    bas = gs.get_ship_by_id("F")
    assert sf.under_order(bas, "brace_for_impact")
    assert effective_battery_firepower(bas, w) == (full + 1) // 2
    q2 = gs.get_ship_by_id(quads[1].id)
    q2.special_order = "lock_on"
    gs.update_ship(q2)
    assert sf.under_order(gs.get_ship_by_id("F"), "lock_on")       # both at once
    b = gs.get_ship_by_id("F")
    b.ordnance_loaded_torps = False
    gs.update_ship(b)
    tc = TurnController.__new__(TurnController)
    tc.gs = gs
    tc.apply_passed_order(gs.get_ship_by_id(quads[2].id), "reload_ordnance")
    assert gs.get_ship_by_id("F").ordnance_loaded_torps
