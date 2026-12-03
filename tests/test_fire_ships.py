"""Fire Ships (support assets, 06_support-assets.md)."""
from tests.conftest import make_ship, make_gs, DiceStub
from src.ship_catalog import find_ship_class
from src.models import Ship
from src import fire_ships as fsm


def _fs(**kw):
    d = find_ship_class("Fire Ship").to_ship_dict(name="Fire Ship", player=1, ship_id="f")
    d.update(dict(x=50.0, y=50.0, heading=0.0), **kw)
    return Ship.from_dict(d)


def _fires(s):
    return sum(1 for c in s.critical_damage if c.get("crit_type") == "fire")


def test_detonation_sets_fires_in_range_and_removes_ordnance():
    near = make_ship(id="n", player=2, x=58.0, y=50.0)
    friend = make_ship(id="m", player=1, x=50.0, y=58.0)
    far = make_ship(id="z", player=2, x=100.0, y=50.0)
    gs = make_gs([_fs(), near, friend, far])
    gs.ordnance.append({"id": "o1", "x": 55.0, "y": 50.0, "owner_player": 2})
    dice = DiceStub([3, 3, 4, 5])                 # 3D6 = 10cm; D3 from 5 = 3
    res = fsm.detonate(gs, dice, "f")
    assert dice._idx == 4 and res["range"] == 10 and res["fires"] == 3
    assert _fires(gs.get_ship_by_id("n")) == 3 and _fires(gs.get_ship_by_id("m")) == 3
    assert _fires(gs.get_ship_by_id("z")) == 0 and not gs.ordnance
    assert gs.get_ship_by_id("f").status == "destroyed" and gs.blast_markers


def test_braced_cannot_and_aaf_costs_one_ld():
    from src.movement import command_check_ld
    f = _fs(special_order="brace_for_impact")
    assert not fsm.can_detonate(f)
    need = command_check_ld(_fs(), "all_ahead_full")
    assert need["needed"] == 6 and "Fire Ship -1" in need["mods"]


def test_destroyed_by_damage_detonates_on_a_six():
    from src.combat import resolve_catastrophic
    near = make_ship(id="n", player=2, x=55.0, y=50.0)
    gs = make_gs([_fs(hits_remaining=0), near])
    dice = DiceStub([6, 1, 1, 1, 2])              # the 6, then 3D6 = 3, D3 = 1
    resolve_catastrophic(gs.get_ship_by_id("f"), dice, gs)
    assert dice._idx == 5 and _fires(gs.get_ship_by_id("n")) == 1
    gs = make_gs([_fs(hits_remaining=0), make_ship(id="n", player=2, x=55.0, y=50.0)])
    dice = DiceStub([5])
    resolve_catastrophic(gs.get_ship_by_id("f"), dice, gs)
    assert dice._idx == 1 and _fires(gs.get_ship_by_id("n")) == 0


def test_ai_detonates_next_to_enemies_not_friends():
    enemies = [make_ship(id=f"e{i}", player=2, x=54.0 + 3 * i, y=50.0, points_value=200)
               for i in range(2)]
    gs = make_gs([_fs()] + enemies)
    assert fsm.ai_detonate(gs, gs.get_ship_by_id("f"))
    gs = make_gs([_fs(), make_ship(id="m", player=1, x=54.0, y=50.0, points_value=200)])
    assert not fsm.ai_detonate(gs, gs.get_ship_by_id("f"))
