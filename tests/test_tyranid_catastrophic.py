"""The Tyranid Catastrophic Damage Table (Xenos p.107)."""
from src.combat import resolve_catastrophic
from src.tables import lookup_catastrophic
from tests.conftest import DiceStub, make_ship, make_gs


def test_tyranid_ships_roll_on_their_own_table():
    nid = make_ship(id="n", special_rules=["tyranid"])
    navy = make_ship(id="v")
    assert lookup_catastrophic(7, nid) == "drifting_hulk"      # 2-7 drifting carcass
    assert lookup_catastrophic(7, navy) == "burning_hulk"
    assert lookup_catastrophic(9, nid) == "burning_hulk"       # 8-9 death throes
    assert lookup_catastrophic(9, navy) == "plasma_drive_overload"
    assert lookup_catastrophic(10, nid) == "biological_eruption"
    assert lookup_catastrophic(12, nid) == "bioplasma_detonation"


def test_bioplasma_detonation_ignores_shields():
    nid = make_ship(id="n", player=2, x=0.0, y=0.0, hits_max=8, hits_remaining=0,
                    special_rules=["tyranid"])
    foe = make_ship(id="f", player=1, x=10.0, y=0.0, hits_max=8, shields_max=2)
    gs = make_gs([nid, foe])
    # 2D6 = 12 (the stub gives the total); radius 3D6 = 12 (4, 4, 4); Strength 4 at
    # 10cm, 4+: 6, 5, 4, 1 = 3 hits past the shields; their crit checks: 1, 1, 1
    rolls = [12, 4, 4, 4, 6, 5, 4, 1, 1, 1, 1]
    dice = DiceStub(rolls)
    res = resolve_catastrophic(gs.get_ship_by_id("n"), dice, gs)
    assert res == "bioplasma_detonation"
    assert gs.get_ship_by_id("f").hits_remaining == 5
    assert len([b for b in gs.get_blast_markers() if b.id.startswith("explosion_n_")]) == 8
    assert dice._idx == len(rolls)


def test_massive_haemorrhage_sprays_bioplasma():
    from src.combat import haemorrhage_spray
    nid = make_ship(id="n", player=2, x=0.0, y=0.0, special_rules=["tyranid"])
    near = make_ship(id="a", player=1, x=5.0, y=0.0, hits_max=6, shields_max=2)
    far = make_ship(id="b", player=1, x=40.0, y=0.0, hits_max=6)
    gs = make_gs([nid, near, far])
    rolls = [8, 5, 1]                 # radius 8; a 5 hits "a" past its shields; crit check 1
    dice = DiceStub(rolls)
    haemorrhage_spray(gs.get_ship_by_id("n"), dice, gs)
    assert dice._idx == len(rolls)
    assert gs.get_ship_by_id("a").hits_remaining == 5
    assert gs.get_ship_by_id("b").hits_remaining == 6
