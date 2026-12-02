"""Tyranid phage mines (Xenos p.103): launch glands count as mine launchers;
each hull hit is a Fire critical instead of a point of damage."""
from src.fleet_loader import fleet_to_ships
from src.ordnance import lay_mines, resolve_mine_contact
from tests.conftest import DiceStub, make_ship, make_gs

GLANDS = {"name": "Thorax Launch Glands", "weapon_type": "launch_bay", "strength": 2,
          "arcs": ["front"], "craft_types": ["antibody"]}


def test_glands_lay_phage_mines_and_hits_are_fires():
    fleet = {"ships": [{"name": "Hive", "ship_class": "Hive", "faction": "tyranids",
                        "base_size": "large", "ship_type": "cruiser", "hits_max": 8,
                        "hits_remaining": 8, "weapons": [dict(GLANDS)],
                        "special_rules": ["tyranid", "phage_mines"]}]}
    hive = fleet_to_ships(fleet, 2)[0]
    launchers = [w for w in hive.weapons if w["weapon_type"] == "mine_launcher"]
    assert len(launchers) == 1 and launchers[0]["strength"] == 2
    hive.x, hive.y = 0.0, 0.0
    foe = make_ship(id="t", player=1, x=30.0, y=0.0, hits_max=8, turrets=0, armor_side="5+",
                    armor_prow="5+", armor_rear="5+")
    gs = make_gs([hive, foe])
    mines = lay_mines(gs.get_ship_by_id(hive.id), launchers[0], gs)
    assert len(mines) == 2 and all("phage" in m.special_rules for m in mines)
    # the glands' load is spent too: no craft launch this turn
    assert not gs.get_ship_by_id(hive.id).ordnance_loaded_craft
    target = gs.get_ship_by_id("t")
    rolls = [6, 6, 5, 1, 1, 1, 1, 1]           # 8D6 (no turrets): three hits on 5+
    dice = DiceStub(rolls)
    res = resolve_mine_contact(mines[0], target, dice, gs, [])
    assert dice._idx == len(rolls)
    assert res["hits"] == 3
    t = gs.get_ship_by_id("t")
    assert t.hits_remaining == 8                 # no damage...
    assert sum(1 for c in t.critical_damage if c["crit_type"] == "fire") == 3   # ...fires


def test_the_ai_values_phage_mines_as_fires():
    """The AI prices a phage mine by the fires it starts (fire_value), not as
    hull damage."""
    from src.ai_hazards import mine_value, fire_value
    hive = make_ship(id="h", player=2, x=0.0, y=0.0, special_rules=["tyranid"])
    foe = make_ship(id="t", player=1, x=12.0, y=0.0, heading=180.0, hits_max=8,
                    turrets=0, points_value=200)
    gun = make_ship(id="g", player=2, x=40.0, y=0.0, weapons=[{
        "name": "Guns", "weapon_type": "battery", "range_cm": 30, "strength": 8,
        "arcs": ["left", "front", "right"]}])
    gs = make_gs([hive, foe, gun])
    phage = mine_value(0.0, 0.0, gs, 2, 1, phage=True)
    plain = mine_value(0.0, 0.0, gs, 2, 1)
    assert phage > 0 and plain > 0 and abs(phage - plain) > 1e-9
    assert fire_value(gs.get_ship_by_id("t"), gs, 1) > 0
