"""Eldar ordnance (MMS p.4, bfgxr/rules/09_eldar.md): bombers may re-roll the
attack run dice (their number of attacks; s.27 "bombers able to re-roll their
number of attacks": 4 instead of 3 when a fighter suppresses the turrets)."""
from tests.conftest import make_ship, make_gs, make_marker, DiceStub
from src.ordnance import resolve_bomber_attack
from src import waves


def _setup(rules=("eldar_mms",)):
    # 6 hits, 4 left: a hit or two cripples it (hits_vp values thresholds)
    t = make_ship(id="t", player=2, turrets=2, armor_prow="5+", armor_side="5+",
                  hits_max=6, hits_remaining=4, points_value=180)
    gs = make_gs([t])
    b = make_marker(id="b", ordnance_type="bomber", owner_player=1, strength=1,
                    special_rules=list(rules))
    return gs, b


def test_low_roll_is_rerolled_and_second_roll_stands():
    gs, b = _setup()
    # D6 1 (no attacks) -> re-roll 5: 3 attacks, 2 hits, no crits (a 1 each)
    dice = DiceStub([1, 5, 5, 5, 2, 1, 1])
    res = resolve_bomber_attack(b, gs.get_ship_by_id("t"), dice, gs)
    assert res["attacks"] == 3 and res["hits"] == 2
    assert dice._idx == 7


def test_high_roll_is_kept():
    gs, b = _setup()
    dice = DiceStub([6, 5, 2, 3, 4, 1])     # 6 - 2 turrets = 4 attacks, no re-roll; no crit
    res = resolve_bomber_attack(b, gs.get_ship_by_id("t"), dice, gs)
    assert res["attacks"] == 4 and res["hits"] == 1
    assert dice._idx == 6


def test_plain_bombers_never_reroll():
    gs, b = _setup(rules=())
    dice = DiceStub([1])                    # 1 - 2 turrets = no attacks, no re-roll
    res = resolve_bomber_attack(b, gs.get_ship_by_id("t"), dice, gs)
    assert res["attacks"] == 0
    assert dice._idx == 1


def test_human_hook_can_keep_a_low_roll():
    gs, b = _setup()
    seen = []
    gs.bomber_reroll_hook = lambda owner, target, roll, best: seen.append((roll, best)) or False
    dice = DiceStub([2])
    res = resolve_bomber_attack(b, gs.get_ship_by_id("t"), dice, gs)
    assert seen == [(2, True)]               # "Auto" would re-roll
    assert res["attacks"] == 0 and dice._idx == 1


def test_suppressed_eldar_bombers_make_four_attacks():
    gs, b = _setup()
    dice = DiceStub([5, 5, 2, 2, 1, 1])     # 4 attacks, 2 hits, no crits
    res = resolve_bomber_attack(b, gs.get_ship_by_id("t"), dice, gs, suppressed_by_fighter=True)
    assert res["attacks"] == 4 and res["hits"] == 2
    assert dice._idx == 6


def test_best_reroll_threshold():
    gs, _b = _setup()
    t = gs.get_ship_by_id("t")
    # 2 turrets: rolls 1-3 give 0 / 0 / 1 attacks, below a fresh D6's worth
    assert [waves.best_bomber_reroll(r, t, gs) for r in range(1, 7)] == \
        [True, True, True, False, False, False]


def test_wave_value_counts_the_reroll():
    # one bomber, 2 turrets, no shots: D6-2 averages 10/6; re-rolling 1-3
    # gives (3 x 10/6 + 2 + 3 + 4) / 6 attacks; hits on 5+ (1/3)
    plain = waves.wave_split_value(0, 1, 2, 0, 0, 5, remastered=False)
    rr = waves.wave_split_value(0, 1, 2, 0, 0, 5, remastered=False, b_reroll=True)
    assert abs(plain - 10 / 6 / 3) < 1e-9
    assert abs(rr - (3 * 10 / 6 + 9) / 6 / 3) < 1e-9
    # suppressed by a fighter (XR): 4 attacks instead of 3
    sup = waves.wave_split_value(1, 1, 2, 0, 0, 5, remastered=False, b_reroll=True)
    assert abs(sup - 4 / 3) < 1e-9


def test_squadron_value_with_reroll_is_higher():
    gs, _b = _setup()
    t = gs.get_ship_by_id("t")
    assert waves.bomber_squadron_value(t, gs, reroll=True) > waves.bomber_squadron_value(t, gs)
    assert waves.bomber_squadron_value(t, gs, suppressed=True, reroll=True) > \
        waves.bomber_squadron_value(t, gs, suppressed=True)
