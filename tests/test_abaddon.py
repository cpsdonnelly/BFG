"""Abaddon's "You Have Failed Me for the Last Time..." (07_chaos.md; src/abaddon.py)."""
from tests.conftest import make_ship, make_gs, DiceStub
from src import abaddon as ab

GUN = {"name": "Port weapons battery", "weapon_type": "battery", "strength": 6,
       "range_cm": 45, "arcs": ["left"]}
LANCE = {"name": "Prow lance", "weapon_type": "lance", "strength": 2, "range_cm": 30,
         "arcs": ["front"]}


def _lord(**kw):
    base = dict(id="ab", player=1, x=50.0, y=50.0, heading=0.0, leadership=10,
                is_flagship=True, rerolls_remaining=1, special_rules=["abaddon"],
                weapons=[dict(GUN), dict(LANCE)])
    base.update(kw)
    return make_ship(**base)


def test_failed_re_roll_on_his_own_ship_costs_a_hit():
    gs = make_gs([_lord(hits_max=12)])
    ab.note_reroll(gs, gs.get_ship_by_id("ab"), gs.get_ship_by_id("ab"))
    dice = DiceStub([1])                          # the damage's critical check
    out = ab.after_reroll(gs, dice, gs.get_ship_by_id("ab"), {"passed": False})
    assert not out["passed"] and dice._idx == 1
    assert gs.get_ship_by_id("ab").hits_remaining == 11


def test_a_passed_re_roll_or_another_commander_s_does_nothing():
    gs = make_gs([_lord(), make_ship(id="o", player=1, x=50.0, y=30.0)])
    ab.note_reroll(gs, gs.get_ship_by_id("ab"), gs.get_ship_by_id("o"))
    ab.after_reroll(gs, DiceStub([]), gs.get_ship_by_id("o"), {"passed": True})
    ab.note_reroll(gs, None, gs.get_ship_by_id("o"))
    ab.after_reroll(gs, DiceStub([]), gs.get_ship_by_id("o"), {"passed": False})
    assert not any(r.startswith(ab.WRATH) for r in gs.get_ship_by_id("ab").special_rules)


def _offender_wrath(offender):
    gs = make_gs([_lord(), offender])
    ab.note_reroll(gs, gs.get_ship_by_id("ab"), gs.get_ship_by_id("o"))
    ab.after_reroll(gs, DiceStub([]), gs.get_ship_by_id("o"), {"passed": False})
    assert f"{ab.WRATH}o" in gs.get_ship_by_id("ab").special_rules
    return gs


def test_his_wrath_half_the_guns_that_bear_then_plus_one_ld():
    # the offender 20cm off its port side; the lance (front arc) can't bear
    o = make_ship(id="o", player=1, x=50.0, y=70.0, leadership=7, hits_max=8, shields_max=1)
    gs = _offender_wrath(o)
    # port battery FP 6 -> 3 at it: one gunnery die here, a miss
    dice = DiceStub([1])
    ab.shooting_start(gs, 1, dice)
    lord = gs.get_ship_by_id("ab")
    assert lord.weapons_remaining == {"0": 3} and dice._idx == 1
    assert not any(r.startswith(ab.WRATH) for r in lord.special_rules)
    off = gs.get_ship_by_id("o")
    assert off.leadership == 8 and ab.SURVIVOR in off.special_rules


def test_out_of_reach_the_offender_is_left_to_its_fate():
    o = make_ship(id="o", player=1, x=150.0, y=150.0)
    gs = _offender_wrath(o)
    ab.shooting_start(gs, 1, DiceStub([]))
    off = gs.get_ship_by_id("o")
    assert ab.ABANDONED in off.special_rules and off.leadership == o.leadership
    assert ab.reroll_refused(gs, gs.get_ship_by_id("ab"), off)


def test_ai_counts_his_wrath_before_re_rolling():
    from src.ai_hazards import hits_vp
    from src.ai_rerolls import should_reroll
    gs = make_gs([_lord(hits_max=12, points_value=400),
                  make_ship(id="far", player=1, x=150.0, y=150.0)])
    lord = gs.get_ship_by_id("ab")
    assert abs(ab.wrath_cost(gs, lord) - hits_vp(lord, gs, 1)) < 1e-9
    assert ab.wrath_cost(gs, gs.get_ship_by_id("far")) == 0.0   # no gun bears: no hits
    other = make_gs([make_ship(id="x", player=1)])
    assert ab.wrath_cost(other, other.get_ship_by_id("x")) == 0.0   # no Abaddon
    assert isinstance(should_reroll(lord, "Brace for Impact", gs, 1), bool)
