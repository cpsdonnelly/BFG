"""Rogue Trader xenos (05_rogue-traders.md): the Fra'al Battlecruiser and the
Pthuxutl war cruiser's disruptor cannon."""
from tests.conftest import make_ship, make_gs, DiceStub
from src.ship_catalog import find_ship_class
from src.models import Ship


def _cat(name, **kw):
    d = find_ship_class(name).to_ship_dict(name=name, player=1, ship_id="x")
    d.update(dict(x=60.0, y=60.0, heading=0.0, leadership=8), **kw)
    return Ship.from_dict(d)


def test_fraal_battlecruiser_moves_as_a_battleship_and_flees_when_crippled():
    from src.movement import turn_distance
    from src.disengage import forced_disengage_tests, get_disengage_ld_modifiers
    b = _cat("Fra'al Battlecruiser")
    assert find_ship_class("Fra'al Battlecruiser").playable
    assert turn_distance(b, "") == 15 and "ponderous" in b.special_rules
    gs = make_gs([_cat("Fra'al Battlecruiser", hits_remaining=5),
                  make_ship(id="e", player=2, x=150.0, y=100.0)])
    ld = get_disengage_ld_modifiers(gs.get_ship_by_id("x"), gs)
    assert any("Fra'al" in m for m in ld["modifiers"])
    dice = DiceStub([4])
    res = forced_disengage_tests(gs, dice, 1)
    assert res and res[0]["success"] and dice._idx == 1


def test_ether_cannon_overloads_shields_on_a_d6_above_the_starting_shields():
    from src.combat import resolve_lances
    b = _cat("Fra'al Battlecruiser")
    t = make_ship(id="t", player=2, x=100.0, y=60.0, shields_max=2, hits_max=8)
    gs = make_gs([b, t])
    w = next(w for w in b.weapons if w.get("ether_cannon"))
    dice = DiceStub([5, 2, 4])                 # 2 dice (FP2): one hit; ether D6 4 > 2
    sr = resolve_lances(gs.get_ship_by_id("x"), gs.get_ship_by_id("t"), w, dice, gs=gs)
    assert sr.hits == 1 and dice._idx == 3 and len(gs.blast_markers) == 2
    # once per turn
    dice = DiceStub([5, 5])
    resolve_lances(gs.get_ship_by_id("x"), gs.get_ship_by_id("t"), w, dice, gs=gs)
    assert dice._idx == 2


def test_disruptor_cannon_shoots_at_incoming_ordnance():
    from src.combat import disruptor_vs_ordnance
    p = _cat("Pthuxutl War Cruiser (Notable Xenos)")
    gs = make_gs([p])
    gs.ordnance.append({"id": "o1", "x": 62.0, "y": 60.0, "owner_player": 2,
                        "ordnance_type": "torpedo_standard"})
    assert not disruptor_vs_ordnance(gs.get_ship_by_id("x"), "o1", gs, DiceStub([5]))
    assert gs.ordnance
    assert disruptor_vs_ordnance(gs.get_ship_by_id("x"), "o1", gs, DiceStub([6]))
    assert not gs.ordnance


def test_stryxis_moves_as_a_rok_and_its_weapons_never_cause_criticals():
    from src.combat import apply_damage
    from src.movement import get_effective_speed
    s = _cat("Stryxis Caravan Vessel")
    assert find_ship_class("Stryxis Caravan Vessel").playable
    assert "rok_movement" in s.special_rules and get_effective_speed(s, "") == (10, 10)
    t = make_ship(id="t", player=2, x=80.0, y=60.0, shields_max=0, hits_max=8)
    gs = make_gs([s, t])
    dice = DiceStub([])                           # no crit checks rolled at all
    apply_damage(gs.get_ship_by_id("t"), 2, dice, gs, attacker_key="x")
    assert gs.get_ship_by_id("t").hits_remaining == 6 and dice._idx == 0
    dice = DiceStub([6])                          # a ram (shields ignored): crits as normal
    apply_damage(gs.get_ship_by_id("t"), 1, dice, gs, ignores_shields=True, attacker_key="x",
                 rolled_to_hit=False)
    assert dice._idx >= 1
