"""Tyranid biomorph effects (Xenos p.103): Psychic Scream (-1 Ld to enemy
vessels within 30cm, at most -3), Accelerated Healing (+2 damage-control dice),
Vanguard Link (pyro-acid batteries shift left within 15cm of a vessel with
Pheromone Sprayers), Tenacity (pyro-acid and bio-plasma at full strength on
All Ahead Full / Burn Retros / Come to New Heading)."""
from tests.conftest import make_ship, make_gs, DiceStub
from src.subplots import leadership
from src.end_phase import get_repair_info
from src.combat import get_column_shifts, effective_battery_firepower, lance_strength
from src.tyranids import pyro_acid, bio_plasma


def test_psychic_scream_up_to_three():
    lunar = make_ship(id="l", player=1, x=0.0, y=0.0, leadership=8)
    hives = [make_ship(id=f"h{i}", player=2, x=10.0 + i, y=0.0, special_rules=["psychic_scream"])
             for i in range(4)]
    far = make_ship(id="far", player=2, x=40.0, y=0.0, special_rules=["psychic_scream"])
    assert leadership(make_gs([lunar, hives[0]]), lunar) == 7
    assert leadership(make_gs([lunar] + hives), lunar) == 5            # at most -3
    assert leadership(make_gs([lunar, far]), lunar) == 8                # beyond 30cm
    friend = make_ship(id="f", player=1, x=5.0, y=0.0, special_rules=["psychic_scream"])
    assert leadership(make_gs([lunar, friend]), lunar) == 8


def test_accelerated_healing_two_more_dice():
    s = make_ship(id="t", player=2, hits_max=8, hits_remaining=4,
                  special_rules=["tyranid", "repair_dice:2"],
                  critical_damage=[{"crit_type": "fire", "repairable": True,
                                    "description": "Fire!"}])
    gs = make_gs([s])
    gs.active_player = 2
    dice = DiceStub([1, 1, 1, 1, 1, 6])
    info = get_repair_info(gs.get_ship_by_id("t"), dice, gs)
    assert info["num_dice"] == 6 and dice._idx == 6


def test_vanguard_link_and_tenacity():
    w = pyro_acid("Prow", 30, 4, ["front", "left", "right"])
    a = make_ship(id="a", player=2, x=0.0, y=0.0, special_rules=["tyranid", "vanguard_link"],
                  weapons=[w])
    spray = make_ship(id="s", player=2, x=10.0, y=0.0, special_rules=["pheromone_sprayers"])
    t = make_ship(id="t", player=1, x=20.0, y=0.0)
    base = get_column_shifts(a, t, [], [], [a, t], w)
    linked = get_column_shifts(a, t, [], [], [a, spray, t], w)
    assert linked == base - 1
    a2 = make_ship(id="a", player=2, x=0.0, y=0.0, special_rules=["tyranid", "tenacity"],
                   special_order="all_ahead_full", weapons=[w])
    plain = make_ship(id="a", player=2, x=0.0, y=0.0, special_rules=["tyranid"],
                      special_order="all_ahead_full", weapons=[w])
    assert effective_battery_firepower(a2, w, t) == 4
    assert effective_battery_firepower(plain, w, t) == 2
    bp = bio_plasma("Dorsal", 30, 3, ["front"])
    assert lance_strength(a2, t, bp, 3) == 3 and lance_strength(plain, t, bp, 3) == 2


def test_pheromone_rage_attack_rating_three():
    from src.ship_catalog import get_ship_class, get_upgrades_for_ship
    from src.scenarios import attack_rating
    from src.fleet_lists import option_allowed
    e = get_ship_class("tyranids", "Charybdis Class Hive Ship")
    names = [u.name for u in get_upgrades_for_ship(e)]
    assert "Pheromone Rage (attack rating 3)" in names
    assert option_allowed("Pheromone Rage (attack rating 3)", ["tyranid_hive"])
    assert not option_allowed("Pheromone Rage (attack rating 3)", ["tyranid_gestating"])
    hive = make_ship(id="h", player=2, faction="tyranids", points_value=200,
                     special_rules=["tyranid"])
    gs = make_gs([hive])
    assert attack_rating(gs, 2) == 2
    rage = make_ship(id="h", player=2, faction="tyranids", points_value=200,
                     special_rules=["tyranid", "pheromone_rage"])
    assert attack_rating(make_gs([rage]), 2) == 3
